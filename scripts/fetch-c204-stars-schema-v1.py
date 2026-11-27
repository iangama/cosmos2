"""Verify the source service's column identities and physical units independently of data rows."""
from pathlib import Path
import argparse
import csv
import io
import json
import traceback
import urllib.parse
import urllib.request

import c204_stars_recipe_v1 as recipe

ROOT = recipe.ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label and len(args.label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    folder = ROOT/f'output/c204-stars-schema-{args.label}'
    out = ROOT/f'evidence/c204-stars-schema-{args.label}.json'
    assert not out.exists() and not folder.exists()
    folder.mkdir()
    query = ("SELECT column_name,datatype,unit,ucd FROM TAP_SCHEMA.columns WHERE table_name='gaiadr3.gaia_source' AND column_name IN ("+
             ','.join("'"+name+"'" for name in recipe.COLUMNS)+')')
    parameters = dict(REQUEST='doQuery', LANG='ADQL', FORMAT='CSV', QUERY=query)
    sources = recipe.sources() | {Path(__file__).relative_to(ROOT).as_posix(): recipe.sha(Path(__file__))}
    (folder/'request.json').write_text(json.dumps(dict(endpoint=recipe.ENDPOINT, parameters=parameters,source_sha256=sources),indent=2)+'\n')
    result = dict(accepted=False, completed=False, source_sha256=sources)
    try:
        request = urllib.request.Request(recipe.ENDPOINT, data=urllib.parse.urlencode(parameters).encode())
        with urllib.request.urlopen(request, timeout=45) as response:
            assert response.status == 200 and response.headers.get_content_type() == 'text/csv'
            raw = response.read(16385)
        assert len(raw) <= 16384
        path = folder/'schema.csv'
        path.write_bytes(raw)
        rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),strict=True))
        assert len(rows) == len(recipe.COLUMNS) and {row['column_name'] for row in rows} == set(recipe.COLUMNS)
        metadata = {row['column_name']:row for row in rows}
        for name in ['source_id','solution_id']:
            assert metadata[name]['datatype'].lower() in {'long','bigint','int8'}, '64bit integer ID metadata required.'
        for name in ['ra','dec']:
            assert metadata[name]['unit'] == 'deg'
        for name in ['ra_error','dec_error','parallax','parallax_error']:
            assert metadata[name]['unit'] == 'mas'
        assert metadata['ref_epoch']['unit'] in {'yr','year','Julian Years'}
        for name in ['pmra','pmra_error','pmdec','pmdec_error']:
            assert metadata[name]['unit'].replace(' ','') in {'mas/yr','masyr-1','masyr**-1','mas.yr**-1','masyr^-1','mas.yr-1'}
        for name in ['radial_velocity','radial_velocity_error']:
            assert metadata[name]['unit'].replace(' ','') in {'km/s','kms-1','kms**-1','km.s**-1','kms^-1','km.s-1'}
        for name in ['phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','bp_rp']:
            assert metadata[name]['unit'] == 'mag'
        assert all(recipe.sha(ROOT/name)==digest for name,digest in sources.items())
        result.update(accepted=True,completed=True,columns=metadata,raw_sha256=recipe.sha(path),
            scope='Institutional TAP schema metadata: exact32columns, 64bit IDs and units; no star-row/science/native journey acceptance.')
    except Exception:
        result['failure'] = traceback.format_exc()
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({key:result.get(key) for key in ['accepted','completed','failure']}),flush=True)
    return 0 if result['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
