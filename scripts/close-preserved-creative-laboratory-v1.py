"""Normally close exactly the saved0326 owner session before a candidate swap."""
from pathlib import Path
import hashlib
import json
import traceback
import psutil
from ordinary_native_input_v10 import NativeInput

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out=ROOT/'evidence/creative-laboratory-session-close-20261203a.json';assert not out.exists()
    proof=dict(accepted=False,completed=False,scope='Normal Windows AltF4 of the exact previously saved owner app; wait for its own app/server/launcher. No force termination or cross-process continuity claim.')
    try:
        path=ROOT/'evidence/creative-laboratory-session-preservation-20261203b.json'
        saved=json.loads(path.read_text());assert saved['accepted'] and saved['completed']
        session=json.loads((ROOT/'output/session.json').read_text());assert session==saved['session']
        assert all(sha(ROOT/r['source'])==sha(ROOT/r['preserved'])==r['sha256'] for r in saved['files'])
        for kind,expected in saved['processes'].items():
            process=psutil.Process(session[kind]);assert process.create_time()==expected['created'] and process.exe()==expected['exe']
        window=NativeInput(session['app']);window.focus();window.key(115,alt=True)
        proof['actions']=window.actions
        proof['processes']={}
        for kind in ('app','server','launcher'):
            try:process=psutil.Process(session[kind]);code=process.wait(timeout=60)
            except psutil.NoSuchProcess:code=None
            proof['processes'][kind]=dict(pid=session[kind],exited=True,exit_code=code)
        assert all(sha(ROOT/r['source'])==r['sha256'] for r in saved['files'])
        proof.update(accepted=True,completed=True,preservation_sha256=sha(path),script_sha256=sha(Path(__file__)))
    except Exception:proof['failure']=traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ('accepted','completed','failure')}),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
