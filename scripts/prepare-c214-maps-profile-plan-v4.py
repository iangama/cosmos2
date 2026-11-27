"""Seal selected code, gauge helpers and owner's saved files before map measurements."""
from pathlib import Path
import argparse
import hashlib
import json
import c214_maps_profile_contract_v1 as c
from native_clock_pair_v1 import FILES as CLOCK_FILES

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.30.1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(ch in 'abcdefghijklmnopqrstuvwxyz0123456789-' for ch in args.label)
    out=ROOT/f'evidence/c214-maps-profile-plan-{args.label}.json';assert not out.exists()
    sources={}
    for n in ['orbit-maps-delivery-20261126a','native-working-maps-20261126c','native-working-maps-visual-20261126b',
        'maps-native-clock-pair-20261127a','maps-native-frame-contract-20261127a','c214-profile-admission-20261114a','c214-profile-gpu-lifetimes-20261114a',
        'c214-history-v2-fixtures-20261121a','c214-history-bootstrap-20261121a','c214-profile-polls-admission-20261121a']:
        p=ROOT/'evidence'/(n+'.json');r=json.loads(p.read_text());assert r['accepted'] and r['completed'],n
        sources[p.relative_to(ROOT).as_posix()]=sha(p)
    manifest=json.loads((PRODUCT/'build-manifest.json').read_text())
    sources.update({(PRODUCT/n).relative_to(ROOT).as_posix():s for n,s in manifest['files_sha256'].items()})
    for p in list((ROOT/'scripts').glob('*.py'))+list(ROOT.glob('C2-14-MAPAS-PERFIL*.md'))+[PRODUCT/'build-manifest.json',*CLOCK_FILES]:
        sources[p.relative_to(ROOT).as_posix()]=sha(p)
    for n in ['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd','output/session.json']:
        sources[n]=sha(ROOT/n)
    protected={}
    for p in PRODUCT.rglob('*'):
        relative=p.relative_to(PRODUCT)
        if p.is_file() and relative.parts[0] not in {'app','data','__pycache__','execution-logs'} and '__pycache__' not in relative.parts:
            protected[p.relative_to(ROOT).as_posix()]=sha(p)
    protected['user/sessions/latest.json']=sha(ROOT/'user/sessions/latest.json')
    sources.update(protected)
    assert all(sha(ROOT/n)==s for n,s in sources.items())
    assert json.loads((ROOT/'config/local-working-product.json').read_text())['candidate']=='0.30.1'
    r=dict(accepted=True,completed=True,measurement_accepted=False,candidate='0.30.1',source_sha256=sources,
        protected_sha256=protected,engine_sha256=sha(ROOT/'.runtime-is4-stream/bin/OpenSpace.exe'),
        windows=c.WINDOWS,parameters=c.PARAMETERS,limits=c.LIMITS,warmup_s=30,frame_window_s=60,stable_samples=66,
        viewport=dict(width=1440,height=900,scale=1),
        scope='Admission only. Two new map windows in the existing selected native session; saved files and original phase/navigation must survive. No scientific rerun or inherited orbit/residence profile acceptance.')
    out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(accepted=True,windows=len(c.WINDOWS),sources=len(sources),protected=len(protected))))


if __name__=='__main__':main()
