"""Start Gaia candidate through the original Windows shortcut; preserve one native session."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import time
import traceback

import psutil
from cef_page_v3 import Page
from ordinary_option_input_v4 import OptionInput
from ordinary_native_input_v11 import NativeInput, user

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.33.0'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def current():
    session=json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
    assert Path(session['serverScript']).resolve()==PRODUCT/'app/server.py'
    for key in ['app','server','launcher']:assert psutil.Process(session[key]).is_running()
    return session


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder=ROOT/f'output/creative-laboratory-entry-{args.label}';out=ROOT/f'evidence/creative-laboratory-entry-{args.label}.json'
    assert os.name=='nt' and not folder.exists() and not out.exists();folder.mkdir()
    proof=dict(accepted=False,completed=False,entries=[],scope='Original Windows cmd startup and shared entries only, actual renderer. Integrated laboratory owner journey remains separate and pending.')
    try:
        switch=json.loads((ROOT/'evidence/working-product-switch-creative-laboratory-20261203a.json').read_text())
        assert switch['accepted'] and all(sha(ROOT/name)==value for name,value in switch['entry_sha256'].items())
        started=time.time();os.startfile(str(ROOT/'Iniciar-Cosmos2.cmd'))
        end=time.monotonic()+300
        while True:
            try:
                session=current();assert psutil.Process(session['app']).create_time()>=started-1
                assert (ROOT/'output/bootstrap-ui.json').stat().st_mtime>=started-1
                break
            except (OSError,ValueError,KeyError,AssertionError,psutil.NoSuchProcess):
                assert time.monotonic()<end,'Original cmd startup timeout';time.sleep(.2)
        proof['session']=session
        for key in ['app','server','launcher']:
            process=psutil.Process(session[key]);proof[key]=dict(pid=process.pid,exe=process.exe(),created=process.create_time())
        for name in ['Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']:
            os.startfile(str(ROOT/name));time.sleep(3);assert current()==session
            engines=[p.pid for p in psutil.process_iter(['name']) if (p.info['name'] or '').lower()=='openspace.exe']
            assert engines==[session['app']]
            proof['entries'].append(dict(name=name,sha256=sha(ROOT/name),same_session=True))
        restore_window=NativeInput(session['app']);user.ShowWindow(restore_window.hwnd,6);assert user.IsIconic(restore_window.hwnd)
        os.startfile(str(ROOT/'Iniciar-Cosmos2.cmd'));deadline=time.monotonic()+60
        while user.IsIconic(restore_window.hwnd):
            assert time.monotonic()<deadline,'Original shortcut did not restore the minimized owner window';time.sleep(.1)
        assert current()==session;proof['minimized_original_shortcut_restored']=True
        time.sleep(2)
        with Page() as page:
            page.wait_for_function('location.pathname==="/"&&appState&&!pending',timeout=60000)
            window=OptionInput(session['app'],page);window.select('#ui-scale','1')
            assert page.evaluate('appState.mode==="atlas"')
            path=folder/'original-cmd-atlas.png';proof['capture']=window.capture(path);proof['capture']['sha256']=sha(path)
            proof['actions']=window.actions
        proof['manifest_sha256']=sha(PRODUCT/'build-manifest.json');proof['script_sha256']=sha(Path(__file__))
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','entries','failure']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
