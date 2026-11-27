"""Build a separate read-only-query index; scientific/data admission follows independently."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import json
import sqlite3
import traceback

import c204_stars_recipe_v2 as recipe

ROOT = recipe.ROOT
ADAPTER = ROOT/'output/c204-stars-staging-v1/app/star_catalogue.py'
catalogue = SourceFileLoader('c204_star_catalogue', str(ADAPTER)).load_module()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    parser.add_argument('--acquisition-label', required=True)
    args = parser.parse_args()
    for label in [args.label, args.acquisition_label]:
        assert label and len(label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in label)
    folder = ROOT/f'output/c204-stars-index-{args.label}'
    out = ROOT/f'evidence/c204-stars-index-{args.label}.json'
    assert not folder.exists() and not out.exists()
    folder.mkdir()
    proof = dict(accepted=False, completed=False, rows=0,
        scope='Isolated100k GaiaDR3 SQLite index construction only. No native selection/journey, performance profile or milestone acceptance.')
    connection = None
    try:
        receipt = ROOT/f'evidence/c204-stars-acquisition-{args.acquisition_label}.json'
        acquisition = json.loads(receipt.read_text())
        assert acquisition['completed'] and not acquisition.get('failure')
        assert all(recipe.sha(ROOT/name) == digest for name, digest in acquisition['source_sha256'].items())
        data_audit_path=ROOT/f'evidence/c204-stars-acquisition-audit-{args.acquisition_label}.json'
        data_audit=json.loads(data_audit_path.read_text())
        assert data_audit['accepted'] and data_audit['completed'] and data_audit['rows']==100000
        assert all(recipe.sha(ROOT/n)==v for n,v in data_audit['source_sha256'].items())
        raw = ROOT/acquisition['file']
        assert raw.is_relative_to(ROOT/'output') and recipe.sha(raw) == acquisition['sha256']
        assert catalogue.COLUMNS == recipe.COLUMNS
        sources = recipe.sources() | {path.relative_to(ROOT).as_posix(): recipe.sha(path) for path in [ADAPTER, Path(__file__), receipt, data_audit_path]}
        proof['source_sha256'] = sources
        database = folder/'catalogue.sqlite3'
        connection = sqlite3.connect(database)
        connection.execute('CREATE TABLE stars (ordinal INTEGER UNIQUE NOT NULL, source_id TEXT PRIMARY KEY, designation TEXT NOT NULL, parallax_mas REAL NOT NULL, x_pc REAL NOT NULL, y_pc REAL NOT NULL, z_pc REAL NOT NULL, payload TEXT NOT NULL)')
        connection.execute('CREATE INDEX designation_index ON stars(designation COLLATE NOCASE)')
        connection.execute('CREATE INDEX source_id_prefix_index ON stars(source_id COLLATE NOCASE)')
        connection.execute('CREATE INDEX parallax_index ON stars(parallax_mas DESC)')
        for ordinal, row in catalogue.records(raw):
            values = row['source_values']
            connection.execute('INSERT INTO stars VALUES (?,?,?,?,?,?,?,?)',
                (ordinal, values['source_id'], values['designation'], values['parallax'], *row['position_estimate']['icrs_pc'],
                 json.dumps(row, ensure_ascii=False, separators=(',',':'), allow_nan=False)))
            proof['rows'] = ordinal+1
            if (ordinal+1) % 10000 == 0:
                connection.commit()
                print(json.dumps(dict(stage='index', rows=ordinal+1)), flush=True)
        connection.commit()
        assert connection.execute('PRAGMA integrity_check').fetchone() == ('ok',)
        assert connection.execute('SELECT COUNT(*) FROM stars').fetchone()[0] == recipe.LIMITS['rows']
        connection.close()
        connection = None
        assert raw.stat().st_size+database.stat().st_size <= recipe.LIMITS['raw_plus_index_bytes']
        assert all(recipe.sha(ROOT/name) == digest for name, digest in sources.items())
        manifest = dict(format=catalogue.FORMAT, acquisition_label=args.acquisition_label,source_admission=data_audit_path.relative_to(ROOT).as_posix(),rows=proof['rows'], database_sha256=recipe.sha(database),
            adapter_sha256=recipe.sha(ADAPTER), raw_file=raw.relative_to(ROOT).as_posix(), raw_sha256=recipe.sha(raw),
            source_sha256=sources, selection=recipe.QUERY, epoch=dict(julian_year=2016.0, scale='TCB'), frame='ICRS', units=catalogue.UNITS,
            position_method='inverse_parallax', sigma_method='linearized_formal_parallax_only',
            limitations=['No parallax zero-point correction or Bayesian prior','No systematic or3D covariance propagation',
                         'Catalog epoch only; no kinematic propagation','Quality-selected subset, not complete nearby-star census'],
            attribution='ESA/Gaia/DPAC; acquisition via ARI Gaia Services',
            source_urls=['https://gaia.ari.uni-heidelberg.de/help.html','https://gaia.aip.de/metadata/gaiadr3/gaia_source/','https://gaia.aip.de/cms/credit/'])
        path = folder/'index.json'
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
        proof.update(completed=True, manifest=path.relative_to(ROOT).as_posix(), manifest_sha256=recipe.sha(path),
            raw_bytes=raw.stat().st_size, database_bytes=database.stat().st_size)
    except Exception:
        proof['failure'] = traceback.format_exc()
    finally:
        if connection is not None:
            connection.close()
    out.write_text(json.dumps(proof, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({key: proof.get(key) for key in ['accepted','completed','rows','raw_bytes','database_bytes','failure']}), flush=True)
    return 0 if proof['completed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
