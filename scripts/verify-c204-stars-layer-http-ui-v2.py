"""Isolated real HTTP and Chromium checks for the new layer entry/error controls only."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/c204-stars-layer-staging-v1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}))


def main():
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);args=p.parse_args()
    assert re.fullmatch('[a-z0-9-]{1,20}',args.label)
    folder=ROOT/f'output/c204-stars-layer-http-ui-{args.label}';out=ROOT/f'evidence/c204-stars-layer-http-ui-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    with socket.socket() as check:
        check.settimeout(.5);assert check.connect_ex(('127.0.0.1',4682))!=0,'This disconnected-renderer test requires no live engine.'
    prepared=json.loads((STAGE/'preparation.json').read_text())
    sources={(STAGE/n).relative_to(ROOT).as_posix():s for n,s in prepared['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),STAGE/'preparation.json']})
    protected={n:sha(ROOT/n) for n in ['output/session.json','config/local-working-product.json','Iniciar-Cosmos2.cmd']}
    proof=dict(accepted=False,completed=False,checks=[],refusals=[],captures=[],javascript_errors=[],source_sha256=sources,protected_sha256=protected,
        native_user_flow_accepted=False,scope='Isolated actual loopback HTTP/new-entry/error controls in headless Chromium100/150%; disconnected real renderer. No native loading, original owner journey or science re-audit.')
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    base=f'http://127.0.0.1:{port}';process=browser=None
    def call(path,body=None,status=200):
        request=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        try:
            with OPENER.open(request,timeout=12) as response:code=response.status;data=json.load(response)
        except urllib.error.HTTPError as error:code=error.code;data=json.load(error)
        assert code==status,(path,code,data)
        return data
    def settled():
        end=time.monotonic()+15
        while True:
            state=call('/api/star-layer/state')
            if not state['busy']:return state
            assert time.monotonic()<end;time.sleep(.03)
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        assert all(sha(ROOT/n)==s for n,s in sources.items())
        env=os.environ.copy();env.update(COSMOS2_ROOT=str(ROOT),COSMOS2_STORAGE=str(folder/'private-storage'))
        with (folder/'server.log').open('xb') as log:
            process=subprocess.Popen([sys.executable,'-u','-Xutf8',str(STAGE/'app/server.py'),'--port',str(port)],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
        proof['server_pid']=process.pid;save()
        end=time.monotonic()+40
        while True:
            assert process.poll() is None,'Server stopped before readiness.'
            try:call('/health');break
            except OSError:assert time.monotonic()<end;time.sleep(.04)
        initial=call('/api/star-layer/state');assert initial['phase']=='idle' and not initial['active']
        assert not (STAGE/'star-layer-session.json').exists()
        for path,body in [('/api/star-layer/state?extra=1',None),('/api/star-layer/command',{}),
            ('/api/star-layer/command',{'action':'unknown'}),('/api/star-layer/command',{'action':'load','visible':False}),
            ('/api/star-layer/command',{'action':'visibility','visible':1}),('/api/star-layer/command',{'action':'visibility','visible':True})]:
            assert call(path,body,status=400)['ok'] is False;proof['refusals'].append(dict(path=path,body=body))
        call('/api/star-layer/command',dict(action='load'))
        began=time.perf_counter();call('/health');proof['health_during_load_seconds']=time.perf_counter()-began
        assert proof['health_during_load_seconds']<1
        state=settled();assert state['phase']=='error' and not state['active'] and not state['recovery_required']
        assert not (STAGE/'star-layer-session.json').exists()
        proof['checks'].append('real_HTTP_lazy_state_invalid_commands_background_load_and_disconnected_renderer_failure')
        with sync_playwright() as pw:
            exe=Path(pw.chromium.executable_path)
            if not exe.is_file():exe=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
            assert exe.is_file()
            browser=pw.chromium.launch(headless=True,executable_path=str(exe),args=['--disable-background-networking'])
            for scale in [1,1.5]:
                context=browser.new_context(viewport=dict(width=1440,height=900),device_scale_factor=1)
                context.add_init_script("localStorage.setItem('cosmos2-ui-scale',"+json.dumps(str(scale))+")")
                context.route('**/api/atlas/state',lambda route:route.fulfill(status=503,json=dict(ok=False,error='Atlas externo fora deste teste isolado.')))
                context.route('**/api/navigation/**',lambda route:route.fulfill(status=503,json=dict(ok=False,error='Navegação externa fora deste teste isolado.')))
                page=context.new_page();page.on('pageerror',lambda error:proof['javascript_errors'].append(str(error)))
                proof['step']=str(scale)+':catalogue-entry';save()
                page.goto(base+'/stars.html?q=Gaia+DR3')
                expect(page.locator('#search-stars')).to_be_enabled()
                page.locator('.star-row').first.click()
                expect(page.locator('#source-card')).to_be_visible()
                source=page.locator('.source-id').inner_text()
                expect(page.locator('#show-gaia-layer')).to_be_visible()
                page.locator('#show-gaia-layer').click()
                expect(page.locator('#gaia-layer-panel')).to_have_attribute('open','')
                expect(page.locator('#gaia-layer-load')).to_be_enabled()
                assert page.evaluate('Number(getComputedStyle(document.body).zoom)')==scale
                back=page.locator('#gaia-layer-catalogue').get_attribute('href')
                assert 'q=Gaia+DR3' in back and source.split(':')[-1] in back,back
                page.locator('#gaia-layer-load').click()
                proof['step']=str(scale)+':loading-error';save()
                expect(page.locator('#gaia-layer-status')).to_contain_text('Não foi possível carregar',timeout=30000)
                expect(page.locator('#gaia-layer-load')).to_be_enabled()
                expect(page.locator('#gaia-layer-load')).to_have_text('Tentar carregar Gaia novamente')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                rect=page.locator('#gaia-layer-load').bounding_box();assert rect and rect['x']>=0 and rect['y']>=0 and rect['x']+rect['width']<=1441 and rect['y']+rect['height']<=901
                shot=folder/('error-'+str(scale).replace('.','-')+'.png');page.screenshot(path=str(shot));proof['captures'].append(dict(path=shot.relative_to(ROOT).as_posix(),sha256=sha(shot)))
                page.locator('#gaia-layer-catalogue').click();expect(page).to_have_url(re.compile('/stars.html\\?'))
                assert source.split(':')[-1] in page.url
                proof['checks'].append(dict(scale=scale,name='new_catalogue_entry_retains_context_layer_panel_scale_error_retry_and_catalogue_return'))
                context.close();save()
            browser.close();browser=None
        call('/api/shutdown',{});code=process.wait(timeout=20);assert code==0;process=None;proof['server_exit']=code
        assert not proof['javascript_errors'],proof['javascript_errors']
        assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc();save()
    finally:
        if browser is not None:
            try:browser.close()
            except Exception as error:proof['cleanup_browser_note']=str(error)
        if process is not None and process.poll() is None:
            try:call('/api/shutdown',{});process.wait(timeout=15)
            except Exception:process.terminate();process.wait(timeout=10)
    save();print(json.dumps({k:proof.get(k) for k in ['accepted','completed','checks','javascript_errors','failure']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
