"""Check stellar identity/units/empty data and known directions before indexing the catalog."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import copy
import csv
import json
import math

import c204_stars_recipe_v1 as recipe

ROOT = recipe.ROOT
ADAPTER = ROOT/'output/c204-stars-staging-v1/app/star_catalogue.py'
c = SourceFileLoader('c204_star_boundaries', str(ADAPTER)).load_module()


def raw(source='9007199254740992'):
    row = {name: '' for name in recipe.COLUMNS}
    row.update(source_id=source, solution_id='1636148068921376768', designation='Gaia DR3 '+source,
        ref_epoch='2016.0', ra='0', ra_error='.1', dec='0', dec_error='.1', parallax='100',
        parallax_error='1', parallax_over_error='100', ruwe='1', astrometric_params_solved='31', phot_g_mean_mag='5')
    return row


def refusal(callback):
    try:
        callback()
    except (ValueError, KeyError) as error:
        return str(error)
    raise AssertionError('Invalid stellar fixture was accepted.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label and len(args.label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    out = ROOT/f'evidence/c204-stars-boundaries-{args.label}.json'
    folder = ROOT/f'output/c204-stars-boundaries-{args.label}'
    assert not out.exists() and not folder.exists()
    folder.mkdir()
    rows = [c.parse_record(raw(value)) for value in ['9007199254740991','9007199254740992','9007199254740993']]
    recovered = json.loads(json.dumps(rows, allow_nan=False))
    assert len({row['id'] for row in recovered}) == 3
    assert all(type(row['source_values'][key]) is str for row in recovered for key in ['source_id','solution_id'])
    assert all(row['source_values']['radial_velocity'] is None and row['source_values']['pmra'] is None for row in rows)
    axes = []
    for ra, dec, expected in [(0,0,[10,0,0]),(90,0,[0,10,0]),(180,0,[-10,0,0]),
                              (270,0,[0,-10,0]),(13,90,[0,0,10]),(29,-90,[0,0,-10])]:
        row = raw()
        row.update(ra=str(ra), dec=str(dec))
        p = c.parse_record(row)['position_estimate']
        assert math.dist(p['icrs_pc'], expected)/10 <= 2e-14
        assert p['distance_pc'] == 10 and p['formal_radial_sigma_pc'] == .1
        axes.append(dict(ra=ra, dec=dec, actual=p['icrs_pc'], expected=expected))
    refusals = {}
    for name, field, value in [('id_as_float','source_id','9.007199254740993e15'),
        ('overflow','source_id',str(2**63)),('wrong_release','designation','Gaia DR4 9007199254740992'),
        ('wrong_epoch','ref_epoch','2017.5'),('ra_boundary','ra','360'),('declination','dec','91'),
        ('negative_parallax','parallax','-100'),('missing_error','parallax_error',''),
        ('wrong_snr','parallax_over_error','99'),('low_quality','ruwe','1.4'),
        ('nan','radial_velocity','NaN'),('negative_error','ra_error','-.1'),('bad_correlation','ra_dec_corr','1.1')]:
        row = raw()
        row[field] = value
        refusals[name] = refusal(lambda: c.parse_record(row))
    refusals['numeric_id'] = refusal(lambda: c.identifier(9007199254740993))
    for name, values, count in [('duplicate',[raw(),raw()],2),
                                ('reordered',[raw('9007199254740993'),raw('9007199254740992')],2),
                                ('truncated',[raw()],2),('empty',[],1)]:
        path = folder/(name+'.csv')
        with path.open('w', newline='', encoding='utf8') as stream:
            writer = csv.DictWriter(stream, fieldnames=recipe.COLUMNS)
            writer.writeheader()
            writer.writerows(values)
        refusals[name] = refusal(lambda: list(c.records(path, expected_rows=count)))
    base = dict(format=c.FORMAT, rows=100000, frame='ICRS', epoch=dict(julian_year=2016.0,scale='TCB'),
                units=c.UNITS, position_method='inverse_parallax', sigma_method='linearized_formal_parallax_only')
    for name, field, value in [('wrong_unit','units',c.UNITS | dict(position='m')),
                                ('wrong_scale','epoch',dict(julian_year=2016.0,scale='UTC'))]:
        path = folder/name
        path.mkdir()
        (path/'index.json').write_text(json.dumps(base | {field:value}))
        refusals[name] = refusal(lambda: c.Catalogue(path))
        assert refusals[name] == 'Unidades, época, referencial ou estimador incompatíveis.'
    sources = recipe.sources() | {p.relative_to(ROOT).as_posix():recipe.sha(p) for p in [ADAPTER,Path(__file__)]}
    result = dict(accepted=True, completed=True, preserved_ids=[row['id'] for row in recovered], axes=axes,
        refusals=refusals, source_sha256=sources,
        scope='Independent known-axis/identity/null/error/boundary fixtures for a standalone catalog adapter. No real100k acquisition, native selection, Gaia astrophysical accuracy or product performance acceptance.')
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps(dict(accepted=True, axes=len(axes), refusals=len(refusals), exact_ids=len(recovered))), flush=True)


if __name__ == '__main__':
    main()
