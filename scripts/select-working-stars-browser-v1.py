"""Idle-only reversible browser transport trial; scientific product files stay identical."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import shutil
import traceback

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out=ROOT/'evidence/working-product-switch-stars-browser-20261128a.json';assert not out.exists()
    proof=dict(accepted=False,completed=False,scope='Idle reversible software-CEF texture trial only; product0322 bytes unchanged. No native visual or performance acceptance; prior map profile belongs to prior browser configuration.')
    saved_path=ROOT/'evidence/stars-layer-session-preservation-20261128d.json';names=['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']
    try:
        idle=SourceFileLoader('browser_trial_idle',str(ROOT/'scripts/preserve-working-stars-layer-session-v1.py')).load_module();proof['idle_before']=idle.idle()
        saved=json.loads(saved_path.read_text());assert saved['accepted'] and saved['completed']
        assert all(sha(ROOT/r['source'])==sha(ROOT/r['preserved'])==r['sha256'] for r in saved['files'])
        choice=json.loads((ROOT/names[0]).read_text());assert choice['candidate']=='0.32.2'
        choice['browserRendering']='software';choice['scope']='Gaia scene layer with software browser texture trial; native visual review pending. C2-04 partial; prior browser performance profile does not measure this configuration.'
        temporary=ROOT/'config/local-working-product.tmp';temporary.write_text(json.dumps(choice,ensure_ascii=False,indent=2)+'\n',encoding='utf8');temporary.replace(ROOT/names[0])
        body='@echo off\ncd /d "%~dp0"\n"%~dp0.tooling\\python\\Scripts\\python.exe" -Xutf8 "%~dp0scripts\\open-working-cosmos2-v13.py"\nif errorlevel 1 (\n  pause\n  exit /b 1\n)\nexit /b 0\n'
        for name in names[1:]:(ROOT/name).write_text(body,encoding='utf8',newline='')
        entry=SourceFileLoader('browser_trial_entry',str(ROOT/'scripts/open-working-cosmos2-v13.py')).load_module();assert entry.selection()[0]['browserRendering']=='software'
        proof['idle_after']=idle.idle();proof['entry_sha256']={n:sha(ROOT/n) for n in names}
        proof.update(accepted=True,completed=True,preservation_sha256=sha(saved_path),source_sha256={n:sha(ROOT/n) for n in ['scripts/open-working-cosmos2-v13.py','scripts/launch-working-cosmos2-v13.py',Path(__file__).relative_to(ROOT).as_posix()]})
    except Exception:
        proof['failure']=traceback.format_exc()
        saved=json.loads(saved_path.read_text())
        for name in names:
            row=next(r for r in saved['files'] if r['source']==name);assert sha(ROOT/row['preserved'])==row['sha256'];shutil.copy2(ROOT/row['preserved'],ROOT/name)
        proof['rollback_applied']=True
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','failure','rollback_applied']}),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
