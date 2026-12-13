"""Check archived comparison labels and exact magnetic epoch boundaries off-screen."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import traceback


ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ROOT / 'output/creative-laboratory-guidance-staging'
ARCHIVES = ROOT / 'output/original-flow-hotfix-product0.33.1/gravity-sessions'
sys.path.insert(0, str(PRODUCT / 'app'))
import atlas
import laboratory_readings as readings
from session import Session
from branch_store import Store


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label.isalnum()
    out = ROOT / 'evidence' / ('laboratory-guidance-' + args.label + '.json')
    assert not out.exists()
    proof = dict(accepted=False, completed=False, checks=[], sources_sha256={})
    for p in (Path(__file__), PRODUCT / 'preparation.json', PRODUCT / 'app/laboratory_readings.py'):
        proof['sources_sha256'][p.relative_to(ROOT).as_posix()] = sha(p)
    try:
        previous = read(ROOT / 'evidence/laboratory-archived-comparison-20261210a.json')['selected']
        with tempfile.TemporaryDirectory() as raw:
            storage = Path(raw)
            for side in ('first', 'second'):
                name = previous[side].split(':')[1]
                original = ARCHIVES / 'branches' / name
                shutil.copytree(original, storage / 'branches' / name)
            catalog = Store(storage / 'branches')
            session, _ = catalog.inspect(Session(storage), previous['first'])
            phase = session.state()
            check = dict(system_id=phase['system_id'], edit_token=phase['edit_token'], revision=phase['revision'],
                         expected_time=phase['time'], frame=phase['contract']['frame'])
            comparison = catalog.compare(session, dict(**check, first_id=previous['first'], second_id=previous['second']))
            numerical = copy.deepcopy(comparison['body_differences'])
            readings.comparison_names(storage, comparison)
            rows = {r['name_in_second']:r for r in comparison['body_differences']}
            assert len(rows) == 5 and rows['Terra']['delta_mass_kg'] < 0 and rows['Lua']['delta_mass_kg'] < 0
            assert all(rows[n]['name_in_first'] == n for n in ('Sol', 'Terra', 'Lua', 'Júpiter'))
            assert 'name_in_first' not in rows['Visitante do laboratório']
            assert [{k:v for k,v in r.items() if not k.startswith('name_in_')} for r in rows.values()] == numerical
            proof['checks'].append(dict(name='nomes_originais_e_diferencas_de_cinco_corpos', names=list(rows)))
            second_file = storage / 'branches' / previous['second'].split(':')[1] / 'latest.json'
            changed = read(second_file)
            changed['registry'][0]['name'] = 'Rótulo divergente'
            second_file.write_text(json.dumps(changed), encoding='utf8')
            comparison['body_differences'] = numerical
            readings.comparison_names(storage, comparison)
            assert all('name_in_second' not in r for r in comparison['body_differences'])
            proof['checks'].append(dict(name='arquivo_divergente_nao_atribui_rotulos'))
        coverage = readings.coverage()
        for model, (intervals, dates) in coverage.items():
            for (start, end), utc in zip(intervals, dates, strict=True):
                for et, expected in ((start-1,False),(start,True),(end,True),(end+1,False)):
                    assert readings.at_epoch(et)['models'][model]['compatible'] is expected
                proof['checks'].append(dict(name='fronteiras_inclusivas_de_'+model, limits=utc))
        original = read(ROOT / 'evidence/native-creative-laboratory-20261210a.json')['owner_phase_after']
        phase = dict(original, physical_scale={'time_unit_s':1})
        old = readings.layer_epoch(phase)
        assert old['utc'].startswith('1995-01-01') and not any(m['compatible'] for m in old['models'].values())
        with atlas.LOCK:
            copied_et = atlas.SPICE.str2et(old['copy_utc'].removesuffix('Z'))
        phase['time'] = copied_et - phase['atlas_initial']['source']['epoch']['et_tdb_s']
        evolved = readings.layer_epoch(phase)
        assert evolved['utc'].startswith('2026-10-11') and all(m['compatible'] for m in evolved['models'].values())
        assert readings.layer_epoch(dict(phase, paused=False)) is None
        assert readings.layer_epoch(dict(phase, atlas_initial=None)) is None
        proof['checks'].append(dict(name='epoca_da_fase_evoluida_e_copia_de_2026', original=old['utc'], evolved=evolved['utc']))
        proof.update(accepted=True, completed=True)
    except Exception:
        proof['failure'] = traceback.format_exc()
    out.write_text(json.dumps(proof, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps(proof, ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
