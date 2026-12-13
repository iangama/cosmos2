"""Test starting a scene and reaching archive capacity away from the owner's files."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'output/creative-laboratory-empty-staging'
sys.path.insert(0, str(STAGE/'app'))
from session import Session
from branch_store import Store, MAX_BRANCHES
from body_registry import digest
from physics import PHYSICAL_SCALE
from experiment_composer import change_schedule


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guard(s):
    return dict(system_id=s.system_id, edit_token=s.edit_token, expected_time=s.sim.t,
                frame=s.contract()['frame'], revision=s.revision)


def inventory(folder):
    return {str(p.relative_to(folder)): sha(p) for p in folder.rglob('*') if p.is_file()}


def run(folder, proof):
    assert MAX_BRANCHES == 128
    s = Session(folder, count=2)
    s.save()
    pointer = sha(folder/'latest.json')
    change_schedule(s, dict(guard(s), command='schedule_interventions', label='Variação', time_s=10,
                            expected_schedule=digest(s.scheduled_events),
                            operations=[dict(kind='mass_factor', body_id=s.registry[0]['id'], factor=.5)]))
    original = s.state()
    schedule = digest(s.scheduled_events)
    first = s.create_branch(dict(guard(s), name='Antes da cena vazia'))['id']
    initial = dict(guard(s), name='Corpo A', mass_kg=1e24, position_m=[0,0,0], velocity_m_s=[0,0,0])
    for mass in (0, -1, 1e60, float('nan')):
        try:
            s.new_system(dict(initial, mass_kg=mass))
        except ValueError:
            assert s.state()['bodies'] == original['bodies'] and s.scheduled_events
        else:
            raise AssertionError('Massa inválida aceita')
    s.new_system(initial)
    assert not s.scheduled_events and s.system_id != original['system_id'] and s.sim.N == 1
    s.sim.integrate(.001)
    body = s.state()['bodies'][0]
    assert body['name'] == 'Corpo A' and math.isclose(body['mass']*PHYSICAL_SCALE['mass_unit_kg'],1e24)
    assert list(body['position']) == list(body['velocity']) == [0,0,0]
    proof['checks'].append('recusa_atomica_e_corpo_em_repouso')
    s.load_branch(dict(guard(s), branch_id=first))
    assert digest(s.scheduled_events) == schedule
    for k in ('bodies','system_id','revision','time'):
        assert s.state()[k] == original[k], k
    proof['checks'].append('restauracao_da_fase_com_agenda')
    for index in range(2, MAX_BRANCHES+1):
        last = s.create_branch(dict(guard(s), name='Versão '+str(index)))['id']
        if index == 32:
            s._branch_catalog = Store(folder/'branches')
            assert len(s.state()['branches']['branches']) == 32
            prior = inventory(folder)
    before = inventory(folder)
    assert prior.items() <= before.items()
    start = time.perf_counter()
    s._branch_catalog = Store(folder/'branches')
    proof['open_seconds'] = time.perf_counter()-start
    catalog = s.state()['branches']
    assert len(catalog['branches']) == catalog['maximum_branches'] == MAX_BRANCHES
    proof['public_bytes'] = len(json.dumps(catalog).encode())
    for identifier in (first,last):
        s.load_branch(dict(guard(s), branch_id=identifier))
        assert s.state()['bodies'] == original['bodies'] and digest(s.scheduled_events)==schedule
    proof['checks'].append('preserva_32_reabre_128_restaura_primeiro_e_ultimo')
    saved = guard(s)
    try:
        s.create_branch(dict(saved, name='Além do limite'))
    except ValueError as error:
        assert str(MAX_BRANCHES) in str(error)
    else:
        raise AssertionError('Capacidade excedida')
    assert saved == guard(s) and before == inventory(folder) and pointer == sha(folder/'latest.json')
    proof['checks'].append('recusa_129_preserva_todos_os_arquivos_e_a_fase')
    proof['file_count'] = len(before)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    label = parser.parse_args().label
    assert label.isalnum()
    out = ROOT/'evidence'/('laboratory-empty-'+label+'.json')
    assert not out.exists()
    proof = dict(installed=False, native_user_flow_accepted=False, checks=[],
                 sources_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in (
                     Path(__file__), STAGE/'preparation.json', STAGE/'app/session.py', STAGE/'app/branch_store.py')})
    with tempfile.TemporaryDirectory() as temp:
        run(Path(temp),proof)
    proof.update(completed=True,accepted=True)
    out.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
    print(json.dumps(proof['checks']))
