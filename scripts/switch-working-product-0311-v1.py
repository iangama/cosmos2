"""Normally close the saved0.31.0 session and select only the targeted content correction."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import shutil
import time
import traceback
import psutil
from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'output/original-flow-hotfix-product0.31.0'
NEW=ROOT/'output/original-flow-hotfix-product0.31.1'
OUT=ROOT/'evidence/working-product-switch-stars-20261127c.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not OUT.exists()
    proof=dict(accepted=False,completed=False,copied=[],scope='Normal shutdown after original Save and local reversible UI-only selection. Original catalogue100% subchecks retained; native return correction and150% journey still pending.')
    try:
        idle=SourceFileLoader('stars_correction_idle',str(ROOT/'scripts/preserve-working-stars-session-v1.py')).load_module()
        live=SourceFileLoader('stars_correction_live',str(ROOT/'scripts/preserve-working-stars-session-v2.py')).load_module()
        saved_path=ROOT/'evidence/stars-session-preservation-20261127b.json';saved=json.loads(saved_path.read_text())
        assert saved['accepted'] and saved['completed']
        assert all(sha(ROOT/r['source'])==sha(ROOT/r['preserved'])==r['sha256'] for r in saved['files'])
        prepared=['scripts/open-working-cosmos2-v9.py','scripts/launch-working-cosmos2-v9.py',
            'scripts/rollback-working-product-0311.py','scripts/verify-working-stars-entry-v3.py','scripts/verify-native-working-stars-v2.py']
        proof['prepared_sha256']={name:sha(ROOT/name) for name in prepared}
        entry=SourceFileLoader('stars_correction_entry',str(ROOT/'scripts/open-working-cosmos2-v9.py')).load_module()
        choice,product,runtime=entry.selection();assert type(choice) is dict and product==OLD
        proposed=dict(choice,product=NEW.relative_to(ROOT).as_posix(),candidate='0.31.1')
        assert entry.selection(proposed)[0]==proposed
        session=json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'));assert session==saved['session']
        assert live.material(live.get('/api/state')['physics'])==saved['physical_after']
        proof['native_context_before_close']=live.context()
        before,after=saved['context_after'],proof['native_context_before_close']
        assert all(before[k]==after[k] for k in ['et','utc','paused','rate'])
        for key,value in before['navigation'].items():
            assert all(abs(a-b)<=1e-12 for a,b in zip(value,after['navigation'][key],strict=True)) if key=='Up' else value==after['navigation'][key],key
        engine=psutil.Process(session['app']);assert engine.create_time()==saved['processes']['app']['created']
        with Page() as page:
            assert page.evaluate('location.pathname==="/"&&appState.mode==="atlas"&&!pending')
            window=OptionInput(session['app'],page);window.key(115,alt=True)
            proof['app_exit']=engine.wait(timeout=30);proof['close_actions']=window.actions
        assert proof['app_exit']==0
        end=time.monotonic()+40;lifecycle=None
        while time.monotonic()<end:
            for record in (ROOT/'output/local-product-launches').glob('*/process-result.json'):
                metadata=record.parent/'session.json'
                if metadata.exists() and json.loads(metadata.read_text()).get('app')==session['app']:
                    lifecycle=json.loads(record.read_text());proof['process_result']=record.relative_to(ROOT).as_posix();break
            if lifecycle:break
            time.sleep(.2)
        assert lifecycle and lifecycle['completed'] and lifecycle['server_exit']==0
        proof['idle_after_close']=idle.idle()
        assert all(sha(ROOT/r['source'])==sha(ROOT/r['preserved'])==r['sha256'] for r in saved['files'])
        for row in saved['files']:
            relative=Path(row['source'])
            if relative.is_relative_to(OLD.relative_to(ROOT)) and relative.name!='build-manifest.json':
                target=NEW/relative.relative_to(OLD.relative_to(ROOT));assert not target.exists(),str(target)
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/row['preserved'],target)
                assert sha(target)==row['sha256'];proof['copied'].append(dict(path=target.relative_to(ROOT).as_posix(),sha256=row['sha256']))
        proposed['scope']='GaiaDR3 data consultation with corrected data-page return; local native correction/150% journey pending. No3D stellar exploration or milestone promotion.'
        path=ROOT/'config/local-working-product-stars.tmp';path.write_text(json.dumps(proposed,indent=2)+'\n',encoding='utf8');path.replace(ROOT/'config/local-working-product.json')
        body='@echo off\ncd /d "%~dp0"\n"%~dp0.tooling\\python\\Scripts\\python.exe" -Xutf8 "%~dp0scripts\\open-working-cosmos2-v9.py"\nif errorlevel 1 (\n  pause\n  exit /b 1\n)\nexit /b 0\n'
        names=['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']
        for name in names[1:]:(ROOT/name).write_text(body,encoding='utf8',newline='')
        proof['entry_sha256']={name:sha(ROOT/name) for name in names}
        assert entry.selection()[0]['candidate']=='0.31.1'
        proof.update(accepted=True,completed=True,script_sha256=sha(Path(__file__)),preservation_sha256=sha(saved_path))
    except Exception:proof['failure']=traceback.format_exc()
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','app_exit','failure']}|dict(copied=len(proof['copied'])),ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
