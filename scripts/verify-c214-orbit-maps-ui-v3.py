"""Separate real HTTP/browser journeys; ordinary mouse/keyboard controls at100/150%."""
from pathlib import Path
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import traceback
import urllib.request
import zipfile
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/c214-orbit-maps-ui-staging-v4'
FOLDER=ROOT/'output/c214-orbit-maps-ui-20261126c'
OUT=ROOT/'evidence/c214-orbit-maps-ui-20261126c.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not FOLDER.exists() and not OUT.exists();FOLDER.mkdir()
    prepared=json.loads((STAGE/'preparation.json').read_text())
    assert all(sha(STAGE/n)==s for n,s in prepared['files_sha256'].items())
    sources={(STAGE/n).relative_to(ROOT).as_posix():s for n,s in prepared['files_sha256'].items()}
    for p in [Path(__file__),STAGE/'preparation.json',ROOT/'C2-14-MAPAS-UI-20261126.md']:sources[p.relative_to(ROOT).as_posix()]=sha(p)
    protected={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'output/session.json',ROOT/'config/local-working-product.json']}
    (FOLDER/'recipe-before-execution.json').write_text(json.dumps(dict(source_sha256=sources,protected_sha256=protected,
        scales=[1,1.5],cases=['discovery-clock-curvature-picking','radial-metric-grid-nodes','physical-difference-time',
        'rotate-zoom-restore','visibility-interventions','error-recovery','circular-constant-legend','save-export-return',
        'controlled-legacy-result-without-diagnostics'],native_acceptance=False),indent=2)+'\n',encoding='utf8')
    with zipfile.ZipFile(FOLDER/'executed-sources.zip','x',zipfile.ZIP_DEFLATED) as archive:
        for name in sources:archive.write(ROOT/name,name)
    proof=dict(accepted=False,completed=False,source_sha256=sources,protected_sha256=protected,
      checks=[],captures=[],javascript_errors=[],unexpected_requests=[],
      scope='Actual separate HTTP and headless browser at100/150%, custom visible option lists and ordinary clicks/typing. One explicitly controlled legacy-result fault. Not native original-launcher, performance or delivery acceptance.')
    server=None;browser=None
    sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close();base='http://127.0.0.1:'+str(port)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def call(path,value=None):
        req=urllib.request.Request(base+path,data=None if value is None else json.dumps(value).encode(),headers={'Content-Type':'application/json'})
        return json.load(opener.open(req,timeout=30))
    def persist():OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        env=os.environ.copy();env.update(COSMOS2_ROOT=str(ROOT),COSMOS2_STORAGE=str(FOLDER/'private-legacy-storage'))
        with (FOLDER/'server.log').open('xb') as stream:
            server=subprocess.Popen([sys.executable,'-u','-Xutf8',str(STAGE/'app/server.py'),'--port',str(port)],
                                    cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+45
        while True:
            assert server.poll() is None,'Isolated UI server exited'
            try:call('/api/timelike/state');break
            except OSError:assert time.monotonic()<deadline;time.sleep(.05)
        with sync_playwright() as p:
            executable=Path(p.chromium.executable_path)
            if not executable.is_file():executable=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
            assert executable.is_file()
            browser=p.chromium.launch(headless=True,executable_path=str(executable),args=['--disable-background-networking'])
            proof['browser_executable']=str(executable)
            for scale in [1,1.5]:
                context=browser.new_context(viewport=dict(width=1440,height=900),device_scale_factor=1)
                context.add_init_script("localStorage.setItem('cosmos2-ui-scale',"+json.dumps(str(scale))+")")
                def route(request_route):
                    if not request_route.request.url.startswith(base+'/'):
                        proof['unexpected_requests'].append(request_route.request.url);request_route.abort()
                    else:request_route.continue_()
                context.route('**/*',route)
                page=context.new_page();page.set_default_timeout(12000)
                page.on('pageerror',lambda error:proof['javascript_errors'].append(str(error)))
                def wait(expression):page.wait_for_function(expression,timeout=25000)
                def ready():wait('!pending&&response?.result.timelike&&!byId("force-status").classList.contains("error")')
                def click(selector):proof['step']=str(scale)+':'+selector;persist();page.locator(selector).click()
                def choose(selector,value):
                    proof['step']=str(scale)+':'+selector+'='+value;persist()
                    source=page.locator(selector)
                    source.locator('..').locator('.c2-choice-trigger').click()
                    page.locator('[role=option][aria-disabled="false"][data-choice-value='+json.dumps(value)+']').click()
                    assert source.input_value()==value
                def capture(name):
                    file=FOLDER/(str(scale).replace('.','-')+'-'+name+'.png');assert not file.exists()
                    page.screenshot(path=str(file));proof['captures'].append(dict(path=file.relative_to(ROOT).as_posix(),sha256=sha(file)))
                def check(name):proof['checks'].append(dict(name=name,scale=scale));persist()
                try:
                    page.goto(base+'/forces.html');wait('typeof response!=="undefined"&&response?.ok&&!pending')
                    click('[data-scenario="timelike-orbits"]');ready()
                    page.locator('#parameters [name=radial_cycles]').fill('1');click('#calculate');ready()
                    assert page.evaluate('Number(getComputedStyle(document.body).zoom)')==scale
                    choose('#timelike-view','maps')
                    assert page.locator('#orbit-map-panel').is_visible()
                    before=page.evaluate('response.physics_sha256')
                    assert 'ppm' in page.locator('#orbit-map-legend-title').text_content()
                    assert page.locator('#orbit-map-sampling-label').is_hidden()
                    assert page.locator('#science-view').bounding_box()['y'] < 900

                    assert page.evaluate('new Set(response.result.timelike.diagnostic_maps.static_probes.points.map(p=>p.clock_color01)).size')>1
                    page.locator('#orbit-map-index').fill('13');click('#orbit-map-measure')
                    assert 'Sonda estática 13' in page.locator('#orbit-map-reading').text_content()
                    reading_box=page.locator('#orbit-map-reading').bounding_box()
                    assert reading_box['y']>=0 and reading_box['y']+reading_box['height']<=901

                    capture('clock-scale-and-reading')
                    choose('#orbit-map-quantity','curvature')
                    assert 'log10' in page.locator('#orbit-map-legend-title').text_content()
                    page.locator('#science-view').scroll_into_view_if_needed()
                    hit=page.evaluate('(()=>{const p=projectedArrows.find(p=>p.orbitMap&&p.x>45&&p.y>45&&p.x<canvas.width-45&&p.y<canvas.height-45);return {x:p.x,y:p.y,w:canvas.width,h:canvas.height}})()')
                    box=page.locator('#science-view').bounding_box()
                    page.mouse.click(box['x']+hit['x']*box['width']/hit['w'],box['y']+hit['y']*box['height']/hit['h'])
                    assert 'Kretschmann' in page.locator('#orbit-map-reading').text_content()
                    capture('curvature-map-and-picking');check('discover-map-clock-curvature-and-point-picking')
                    choose('#orbit-map-quantity','radial')
                    assert page.locator('#orbit-map-sampling-label').is_visible()
                    assert page.locator('#orbit-map-sampling').input_value()=='internal'
                    assert 'nós internos' in page.locator('#orbit-map-count').text_content()
                    page.locator('#orbit-map-index').fill('2');click('#orbit-map-measure')
                    assert 'Nó interno original 2' in page.locator('#orbit-map-reading').text_content()
                    choose('#orbit-map-sampling','grid');choose('#orbit-map-quantity','metric')
                    page.locator('#orbit-map-index').fill('24');click('#orbit-map-measure')
                    assert 'reconstruída' in page.locator('#orbit-map-reading').text_content()
                    assert 'simétrica' in page.locator('#orbit-map-legend-note').text_content()
                    capture('signed-grid-residual');check('radial-metric-original-nodes-and-public-grid')
                    choose('#orbit-map-quantity','difference')
                    page.locator('#time-index').focus();page.locator('#time-index').press('Home');page.locator('#time-index').press('ArrowRight')
                    assert page.locator('#time-index').input_value()=='1'
                    page.locator('#orbit-map-index').fill('20');click('#orbit-map-measure')
                    assert 'Vetor GR − Newton' in page.locator('#orbit-map-reading').text_content()
                    assert page.locator('#time-index').input_value()=='1'
                    assert page.evaluate('response.physics_sha256')==before
                    check('physical-difference-common-time-and-independent-point-selection')
                    page.locator('#science-view').scroll_into_view_if_needed();box=page.locator('#science-view').bounding_box()
                    page.mouse.move(box['x']+box['width']*.5,box['y']+box['height']*.5);page.mouse.down()
                    page.mouse.move(box['x']+box['width']*.5+55,box['y']+box['height']*.5+22,steps=8);page.mouse.up()
                    assert page.evaluate('azimuth')!=.5
                    page.locator('#science-view').hover();page.mouse.wheel(0,-350);wait('zoom!==1')
                    click('#orbit-map-restore-view')
                    assert page.evaluate('azimuth===.5&&elevation===.35&&zoom===1')
                    assert 'Selecione um ponto' in page.locator('#orbit-map-reading').text_content()
                    assert page.locator('#time-index').input_value()=='1' and page.evaluate('response.physics_sha256')==before
                    check('ordinary-drag-wheel-and-restore-keep-time-and-physics')
                    page.locator('[data-force=gravity][data-control=visible]').uncheck();ready()
                    assert page.locator('#orbit-map-measure').is_disabled() and page.locator('#orbit-map-legend').is_hidden()
                    assert 'Referência oculta' in page.locator('#orbit-map-context').text_content()
                    assert page.evaluate('response.physics_sha256')==before
                    page.locator('[data-force=gravity][data-control=visible]').check();ready()
                    page.locator('[data-force=gravity][data-control=acting]').uncheck();ready()
                    assert page.evaluate('response.result.timelike.diagnostic_maps.context.reference_only')
                    assert 'não avaliam a reta' in page.locator('#orbit-map-context').text_content()
                    page.locator('[data-force=gravity][data-control=acting]').check();ready()
                    check('visibility-recovers-and-interventions-identify-reference-diagnostics')
                    confirmed=page.evaluate('JSON.stringify(response)')
                    page.locator('#parameters [name=radial_cycles]').fill('1.5');click('#calculate')
                    wait('!pending&&byId("force-status").classList.contains("error")')
                    assert page.evaluate('JSON.stringify(response)')==confirmed
                    click('#restore-result-conditions');assert page.locator('#parameters [name=radial_cycles]').input_value()=='1'
                    check('real-domain-error-preserves-map-and-restores-confirmed-conditions')
                    choose('#parameters [name=orbit_kind]','circular');click('#calculate');ready()
                    choose('#orbit-map-quantity','clock')
                    assert 'Valor constante' in page.locator('#orbit-map-legend-note').text_content()
                    assert page.evaluate('response.result.timelike.diagnostic_maps.static_probes.points.every(p=>p.clock_color01===.5)')
                    capture('circular-constant-legend');check('circular-constant-value-and-uniform-color-explicit')
                    click('#save-forces');wait('!pending')
                    click('#export-forces');wait('!pending&&lastForcesExport?.result.timelike.diagnostic_maps')
                    assert page.evaluate('JSON.stringify(lastForcesExport.result.timelike.diagnostic_maps)===JSON.stringify(response.result.timelike.diagnostic_maps)')
                    choose('#timelike-view','clocks');assert page.locator('#orbit-map-panel').is_hidden()
                    assert 'Atraso aplicado' in page.locator('#timelike-readings').text_content()
                    choose('#timelike-view','orbits')
                    click('[data-scenario="gravity"]');wait('!pending&&config.scenario==="gravity"')
                    assert page.locator('#orbit-map-panel').is_hidden()
                    assert page.evaluate('document.documentElement.scrollWidth<=document.documentElement.clientWidth+1')
                    check('confirmed-save-export-and-return-to-existing-views')
                    def legacy_state(route):
                        actual=route.fetch();value=actual.json()
                        if value.get('result',{}).get('result',{}).get('timelike'):
                            value['result']['result']['timelike'].pop('diagnostic_maps',None)
                        route.fulfill(response=actual,json=value)
                    page.route('**/api/timelike/state',legacy_state)
                    click('[data-scenario="timelike-orbits"]');ready();choose('#timelike-view','maps')
                    assert page.locator('#orbit-map-empty').is_visible() and page.locator('#orbit-map-measure').is_disabled()
                    assert 'calcule novamente' in page.locator('#orbit-map-context').text_content()
                    page.unroute('**/api/timelike/state',legacy_state)
                    click('#calculate');ready()
                    assert page.locator('#orbit-map-empty').is_hidden() and page.locator('#orbit-map-measure').is_enabled()
                    check('controlled-legacy-result-explains-empty-map-and-recovery')
                except Exception:
                    proof['failure']=traceback.format_exc()
                    try:capture('failure')
                    except Exception:pass
                    raise
                finally:context.close()
            browser.close();browser=None
        assert not proof['javascript_errors'] and not proof['unexpected_requests']
        assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        call('/api/shutdown',{});proof['server_exit']=server.wait(timeout=25);assert proof['server_exit']==0;server=None
        proof.update(accepted=True,completed=True)
    except Exception:
        if 'failure' not in proof:proof['failure']=traceback.format_exc()
    finally:
        if browser:browser.close()
        if server and server.poll() is None:
            try:call('/api/shutdown',{});proof['cleanup_exit']=server.wait(timeout=25)
            except Exception:proof['cleanup_failure']=traceback.format_exc()
        persist()
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','checks','step','javascript_errors','failure']},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
