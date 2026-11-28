"""Preserve an idle owner's files before the Gaia native layer candidate; refuse a live session."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import shutil
import socket
import traceback
import psutil

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'output/original-flow-hotfix-product0.31.1'
FOLDER=ROOT/'output/stars-layer-session-preservation-20261128a'
OUT=ROOT/'evidence/stars-layer-session-preservation-20261128a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def idle():
    processes=[]
    for p in psutil.process_iter(['pid','name','exe','cmdline']):
        try:
            name=(p.info['name'] or '').lower()
            if name=='openspace.exe' or (name.startswith('python') and
                any('cosmos2' in a.lower() and any(s in a.lower() for s in ['server.py','launch-working','open-working'])
                    for a in p.info['cmdline'] or [])):
                processes.append(p.info)
        except (psutil.NoSuchProcess,psutil.AccessDenied):
            continue
    with socket.socket() as s:
        s.settimeout(2);connected=s.connect_ex(('127.0.0.1',4700))==0
    result=dict(utc=dt.datetime.now(dt.timezone.utc).isoformat(),processes=processes,port4700_connected=connected)
    assert not processes and not connected, 'Live session: preserve through its original Save button before switching.'
    return result


def main():
    assert os.name=='nt' and not OUT.exists() and not FOLDER.exists()
    FOLDER.mkdir()
    proof=dict(accepted=False,completed=False,files=[],scope='Idle disk preservation; no live camera, epoch or phase capture claimed. Refuses running engine/server. No selection or shortcut change.')
    try:
        proof['idle_before']=idle()
        choice=json.loads((ROOT/'config/local-working-product.json').read_text())
        assert choice['candidate']=='0.31.1' and ROOT/choice['product']==OLD
        manifest=json.loads((OLD/'build-manifest.json').read_text())
        assert all(sha(OLD/n)==s for n,s in manifest['files_sha256'].items())
        selected=[]
        for p in OLD.rglob('*'):
            relative=p.relative_to(OLD)
            if p.is_file() and relative.parts[0] not in {'app','data','__pycache__'} and '__pycache__' not in relative.parts:
                selected.append((p,Path('mutable-state')/relative))
        for p in (ROOT/'user').rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:selected.append((p,Path('root-user')/p.relative_to(ROOT/'user')))
        names=['config/local-working-product.json','config/window.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd',
            'Abrir-Planetas-e-Luas.cmd','output/session.json','scripts/open-working-cosmos2-v4.py',
            'scripts/launch-working-cosmos2-v4.py','scripts/open-working-cosmos2-v5.py','scripts/launch-working-cosmos2-v5.py',
            'scripts/open-working-cosmos2-v6.py','scripts/launch-working-cosmos2-v6.py',
            'scripts/open-working-cosmos2-v9.py','scripts/launch-working-cosmos2-v9.py','.runtime-is4-stream/cosmos2.cfg']
        selected.extend((ROOT/n,Path('entry-before')/n) for n in names)
        for source,relative in selected:
            assert source.resolve().is_relative_to(ROOT)
            destination=FOLDER/relative;destination.parent.mkdir(parents=True,exist_ok=True)
            digest=sha(source);shutil.copy2(source,destination)
            assert sha(source)==sha(destination)==digest
            proof['files'].append(dict(source=source.relative_to(ROOT).as_posix(),preserved=destination.relative_to(ROOT).as_posix(),sha256=digest,bytes=source.stat().st_size))
        saved=json.loads((OLD/'gravity-sessions/latest.json').read_text())
        assert sha(OLD/'gravity-sessions'/saved['binary'])==saved['sha256']
        proof['saved_phase_metadata']={k:saved.get(k) for k in ['schema','binary','sha256','system_id','revision','body_count']}
        proof['historical_session']=json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
        proof['idle_after']=idle()
        assert all(sha(ROOT/r['source'])==sha(ROOT/r['preserved'])==r['sha256'] for r in proof['files'])
        proof['script_sha256']=sha(Path(__file__))
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','saved_phase_metadata','failure']}|dict(files=len(proof['files'])),ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
