"""Reconcile every raw Gaia field with SQLite and compare derived positions at80dps."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import csv
import json
import math
import sqlite3
import traceback
import xml.etree.ElementTree as ET

import mpmath as mp
import c204_stars_recipe_v1 as recipe

ROOT = recipe.ROOT
ADAPTER = ROOT/'output/c204-stars-staging-v1/app/star_catalogue.py'
c = SourceFileLoader('c204_star_audit', str(ADAPTER)).load_module()


def reject(callback):
    try:
        callback()
    except ValueError:
        return
    raise AssertionError('Invalid catalog API request accepted.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label and len(args.label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    out = ROOT/f'evidence/c204-stars-audit-{args.label}.json'
    assert not out.exists()
    answer = dict(accepted=False, completed=False, label=args.label)
    api = connection = None
    try:
        report_path = ROOT/f'evidence/c204-stars-index-{args.label}.json'
        report = json.loads(report_path.read_text())
        assert report['completed'] and not report.get('failure') and report['rows'] == 100000
        manifest_path = ROOT/report['manifest']
        assert recipe.sha(manifest_path) == report['manifest_sha256']
        manifest = json.loads(manifest_path.read_text())
        source_admission_path = ROOT/'evidence/c204-stars-source-admission-20261127a.json'
        source_admission = json.loads(source_admission_path.read_text())
        assert source_admission['accepted'] and source_admission['completed'] and source_admission['columns_count']==len(recipe.COLUMNS)
        assert all(recipe.sha(ROOT/name)==digest for name,digest in source_admission['source_sha256'].items())
        assert all(recipe.sha(ROOT/name) == digest for name, digest in report['source_sha256'].items())
        assert all(recipe.sha(ROOT/name) == digest for name, digest in manifest['source_sha256'].items())
        boundary = ROOT/'evidence/c204-stars-boundaries-20261127a.json'
        fixture = json.loads(boundary.read_text())
        assert fixture['accepted'] and fixture['completed']
        assert all(recipe.sha(ROOT/name) == digest for name, digest in fixture['source_sha256'].items())
        database = manifest_path.parent/'catalogue.sqlite3'
        raw = ROOT/manifest['raw_file']
        final_xml = raw.parent/'job-completed.xml'
        document = ET.fromstring(final_xml.read_bytes())
        server_parameters = {element.get('id').upper():element.text for element in document.iter()
                             if element.tag.rsplit('}',1)[-1]=='parameter'}
        assert all(server_parameters[key]==value for key,value in recipe.PARAMETERS.items())
        assert recipe.sha(raw) == manifest['raw_sha256'] and recipe.sha(database) == manifest['database_sha256']
        assert raw.stat().st_size+database.stat().st_size <= recipe.LIMITS['raw_plus_index_bytes']
        connection = sqlite3.connect(database.as_uri()+'?mode=ro', uri=True)
        assert connection.execute('PRAGMA integrity_check').fetchone() == ('ok',)
        columns = connection.execute('PRAGMA table_info(stars)').fetchall()
        assert next(row for row in columns if row[1]=='source_id')[2] == 'TEXT'
        assert connection.execute('SELECT COUNT(*),COUNT(DISTINCT source_id) FROM stars').fetchone() == (100000,100000)
        chosen = {round(index*99999/63) for index in range(64)}
        references = []
        maximum = mp.mpf('0')
        ids = []
        nulls = {name:0 for name in recipe.COLUMNS}
        with mp.workdps(80), raw.open(encoding='utf-8-sig',newline='') as stream:
            reader = csv.DictReader(stream, strict=True)
            assert reader.fieldnames == recipe.COLUMNS
            stored = connection.execute('SELECT ordinal,source_id,designation,parallax_mas,x_pc,y_pc,z_pc,payload FROM stars ORDER BY ordinal')
            count = 0
            for index, (source, saved) in enumerate(zip(reader, stored, strict=True)):
                ordinal, source_id, designation, parallax, x, y, z, payload = saved
                assert ordinal == index and type(source_id) is str and source_id == source['source_id']
                assert designation == source['designation']
                record = json.loads(payload)
                assert record['id'] == 'gaia:dr3:'+source_id and set(record['source_values']) == set(recipe.COLUMNS)
                for name, value in source.items():
                    actual = record['source_values'][name]
                    if name in {'source_id','solution_id','designation'}:
                        assert type(actual) is str and actual == value
                    elif value == '':
                        assert actual is None
                        nulls[name] += 1
                    else:
                        assert type(actual) in (int,float) and math.isfinite(actual) and actual == float(value)
                assert parallax == float(source['parallax'])
                assert [x,y,z] == record['position_estimate']['icrs_pc']
                if index in chosen:
                    alpha = mp.mpf(source['ra'])*mp.pi/180
                    delta = mp.mpf(source['dec'])*mp.pi/180
                    distance = mp.mpf(1000)/mp.mpf(source['parallax'])
                    sigma = mp.mpf(1000)*mp.mpf(source['parallax_error'])/mp.mpf(source['parallax'])**2
                    expected = [distance*mp.cos(delta)*mp.cos(alpha),distance*mp.cos(delta)*mp.sin(alpha),distance*mp.sin(delta)]
                    position_error = mp.sqrt(sum((mp.mpf(value)-ref)**2 for value,ref in zip([x,y,z],expected,strict=True)))/distance
                    error = max(position_error,abs(mp.mpf(record['position_estimate']['distance_pc'])/distance-1),
                                abs(mp.mpf(record['position_estimate']['formal_radial_sigma_pc'])/sigma-1))
                    assert error <= mp.mpf('2e-14')
                    maximum = max(maximum,error)
                    references.append(dict(index=index,source_id=source_id,relative_error=float(error)))
                    ids.append(source_id)
                count = index+1
        assert count == 100000 and len(references) == 64
        connection.close()
        connection = None
        api = c.Catalogue(manifest_path.parent)
        for source_id in [ids[0],ids[len(ids)//2],ids[-1]]:
            value = api.get(source_id)
            assert value['source_values']['source_id'] == source_id
            assert api.get('gaia:dr3:'+source_id) == value
            assert any(row['source_values']['source_id']==source_id for row in api.search(source_id))
        assert api.get(str(2**63-1)) is None
        assert api.search('%') == [] and api.search("' OR 1=1 --") == []
        reject(lambda: api.get(9007199254740993))
        reject(lambda: api.search('Gaia',101))
        reject(lambda: api.search(' '))
        api.close()
        api = None
        assert recipe.sha(database) == manifest['database_sha256']
        answer.update(accepted=True, completed=True, rows=count, high_precision_rows=references,
            maximum_relative_science_error=float(maximum), null_counts=nulls, raw_bytes=raw.stat().st_size,
            database_bytes=database.stat().st_size, mpmath_version=mp.__version__, sqlite_version=sqlite3.sqlite_version,
            source_sha256={p.relative_to(ROOT).as_posix():recipe.sha(p) for p in [Path(__file__),report_path,manifest_path,ADAPTER,boundary,source_admission_path,final_xml]},
            scope='Every raw field/ID reconciled with isolated SQLite;64independent80dps positions/distances/formal-sigmas plus known-axis/boundary fixtures and read-only lookup/search. No native journey, propagated epoch, Bayesian/physical distance accuracy, GPU/performance or milestone acceptance.')
    except Exception:
        answer['failure'] = traceback.format_exc()
    finally:
        if api is not None:
            api.close()
        if connection is not None:
            connection.close()
    out.write_text(json.dumps(answer, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({key:answer.get(key) for key in ['accepted','completed','rows','maximum_relative_science_error','raw_bytes','database_bytes','failure']}), flush=True)
    return 0 if answer['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
