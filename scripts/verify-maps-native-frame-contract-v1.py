"""Known native frame sequences keep every inherited rule and the declared map dimensions."""
from pathlib import Path
import copy
import hashlib
import json

import c214_maps_frame_admission_v1 as maps
import expanded_residency_contract_v4 as old

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'evidence/maps-native-frame-contract-20261127a.json'


def reject(capture,wall=60):
    try:
        maps.frames(capture,wall,steady=True)
    except ValueError as error:
        return str(error)
    raise AssertionError('Invalid frame fixture accepted.')


def main():
    assert not OUT.exists()
    capture=dict(width=1440,height=900,invalid_samples=0,capacity_reached=False,samples_s=[.2]+[.01]*6000)
    measured=maps.frames(capture,60,steady=True)
    inherited=old.frames(capture | dict(width=1920,height=1080),60,steady=True)
    assert {key:measured[key] for key in inherited}==inherited
    assert measured['frames']==6000 and measured['excluded_initial_intervals']==1
    assert measured['interval_s']==60 and measured['maximum_ms']==10
    cases={}
    cases['wrong_dimensions']=reject(capture | dict(width=1920,height=1080))
    cases['truncated']=reject(capture | dict(capacity_reached=True))
    cases['invalid_sample_counter']=reject(capture | dict(invalid_samples=1))
    cases['duration']=reject(capture,59)
    for name,value in [('internal_hitch',.2),('negative',-.01),('nan',float('nan'))]:
        changed=copy.deepcopy(capture);changed['samples_s'][3000]=value;cases[name]=reject(changed)
    dictionary={str(i+1):value for i,value in enumerate(capture['samples_s'])}
    assert maps.frames(capture | dict(samples_s=dictionary),60,steady=True)==measured
    dictionary.pop('2');cases['missing_index']=reject(capture | dict(samples_s=dictionary))
    sources=[Path(__file__),Path(maps.__file__),Path(old.__file__),ROOT/'C2-14-MAPAS-PERFIL-REVISAO-E-20261127.md']
    result=dict(accepted=True,completed=True,synthetic=measured,refusals=cases,
        source_sha256={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        scope='Synthetic frame-contract fixture: declared1440x900, unchanged statistics/limits/exclusion. No reinterpretation of refused captures and no product/GPU/performance admission.')
    OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(accepted=True,refusals=len(cases),frames=measured['frames'])))


if __name__=='__main__':main()
