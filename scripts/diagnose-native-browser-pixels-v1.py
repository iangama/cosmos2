"""Pair native window and CEF bitmap reads; ordinary existing panel controls only."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import base64
import hashlib
import json
import time
import traceback
import urllib.request

from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
live=SourceFileLoader('browser_pixel_context',str(ROOT/'scripts/preserve-working-maps-session-v2.py')).load_module()


def main():
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);args=p.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder=ROOT/f'output/browser-pixels-{args.label}';out=ROOT/f'evidence/browser-pixels-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    proof=dict(accepted=False,completed=False,visual_accepted=False,captures=[],actions=[],
        scope='Focused existing Atlas100/150% panel toggle: genuine Windows input with paired unedited Windows capture and CDP-produced CEF bitmap. Read-only pixel localization, not Gaia delivery or prior feature/science re-audit.')
    state=lambda:json.load(urllib.request.urlopen('http://127.0.0.1:4700/api/state',timeout=10))
    session=json.loads((ROOT/'output/session.json').read_text());proof['session']=session
    assert session['localProductVersion']=='0.31.1'
    product=ROOT/'output/original-flow-hotfix-product0.31.1'
    proof['source_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),product/'build-manifest.json',ROOT/'scripts/cef_page_v2.py',ROOT/'scripts/ordinary_native_input_v9.py']}
    before=live.context();phase=live.material(state()['physics']);proof['native_context_before']=before
    window=None
    try:
        with Page() as page:
            page.wait_for_function('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"')
            window=OptionInput(session['app'],page)
            original_scale=page.evaluate('document.getElementById("ui-scale").value')
            original_panel=page.evaluate('document.getElementById("panel-toggle").getAttribute("aria-expanded")')
            def pair(name):
                time.sleep(.8)
                path=folder/(name+'-native-before.png');row=window.capture(path);row['sha256']=sha(path);proof['captures'].append(row)
                try:
                    result=page.call('Page.captureScreenshot',dict(format='png',fromSurface=True,captureBeyondViewport=False))
                    target=folder/(name+'-cef.png');target.write_bytes(base64.b64decode(result['data'],validate=True))
                    proof['captures'].append(dict(path=str(target),sha256=sha(target),method='Unedited CEF CDP bitmap'))
                except Exception:proof.setdefault('cef_capture_errors',[]).append(traceback.format_exc())
                path=folder/(name+'-native-after.png');row=window.capture(path);row['sha256']=sha(path);proof['captures'].append(row)
                proof.setdefault('DOM_readings',{})[name]=page.evaluate('({scale:document.getElementById("ui-scale").value,notice:document.getElementById("notice").textContent,panel:document.getElementById("panel-toggle").textContent,expanded:document.getElementById("panel-toggle").getAttribute("aria-expanded")})')
                out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
            pair('100-initial')
            window.select('#ui-scale','1.5');pair('150-initial')
            window.click('#panel-toggle');pair('150-toggle')
            window.click('#panel-toggle');pair('150-restored')
            assert page.evaluate('document.getElementById("panel-toggle").getAttribute("aria-expanded")')==original_panel
            window.select('#ui-scale',original_scale)
        after=live.context();proof['native_context_after']=after
        assert live.material(state()['physics'])==phase
        assert all(before[k]==after[k] for k in ['et','utc','paused','rate'])
        for key,value in before['navigation'].items():
            assert all(abs(a-b)<=1e-12 for a,b in zip(value,after['navigation'][key],strict=True)) if key=='Up' else value==after['navigation'][key],key
        assert all(sha(ROOT/n)==s for n,s in proof['source_sha256'].items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if window is not None:proof['actions']=window.actions
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','cef_capture_errors','failure']}),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
