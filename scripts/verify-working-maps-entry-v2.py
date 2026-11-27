"""Shell-open the original cmd entries and observe one real native session."""
from pathlib import Path
import hashlib
import json
import os
import time
import traceback
import psutil
from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.30.1'
FOLDER=ROOT/'output/working-maps-entry-20261126b'
OUT=ROOT/'evidence/working-maps-entry-20261126b.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def current():
    session=json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
    assert Path(session['serverScript']).resolve()==PRODUCT/'app/server.py'
    for key in ['app','server','launcher']:assert psutil.Process(session[key]).is_running()
    return session


def main():
    assert os.name=='nt' and not OUT.exists() and not FOLDER.exists();FOLDER.mkdir()
    proof=dict(accepted=False,completed=False,entries=[],scope='Windows shell opens original cmd files; header navigation and UI scale use genuine Windows input. Read-only DOM and process observation.')
    try:
        switch=json.loads((ROOT/'evidence/working-product-switch-20261126c.json').read_text());assert switch['accepted']
        assert all(sha(ROOT/n)==s for n,s in switch['entry_sha256'].items())
        started=time.time();os.startfile(str(ROOT/'Iniciar-Cosmos2.cmd'))
        deadline=time.monotonic()+300
        while True:
            try:
                session=current()
                assert psutil.Process(session['app']).create_time()>=started-1
                assert (ROOT/'output/bootstrap-ui.json').stat().st_mtime>=started-1
                break
            except (OSError,ValueError,KeyError,AssertionError,psutil.NoSuchProcess):
                assert time.monotonic()<deadline,'Original cmd startup timeout';time.sleep(.2)
        proof['session']=session
        for key in ['app','server','launcher']:
            p=psutil.Process(session[key]);proof[key]=dict(pid=p.pid,exe=p.exe(),cmdline=p.cmdline(),created=p.create_time())
        for n in ['Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']:
            os.startfile(str(ROOT/n));time.sleep(3)
            assert current()==session
            engines=[p.pid for p in psutil.process_iter(['name']) if (p.info['name'] or '').lower()=='openspace.exe']
            assert engines==[session['app']],engines
            proof['entries'].append(dict(name=n,sha256=sha(ROOT/n),same_session=True,engine_pids=engines))
        with Page() as page:
            page.wait_for_function('location.pathname==="/"&&appState&&!pending',timeout=60000)
            window=OptionInput(session['app'],page)
            window.select('#ui-scale','1')
            assert page.evaluate('appState.mode==="atlas"')
            path=FOLDER/'original-cmd-atlas.png';proof['capture']=window.capture(path);proof['capture']['sha256']=sha(path)
            proof['actions']=window.actions
        proof['manifest_sha256']=sha(PRODUCT/'build-manifest.json');proof['script_sha256']=sha(Path(__file__))
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','entries','failure']},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
