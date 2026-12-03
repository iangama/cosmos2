"""Saved0311→sealed0322 ordinary Gaia controls with paired pixels→saved0311 rollback."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request

import psutil
from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput
from ordinary_native_input_v9 import NativeInput

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
live=SourceFileLoader('gaia_pixels_live',str(ROOT/'scripts/preserve-working-maps-session-v2.py')).load_module()


def get(path='/api/state'):
    return json.load(urllib.request.urlopen('http://127.0.0.1:4700'+path,timeout=20))


def main():
    folder=ROOT/'output/gaia-browser-pixels-20261128b';out=ROOT/'evidence/gaia-browser-pixels-20261128b.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    proof=dict(accepted=False,completed=False,visual_accepted=False,captures=[],actions=[],
        scope='New pixel localization only: Save0311 original, temporary sealed0322/default browser from original cmd, ordinary Gaia150% transitions, pair Windows and CEF image, restore layer, Save0322, restore0311 original cmd and Load saved phase. No scientific re-audit or Gaia delivery.')
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    def current():return json.loads((ROOT/'output/session.json').read_text())
    def preserve(version):
        p=subprocess.run([sys.executable,'-Xutf8',str(ROOT/f'scripts/preserve-working-stars-layer-session-v{version}.py')],cwd=ROOT,capture_output=True,text=True)
        proof.setdefault('preserve_commands',[]).append(dict(version=version,returncode=p.returncode,output=p.stdout,errors=p.stderr));save();assert p.returncode==0,p.stdout+p.stderr
    def close(session):
        NativeInput(session['app']).key(115,alt=True)
        for key in ['app','server','launcher']:
            try:psutil.Process(session[key]).wait(timeout=40)
            except psutil.NoSuchProcess:pass
    def entries(receipt):
        saved=json.loads((ROOT/'evidence'/receipt).read_text());assert saved['accepted']
        for name in ['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']:
            row=next(r for r in saved['files'] if r['source']==name);source=ROOT/row['preserved'];assert sha(source)==row['sha256'];shutil.copy2(source,ROOT/name)
    def open_saved(version):
        began=time.time();os.startfile(str(ROOT/'Iniciar-Cosmos2.cmd'));end=time.monotonic()+300
        while True:
            try:
                s=current();assert s['localProductVersion']==version and psutil.Process(s['app']).create_time()>=began-1
                assert (ROOT/'output/bootstrap-ui.json').stat().st_mtime>=began-1
                break
            except (OSError,ValueError,KeyError,AssertionError,psutil.NoSuchProcess):
                assert time.monotonic()<end;time.sleep(.2)
        with Page() as page:
            page.wait_for_function('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"',timeout=60000)
            window=OptionInput(s['app'],page);window.click('#experiment');page.wait_for_function('!pending&&appState.mode==="experiment"')
            window.click('#load');page.wait_for_function('!pending&&appState.physics?.paused')
            assert live.material(get()['physics'])==phase
            window.click('#atlas');page.wait_for_function('!pending&&appState.mode==="atlas"')
            proof['actions']+=window.actions
        return s
    candidate=None;initial=None
    try:
        initial=current();assert initial['localProductVersion']=='0.31.1'
        phase=live.material(get()['physics']);assert phase['paused'];proof['phase_before']=phase
        saved=json.loads((ROOT/'evidence/stars-layer-session-preservation-20261128f.json').read_text());assert saved['accepted'] and saved['session']==initial and saved['physical_after']==phase
        assert all(sha(ROOT/r['source'])==sha(ROOT/r['preserved'])==r['sha256'] for r in saved['files'])
        candidate_product=ROOT/'output/original-flow-hotfix-product0.32.2'
        manifest=json.loads((candidate_product/'build-manifest.json').read_text());assert all(sha(candidate_product/n)==s for n,s in manifest['files_sha256'].items())
        metadata=json.loads((candidate_product/'gravity-sessions/latest.json').read_text());assert metadata['system_id']==phase['system_id'] and metadata['revision']==phase['revision']
        old_saved=json.loads((ROOT/'evidence/stars-layer-session-preservation-20261128e.json').read_text());assert old_saved['accepted']
        old_latest=next(r for r in old_saved['files'] if r['source']=='output/original-flow-hotfix-product0.32.2/gravity-sessions/latest.json')
        assert sha(candidate_product/'gravity-sessions/latest.json')==sha(ROOT/old_latest['preserved'])==old_latest['sha256']
        baseline=ROOT/'output/original-flow-hotfix-product0.31.1/gravity-sessions';incoming=json.loads((baseline/'latest.json').read_text())
        assert sha(baseline/incoming['binary'])==incoming['sha256']
        destination=candidate_product/'gravity-sessions'/incoming['binary']
        if destination.exists():assert sha(destination)==incoming['sha256']
        else:shutil.copy2(baseline/incoming['binary'],destination)
        temporary=candidate_product/'gravity-sessions/latest-pixel-trial.tmp';shutil.copy2(baseline/'latest.json',temporary);temporary.replace(candidate_product/'gravity-sessions/latest.json')
        proof['candidate_input_adopted']=dict(preserved_previous_latest_sha256=old_latest['sha256'],new_latest_sha256=sha(baseline/'latest.json'),binary_sha256=incoming['sha256'],reason='Use the exact current native Save bytes; equal visible phase does not imply equal saved binary metadata.')
        save()
        proof['source_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),candidate_product/'build-manifest.json',ROOT/'scripts/preserve-working-stars-layer-session-v6.py',ROOT/'scripts/preserve-working-stars-layer-session-v7.py']}
        close(initial);proof['initial_closed']=True;save()
        entries('stars-layer-session-preservation-20261128d.json');proof['candidate_selected']=True;save()
        candidate=open_saved('0.32.2');proof['candidate_session']=candidate;save()
        before=live.context();proof['candidate_context_before']=before
        with Page() as page:
            window=OptionInput(candidate['app'],page)
            def click(selector,expr=None):
                proof['step']=selector;save();window.click(selector)
                if expr:page.wait_for_function(expr,timeout=45000)
            def settled():
                end=time.monotonic()+45
                while get('/api/star-layer/state')['busy']:
                    assert time.monotonic()<end;time.sleep(.1)
            def pair(name):
                time.sleep(.8)
                target=folder/(name+'-native-before.png');row=window.capture(target);row['sha256']=sha(target);proof['captures'].append(row)
                try:
                    result=page.call('Page.captureScreenshot',dict(format='png',fromSurface=True,captureBeyondViewport=False))
                    target=folder/(name+'-cef.png');target.write_bytes(base64.b64decode(result['data'],validate=True));proof['captures'].append(dict(path=str(target),sha256=sha(target),method='Unedited CEF CDP bitmap'))
                except Exception:proof.setdefault('cef_capture_errors',[]).append(traceback.format_exc())
                target=folder/(name+'-native-after.png');row=window.capture(target);row['sha256']=sha(target);proof['captures'].append(row)
                proof.setdefault('DOM_readings',{})[name]=page.evaluate('({summary:document.querySelector("#gaia-layer-panel summary").textContent,status:document.getElementById("gaia-layer-status").textContent,checkbox:document.getElementById("gaia-layer-visible").parentElement.textContent})');save()
            window.select('#ui-scale','1.5')
            click('#open-content','location.pathname==="/content.html"');click('#star-catalog-link','location.pathname==="/stars.html"')
            click('#show-gaia-layer','location.pathname==="/"&&document.getElementById("gaia-layer-panel").open&&appState&&!pending')
            click('#gaia-layer-load');settled();assert get('/api/star-layer/state')['count']==100000;pair('150-visible')
            click('#gaia-layer-visible');settled();pair('150-hidden')
            click('#gaia-layer-visible');settled();pair('150-visible-again')
            click('#gaia-layer-restore');settled();pair('150-restored')
            click('#gaia-layer-catalogue','location.pathname==="/stars.html"');click('#back-content','location.pathname==="/content.html"')
            click('header a.back','location.pathname==="/"&&appState&&!pending');window.select('#ui-scale','1')
            proof['actions']+=window.actions
        after=live.context();proof['candidate_context_after']=after
        assert live.material(get()['physics'])==phase and all(before[k]==after[k] for k in ['et','utc','paused','rate'])
        preserve(7);proof['diagnostic_completed']=True;save()
    except Exception:proof['failure']=traceback.format_exc();save()
    finally:
        if proof.get('initial_closed'):
            try:
                s=current()
                if s.get('localProductVersion')=='0.32.2' and psutil.pid_exists(s['app']):close(s)
                entries('stars-layer-session-preservation-20261128f.json')
                restored=open_saved('0.31.1');proof['restored_session']=restored
                proof['phase_after']=live.material(get()['physics']);assert proof['phase_after']==phase
                proof['baseline_restored']=True
            except Exception:proof['restore_failure']=traceback.format_exc()
        proof['completed']=proof.get('diagnostic_completed',False) and proof.get('baseline_restored',False)
        proof['accepted']=proof['completed'] and 'failure' not in proof
        save()
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','baseline_restored','failure','restore_failure']}),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
