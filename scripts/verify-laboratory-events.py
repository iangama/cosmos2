"""Exercise scheduled composition in the isolated simulator, including its worker."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'output/creative-laboratory-events-staging'
sys.path.insert(0, str(STAGE / 'app'))
from session import Session
from body_registry import digest
from physics import PHYSICAL_SCALE
import experiment_composer as composer


def guard(s):
    return dict(system_id=s.system_id, edit_token=s.edit_token, expected_time=s.sim.t,
                frame=s.contract()['frame'], revision=s.revision)


def schedule(s, seconds, factor=.5):
    return dict(guard(s), command='schedule_interventions', label='Mudança de massa', time_s=seconds,
                expected_schedule=digest(s.scheduled_events),
                operations=[dict(kind='mass_factor', body_id=s.registry[0]['id'], factor=factor)])


def reject(operation, *args):
    try:
        operation(*args)
    except ValueError:
        return
    raise AssertionError('Pedido inválido aceito')


def exercise(folder, checks):
    session = Session(folder, count=2)
    session.save()
    original_mass = session.sim.particles[0].m
    request = schedule(session, 20)
    later = composer.change_schedule(session, request)
    reject(composer.change_schedule, session, request)
    for seconds in [20, 0, -1, False, float('nan'), float('inf')]:
        reject(composer.change_schedule, session, schedule(session, seconds))
    earlier = composer.change_schedule(session, schedule(session, 10, .8))
    assert session.scheduled_events == [earlier, later] and session.revision == 0
    reject(session.remove_body, dict(guard(session), body=session.registry[0]['id']))
    checks.append('ordem_temporal_duplicata_fase_antiga_e_alvo_protegido')
    branch = session.create_branch(dict(guard(session), name='Dois eventos'))
    session.load()
    assert session.scheduled_events == []
    session.load_branch(dict(guard(session), branch_id=branch['id']))
    assert session.scheduled_events == [earlier, later]
    session.save()
    filename = folder/'latest.json'
    manifest = json.loads(filename.read_bytes())
    manifest['scheduled_events'][0]['operations'][0]['body_id'] = 'ausente'
    del manifest['manifest_sha256']
    manifest['manifest_sha256'] = digest(manifest)
    filename.write_text(json.dumps(manifest), encoding='utf8')
    old = guard(session)
    reject(session.load)
    assert guard(session) == old and session.scheduled_events == [earlier, later]
    checks.append('ramo_preserva_agenda_arquivo_antigo_sem_eventos_e_admissao_atomica')
    composer.advance(session, earlier['time']/2)
    assert not session.interventions and session.sim.particles[0].m == original_mass
    composer.advance(session, 1)
    assert session.sim.t == earlier['time'] and session.revision == 1
    assert math.isclose(session.sim.particles[0].m, .8 * original_mass, rel_tol=1e-14)
    session.save()
    session = Session(folder, count=2)
    session.load()
    assert session.scheduled_events == [later]
    composer.advance(session, 1)
    assert session.sim.t == later['time'] and not session.scheduled_events
    assert math.isclose(session.sim.particles[0].m, .4 * original_mass, rel_tol=1e-14)
    session.save()
    session.load()
    composer.advance(session, session.sim.t+.001)
    groups = composer.summary(session)['groups']
    assert [g['id'] for g in groups] == [earlier['id'], later['id']]
    assert all(g['scheduled'] for g in groups) and session.revision == 2
    checks.append('dois_instantes_exatos_com_reabertura_sem_repeticao')
    session.reset(2)
    composer.change_schedule(session, schedule(session, 10, 20))
    event = composer.change_schedule(session, schedule(session, 15, 20))
    composer.advance(session, 1)
    before = session.sim.particles[0].m
    reject(composer.advance, session, 1)
    assert session.sim.particles[0].m == before and session.sim.t == event['time']
    assert session.revision == 1 and session.scheduled_events == [event]
    session.save()
    session.load()
    cancel = dict(guard(session), command='cancel_event', event_id=event['id'],
                  expected_schedule=digest(session.scheduled_events))
    composer.change_schedule(session, cancel)
    reject(composer.change_schedule, session, cancel)
    composer.advance(session, session.sim.t+.001)
    assert not session.scheduled_events and session.revision == 1
    checks.append('falha_no_instante_conserva_evento_e_permite_cancelar_e_retomar')


def exercise_worker(folder, checks):
    process = subprocess.Popen([sys.executable, '-u', '-Xutf8', str(STAGE/'app/worker.py'), '--storage', str(folder)],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf8')
    messages = queue.Queue()
    def read():
        for line in process.stdout:
            messages.put(json.loads(line))
    threading.Thread(target=read, daemon=True).start()
    latest = None
    def wait(predicate):
        nonlocal latest
        deadline = time.monotonic()+15
        while time.monotonic() < deadline:
            row = messages.get(timeout=max(.1, deadline-time.monotonic()))
            if row['type'] == 'snapshot':
                latest = row
            assert row['type'] != 'error', row
            if predicate(row):
                return row
        raise TimeoutError('Sem resposta do processo físico')
    def send(command, **fields):
        process.stdin.write(json.dumps(dict(fields, command=command, id=command))+'\n')
        process.stdin.flush()
        return wait(lambda row: row['type']=='ack' and row['id']==command)
    try:
        wait(lambda row: row['type']=='snapshot')
        send('reset', count=2)
        body = latest['bodies'][1]['id']
        ack = send('schedule_interventions', system_id=latest['system_id'], edit_token=latest['edit_token'],
                   revision=0, expected_time=0, frame=latest['contract']['frame'],
                   expected_schedule=latest['composition']['schedule_digest'], time_s=1., label='Impulso',
                   operations=[dict(kind='velocity_delta', body_id=body, delta_m_s=[10.,0.,0.])])
        assert latest['paused'] and latest['revision']==0
        send('resume')
        wait(lambda row: row['type']=='snapshot' and row['revision']==1)
        send('pause')
        assert latest['paused'] and not latest['composition']['events']
        event = latest['interventions'][0]
        assert event['time']==1/PHYSICAL_SCALE['time_unit_s'] and event['experiment_group']['id']==ack['result']['id']
        dv = (event['new']['velocity'][0]-event['old']['velocity'][0])*PHYSICAL_SCALE['velocity_unit_m_s']
        assert math.isclose(dv,10.,abs_tol=1e-8)
        send('quit')
        assert process.wait(timeout=10)==0
        checks.append('processo_fisico_aplica_impulso_de_10_m_s_apos_um_segundo')
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    label = parser.parse_args().label
    assert label.isalnum()
    output = ROOT/'evidence'/f'laboratory-events-{label}.json'
    assert not output.exists()
    proof = dict(accepted=False, completed=False, installed=False, native_user_flow_accepted=False, checks=[])
    try:
        prep = STAGE/'preparation.json'
        manifest = json.loads(prep.read_bytes())
        paths = [Path(__file__), prep, *(STAGE/p for p in manifest['changed'])]
        proof['sources_sha256'] = {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        for path in manifest['changed']:
            assert hashlib.sha256((STAGE/path).read_bytes()).hexdigest() == manifest['files_sha256'][path]
        with tempfile.TemporaryDirectory() as folder:
            exercise(Path(folder)/'lab', proof['checks'])
            exercise_worker(Path(folder)/'worker', proof['checks'])
        proof.update(accepted=True, completed=True)
    except Exception:
        proof['failure'] = traceback.format_exc()
    output.write_text(json.dumps(proof, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(proof.get('failure', proof['checks']))
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
