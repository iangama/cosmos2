"""Measure force examples, guarded transfers and isolated storage without the owner process."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT/'output/creative-laboratory-samples-staging'
sys.path.insert(0,str(STAGE/'app'))
import force_studies as studies
import forces
from physics import PHYSICAL_SCALE
from session import Session


def pipe(folder):
    for line in sys.stdin:
        item = json.loads(line)
        try:
            if item['route']=='catalog':
                result = dict(schema=2,scenarios=forces.SCENARIOS,effects=forces.EFFECTS)
            else:
                result = studies.command(item['request'],lambda:item['state'],folder)
        except ValueError as error:
            result = dict(ok=False,error=str(error))
        print(json.dumps(result,allow_nan=False),flush=True)


def verify(folder, checks):
    s = Session(folder/'sim',count=2)
    state = dict(mode='experiment',physics=dict(s.state(),paused=True,physical_scale=PHYSICAL_SCALE))
    original = copy.deepcopy(state)
    directory = folder/'copies'
    def invoke(action,**kwargs):
        return studies.command(dict(action=action,**kwargs),lambda:state,directory)
    def reject(action,**kwargs):
        try:
            invoke(action,**kwargs)
        except ValueError:
            return
        raise AssertionError('Aceito indevidamente '+action)
    p = state['physics']
    source = {k:p[k] for k in ('system_id','edit_token','revision','time')}
    source['body_id']=p['bodies'][0]['id']
    sun = invoke('mass',**source)
    assert sun['mass_solar']==1 and sun['revision']==0
    reject('mass',**dict(source,revision=1))
    reject('mass',**dict(source,body_id=p['bodies'][1]['id']))
    p['paused']=False
    reject('mass',**source)
    p['paused']=True
    assert state==original
    checks.append('gm_da_cena_pausada_guarda_e_dominio')
    requests = [
        dict(scenario='gravity',parameters=dict(radius_au=2)),
        dict(scenario='electromagnetic',parameters=dict(E_Vm=.5),controls={'electromagnetic':{'effects':{'magnetic_deflection':False}}}),
        dict(scenario='strong',parameters=dict(density_m3=2e20)),
        dict(scenario='weak',parameters=dict(species='be7'),controls={'weak':{'effects':{'electron_capture':False}}}),
        dict(scenario='stellar',controls={'weak':{'effects':{'pp_fusion':False}}})]
    trials={}
    for c in requests:
        key=c['scenario']
        response=invoke('calculate',configuration=c)
        default,trial=response['example'],response['trial']
        assert default['configuration']==forces.normalize({'scenario':key})
        assert default['physics_sha256']!=trial['physics_sha256']
        a,b=default['result'],trial['result']
        assert all(x<y for x,y in zip(b['time_s'],b['time_s'][1:]))
        if key=='gravity':
            assert math.isclose(b['reference']['g_m_s2'],a['reference']['g_m_s2']/4)
        if key=='electromagnetic':
            assert b['applied_fields']==dict(B_T=0,E_Vm=.5)
            assert all(v==[0,0,0] for v in b['particle_readings']['magnetic_force_N'])
        if key=='strong':
            assert math.isclose(b['time_s'][-1],a['time_s'][-1]/2)
        if key=='weak':
            assert b['applied_effects']==dict(electron_capture=False) and all(v==1 for v in b['curves'][0]['values'])
        if key=='stellar':
            assert b['applied_effects']==dict(pp=False,dp=True,he3he3=True)
            assert b['measurements'][0]['value']==0 and a['measurements'][0]['value']>0
        reject('save',configuration=c, name=key, configuration_sha256='0'*64)
        item=invoke('save',configuration=c, name=key, configuration_sha256=trial['configuration_sha256'])['item']
        trials[item['id']]=trial['physics_sha256']
        checks.append(key+'_comparacao_e_versao')
    assert len(invoke('list')['items'])==len(trials)==5
    for identifier,fingerprint in trials.items():
        opened=invoke('open',id=identifier)
        assert opened['restoration']=='same_generation' and opened['trial']['physics_sha256']==fingerprint
    bad=next(iter(trials))
    path=directory/bad/'latest.json'
    corrupted=json.loads(path.read_bytes())
    corrupted['configuration']['parameters']['radius_au']=3
    path.write_text(json.dumps(corrupted))
    reject('open',id=bad)
    reject('open',id='../latest')
    reject('calculate',configuration={'scenario':'binary'})
    reject('calculate',configuration={'scenario':'strong','parameters':{'density_m3':0}})
    result=invoke('list')
    assert len(result['items'])==4 and result['invalid']==1
    assert state==original and s.state()['bodies']==p['bodies']
    parameters = dict(scenario='gravity',parameters=dict(mass_solar=sun['mass_solar'],radius_au=2))
    sample_args = dict(configuration=parameters, name='Com origem',sample_token=sun['token'],
                       configuration_sha256=invoke('calculate',configuration=parameters)['trial']['configuration_sha256'])
    record = invoke('save',**sample_args)['item']
    studies._samples.clear()
    reject('save',**sample_args)
    reopened = invoke('open',id=record['id'])
    sample = reopened['sample']
    assert sample['token']!=sun['token'] and sample['body_id']==sun['body_id']
    assert sample['system_id']==s.system_id and sample['gm_m3_s2']==forces.GM_SUN
    assert invoke('save',**dict(sample_args,sample_token=sample['token']))['item']['id']!=record['id']
    different = dict(scenario='gravity',parameters=dict(mass_solar=2))
    reject('save',configuration=different,name='Origem incompatível',sample_token=sample['token'],
           configuration_sha256=invoke('calculate',configuration=different)['trial']['configuration_sha256'])
    assert invoke('open',id=identifier)['sample'] is None
    checks.append('origem_persistente_token_renovado_recusa_de_vinculo_falso')
    prior=ROOT/'output/original-flow-hotfix-product0.36.0/user/force-studies'
    saved=studies.command({'action':'list'},None,prior)
    assert saved['items'] and not saved['invalid']
    for row in saved['items']:
        assert studies.command(dict(action='open',id=row['id']),None,prior)['sample'] is None
    checks.append('arquivo_anterior_real_reabre_sem_atribuir_origem')
    checks.append('recalculo_geracao_integridade_e_isolamento')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--pipe',action='store_true')
    parser.add_argument('--label')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        if args.pipe:
            pipe(Path(tmp))
        else:
            assert args.label and args.label.isalnum()
            out=ROOT/'evidence'/('laboratory-samples-'+args.label+'.json')
            assert not out.exists()
            paths=(Path(__file__),STAGE/'preparation.json',STAGE/'app/force_studies.py',STAGE/'app/server.py',STAGE/'app/forces.py')
            proof=dict(installed=False,native_user_flow_accepted=False,checks=[],
                       sources_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in paths})
            verify(Path(tmp),proof['checks'])
            proof.update(accepted=True,completed=True)
            out.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
            print(proof['checks'])
