"""Real REBOUND, persistence and worker admission of atomic laboratory edits."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math
import queue
import subprocess
import sys
import tempfile
import threading
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'output/creative-laboratory-staging-v1'
sys.path.insert(0, str(STAGE / 'app'))
from session import Session
from physics import PHYSICAL_SCALE as U
import experiment_composer as composer

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def guard(s):
    return dict(system_id=s.system_id, edit_token=s.edit_token, revision=s.revision,
                expected_time=s.sim.t, frame=s.contract()['frame'])


def request(s, operations):
    return dict(command='compose_interventions', label='B menor e C com impulso',
                operations=copy.deepcopy(operations), **guard(s))


def physical(s):
    return dict(time=s.sim.t, revision=s.revision, system_id=s.system_id,
                edit_token=s.edit_token, energy=s.initial_energy,
                reference=copy.deepcopy(s.conservation_reference),
                events=copy.deepcopy(s.interventions),
                phases=[(p.m, p.x, p.y, p.z, p.vx, p.vy, p.vz) for p in s.sim.particles])


def totals(s):
    particles=list(s.sim.particles)
    return dict(mass=sum(p.m for p in particles), energy=s.sim.energy(),
                momentum=[sum(p.m * (p.vx, p.vy, p.vz)[k] for p in particles) for k in range(3)])


def run():
    parser=argparse.ArgumentParser();parser.add_argument('--label', required=True);args=parser.parse_args()
    assert args.label.isalnum()
    out=ROOT / ('evidence/creative-composition-' + args.label + '.json');assert not out.exists()
    report=dict(accepted=False, completed=False, checks=[], failure=None,
                scope='Actual isolated REBOUND sessions and worker subprocess; no UI/native user-flow acceptance.')
    protected_names=['config/local-working-product.json', 'output/session.json',
                     'output/original-flow-hotfix-product0.32.6/gravity-sessions/latest.json',
                     'Iniciar-Cosmos2.cmd', 'Abrir-Planetas.cmd', 'Abrir-Planetas-e-Luas.cmd']
    protected={n:sha(ROOT/n) for n in protected_names if (ROOT/n).exists()}
    worker=None
    try:
        prep=json.loads((STAGE/'preparation.json').read_text());assert prep['accepted']
        assert sha(STAGE/'app/experiment_composer.py')==prep['files_sha256']['app/experiment_composer.py']
        with tempfile.TemporaryDirectory(prefix='cosmos2-creative-') as temporary:
            folder=Path(temporary);s=Session(folder/'session', count=2)
            a,b=[v['id'] for v in s.registry]
            operations=[dict(kind='mass_factor', body_id=a, factor=.5),
                        dict(kind='velocity_delta', body_id=b, delta_m_s=[123.,-42.,0.]),
                        dict(kind='mass_factor', body_id=b, factor=.25)]
            before=physical(s);initial=totals(s)
            result=composer.apply(s, request(s,operations));after=physical(s);final=totals(s)
            assert s.sim.t==before['time'] and s.revision==before['revision']+2
            assert len(result['group']['operations'])==3 and len(result['group']['body_ids'])==2
            assert s.sim.particles[0].m==before['phases'][0][0]*.5
            assert s.sim.particles[1].m==before['phases'][1][0]*.25
            for old,new in zip(before['phases'],after['phases'],strict=True):
                assert all(math.isclose(x,y,rel_tol=2e-15,abs_tol=1e-30) for x,y in zip(old[1:4],new[1:4]))
            delta=[(getattr(s.sim.particles[1],key)-before['phases'][1][4+k])*U['velocity_unit_m_s'] for k,key in enumerate(('vx','vy','vz'))]
            assert all(math.isclose(x,y,rel_tol=2e-12,abs_tol=1e-10) for x,y in zip(delta,[123.,-42.,0.]))
            assert math.isclose(result['external_mass_delta_kg'],(final['mass']-initial['mass'])*U['mass_unit_kg'],rel_tol=2e-15)
            eunit=U['mass_unit_kg']*U['velocity_unit_m_s']**2
            assert math.isclose(result['external_energy_delta_J'],(final['energy']-initial['energy'])*eunit,rel_tol=2e-15)
            for k in range(3):
                expected=(final['momentum'][k]-initial['momentum'][k])*U['mass_unit_kg']*U['velocity_unit_m_s']
                assert math.isclose(result['external_momentum_delta_kg_m_s'][k],expected,rel_tol=2e-12,abs_tol=1e7)
            assert all(e['time']==before['time'] and e['type']=='set_body_si' for e in s.interventions)
            report['checks'].append('three_operations_two_bodies_one_instant_with_independent_mass_energy_momentum_balances')
            saved=physical(s)
            invalids=[operations+[dict(kind='mass_factor',body_id=b,factor=0)],
                      operations+[dict(kind='velocity_delta',body_id=b,delta_m_s=[0,float('nan'),0])],
                      operations+[dict(kind='mass_factor',body_id='missing',factor=.5)],
                      [dict(kind='mass_factor',body_id=a,factor=True)],
                      [dict(kind='velocity_delta',body_id=b,delta_m_s=[0,1e9,0])],
                      [],operations*6]
            for candidate in invalids:
                try:composer.apply(s,request(s,candidate))
                except (ValueError,TypeError):pass
                else:raise AssertionError('Invalid composition admitted')
                assert physical(s)==saved
            stale=request(s,operations);stale['revision']-=1
            try:composer.apply(s,stale)
            except ValueError:pass
            else:raise AssertionError('Stale revision admitted')
            assert physical(s)==saved
            # A failure after one admitted trial edit still cannot commit any live field.
            original_set=s.set_body;calls=[]
            def fail_second(value):
                calls.append(value)
                if len(calls)==2:raise RuntimeError('Injected second-body failure')
                return Session.set_body(s,value)
            # Bind a method on the class for trial copies, then restore it.
            method=Session.set_body
            def injected(instance,value):
                calls.append(value)
                if len(calls)==2:raise RuntimeError('Injected second-body failure')
                return method(instance,value)
            Session.set_body=injected
            try:
                try:composer.apply(s,request(s,operations))
                except RuntimeError:pass
                else:raise AssertionError('Injected failure was not raised')
            finally:Session.set_body=method
            assert len(calls)==2 and physical(s)==saved
            report['checks'].append('invalid_late_step_stale_phase_and_second_trial_failure_leave_live_phase_and_ledger_unchanged')
            s.save();r=Session(folder/'session',count=2);r.load()
            restored=physical(r)
            assert all(restored[k]==saved[k] for k in ('time','revision','system_id','energy','reference','events','phases'))
            assert composer.summary(r)==composer.summary(s)
            assert r.edit_token!=s.edit_token
            energy=r.sim.energy();r.integrate(.001)
            assert abs((r.sim.energy()-energy)/energy)<1e-8
            assert r.sim.t==.001 and r.sim.particles[0].x!=saved['phases'][0][1]
            report['checks'].append('physical_checkpoint_restores_composed_phase_and_groups_then_reciprocal_gravity_evolves')
            worker=subprocess.Popen([sys.executable,'-u','-Xutf8',str(STAGE/'app/worker.py'),'--storage',str(folder/'worker')],
                                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf8')
            lines=queue.Queue();latest=None;identifier=0
            def read():
                for line in worker.stdout:
                    try:lines.put(json.loads(line))
                    except ValueError:lines.put(dict(type='invalid',line=line))
            threading.Thread(target=read,daemon=True).start()
            def wait(predicate,timeout=20):
                nonlocal latest
                deadline=time.monotonic()+timeout
                while time.monotonic()<deadline:
                    row=lines.get(timeout=max(.1,deadline-time.monotonic()))
                    if row.get('type')=='snapshot':latest=row
                    if predicate(row):return row
                raise TimeoutError('Worker did not confirm operation')
            def send(value):
                nonlocal identifier
                identifier+=1;current=identifier
                worker.stdin.write(json.dumps({**value,'id':current},allow_nan=False)+'\n');worker.stdin.flush()
                return wait(lambda row:row.get('type') in ('ack','error') and row.get('id')==current)
            wait(lambda row:row.get('type')=='snapshot')
            assert send(dict(command='reset',count=2))['type']=='ack'
            a,b=[v['id'] for v in latest['bodies']]
            steps=[dict(kind='mass_factor',body_id=a,factor=.8),dict(kind='velocity_delta',body_id=b,delta_m_s=[10,0,0])]
            def wire_request():
                return dict(command='compose_interventions',label='Mesmo instante',operations=steps,
                            system_id=latest['system_id'],edit_token=latest['edit_token'],revision=latest['revision'],
                            expected_time=latest['time'],frame=latest['contract']['frame'])
            ack=send(wire_request());assert ack['type']=='ack' and ack['result']['changes']==2 and latest['paused']
            assert len(latest['composition']['groups'])==1
            assert send(dict(command='resume'))['type']=='ack'
            wait(lambda row:row.get('type')=='snapshot' and row['time']>0)
            revision=latest['revision'];blocked=send(wire_request())
            assert blocked['type']=='error' and 'Pause' in blocked['message']
            assert send(dict(command='pause'))['type']=='ack' and latest['revision']==revision
            assert send(dict(command='save'))['type']=='ack'
            assert send(dict(command='load'))['type']=='ack' and len(latest['composition']['groups'])==1
            assert send(dict(command='quit'))['type']=='ack';assert worker.wait(timeout=10)==0
            assert not worker.stderr.read().strip()
            report['checks'].append('actual_worker_protocol_rejects_running_composition_and_preserves_groups_across_save_load')
        assert all(sha(ROOT/n)==h for n,h in protected.items())
        report['protected_sha256']=protected
        report['sources_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in (Path(__file__),STAGE/'preparation.json',STAGE/'app/experiment_composer.py',STAGE/'app/worker.py',STAGE/'app/laboratory.py')}
        report.update(accepted=True,completed=True)
    except Exception:report['failure']=traceback.format_exc()
    finally:
        if worker is not None and worker.poll() is None:
            try:worker.stdin.write('{"command":"quit"}\n');worker.stdin.flush();worker.wait(timeout=5)
            except Exception:worker.terminate();worker.wait(timeout=5)
        out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('accepted','completed','checks','failure')},ensure_ascii=False),flush=True)
    return 0 if report['accepted'] else 1


if __name__=='__main__':raise SystemExit(run())
