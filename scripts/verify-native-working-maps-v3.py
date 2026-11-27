"""Curate map delivery through original header and genuine Windows mouse/keyboard."""
from pathlib import Path
import hashlib
import json
import time
import traceback
import urllib.request
import zipfile
from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput
from ordinary_native_input_v9 import user

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.30.1'
FOLDER=ROOT/'output/native-working-maps-20261126c'
OUT=ROOT/'evidence/native-working-maps-20261126c.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def get():return json.load(urllib.request.urlopen('http://127.0.0.1:4700/api/state',timeout=30))
def material(p):return {k:p.get(k) for k in ['system_id','revision','time','paused','bodies','atlas_initial','interventions']}


def main():
    assert not FOLDER.exists() and not OUT.exists();FOLDER.mkdir()
    session=json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
    entry=json.loads((ROOT/'evidence/working-maps-entry-20261126b.json').read_text());assert entry['accepted'] and entry['session']==session
    saved=json.loads((ROOT/'evidence/maps-session-preservation-20261126b.json').read_text());assert saved['accepted']
    manifest=json.loads((PRODUCT/'build-manifest.json').read_text());assert all(sha(PRODUCT/n)==s for n,s in manifest['files_sha256'].items())
    sources={(PRODUCT/n).relative_to(ROOT).as_posix():s for n,s in manifest['files_sha256'].items()}
    for n in ['scripts/verify-native-working-maps-v3.py','scripts/ordinary_option_input_v3.py','scripts/ordinary_native_input_v9.py',
        'scripts/cef_page_v2.py','C2-14-MAPAS-NATIVO-CONTRATO-20261126.md','C2-14-MAPAS-ERRO-VISIVEL-20261126.md']:
        sources[n]=sha(ROOT/n)
    protected={r['source']:r['sha256'] for r in saved['files'] if r['source'].startswith('output/original-flow-hotfix-product0.30.0/') or r['source'].startswith('user/')}
    proof=dict(accepted=False,completed=False,visual_accepted=False,checks=[],captures=[],actions=[],javascript_errors=[],session=session,
        source_sha256=sources,protected_sha256=protected,scope='Original cmd delivery and original Forças fundamentais header; Windows option-list clicks, typing, picking, dragging and wheel at100/150%. DOM/HTTP observe only. No performance, integrated-panel or complete C2-14 acceptance.')
    def persist():OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (FOLDER/'recipe-before-execution.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    with zipfile.ZipFile(FOLDER/'executed-sources.zip','x',zipfile.ZIP_DEFLATED) as archive:
        for n in sources:archive.write(ROOT/n,n)
    proof['source_archive_sha256']=sha(FOLDER/'executed-sources.zip')
    with Page() as page:
        page.on('pageerror',lambda error:proof['javascript_errors'].append(error))
        window=OptionInput(session['app'],page)
        def wait(expr):page.wait_for_function(expr,timeout=60000)
        def click(selector,ready=None):
            proof['step']=str(scale)+':'+selector;persist();window.click(selector)
            if ready:wait(ready)
        def choose(selector,value):
            proof['step']=str(scale)+':'+selector+'='+value;persist();window.select(selector,value)
        def fill(selector,value):
            proof['step']=str(scale)+':'+selector+'='+str(value);persist();window.fill(selector,value)
        def complete():wait('!pending&&response?.result.timelike&&!byId("force-status").classList.contains("error")')
        def capture(name):
            path=FOLDER/(str(scale).replace('.','-')+'-'+name+'.png');assert not path.exists();time.sleep(.25)
            row=window.capture(path);row['sha256']=sha(path);proof['captures'].append(row);persist()
        def check(name,**values):proof['checks'].append(dict(name=name,scale=scale,**values));persist()
        def stable():assert material(get()['physics'])==phase
        def rect(selector):
            return page.evaluate('''(()=>{const r=document.querySelector(SELECTOR).getBoundingClientRect(),b=document.body.getBoundingClientRect(),z=Number(getComputedStyle(document.body).zoom)||1;
              const factor=Math.abs(b.width/parseFloat(getComputedStyle(document.body).width)-1)<.02?z:1;
              return {x:r.x*factor,y:r.y*factor,w:r.width*factor,h:r.height*factor,vw:innerWidth,vh:innerHeight};})()'''.replace('SELECTOR',json.dumps(selector)))
        def visible_reading():
            box=rect('#orbit-map-reading');assert box['y']>=-1 and box['y']+box['h']<=box['vh']+2,box
        def at(selector,fx,fy,label):
            box=rect(selector);_,_,width,height=window.bounds()
            window.click_at((box['x']+box['w']*fx)*width/box['vw'],(box['y']+box['h']*fy)*height/box['vh'],label)
        def drag_and_zoom():
            click('#science-view');box=rect('#science-view');left,top,width,height=window.bounds()
            x=left+(box['x']+box['w']*.5)*width/box['vw'];y=top+(box['y']+box['h']*.45)*height/box['vh']
            assert 0<=x-left<width and 0<=y-top<height
            window.assert_foreground();user.SetCursorPos(round(x),round(y));time.sleep(.2);user.mouse_event(2,0,0,0,0)
            for i in range(1,9):user.SetCursorPos(round(x+55*i/8),round(y+22*i/8));time.sleep(.03)
            user.mouse_event(4,0,0,0,0);time.sleep(.15)
            window.actions.append(dict(input='Windows mouse',action='drag',target='#science-view',dx=55,dy=22))
            assert page.evaluate('azimuth')!=.5
            user.mouse_event(0x0800,0,0,360,0);time.sleep(.2)
            window.actions.append(dict(input='Windows mouse',action='wheel',target='#science-view',delta=360))
            wait('zoom!==1')
        scale=1
        try:
            if page.evaluate('location.pathname==="/forces.html"'):
                click('a.back','location.pathname==="/"&&typeof appState!=="undefined"&&appState&&!pending')
            wait('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"')
            proof['initial_root_state']={k:get().get(k) for k in ['mode','native_time']}
            click('#experiment','!pending&&appState.mode==="experiment"')
            click('#load','!pending&&appState.physics?.paused')
            phase=material(get()['physics'])
            assert phase['system_id']==saved['saved_phase_metadata']['system_id'] and phase['revision']==3
            assert phase['paused'] and len(phase['bodies'])==4 and phase['time']==16.333333333333332
            proof['owner_phase_before']=phase
            click('#atlas','!pending&&appState.mode==="atlas"')
            for scale in [1,1.5]:
                choose('#ui-scale',str(scale))
                click('#forces','location.pathname==="/forces.html"&&typeof response!=="undefined"&&response&&!pending')
                assert page.evaluate('Number(getComputedStyle(document.body).zoom)')==scale
                click('[data-scenario="timelike-orbits"]');complete()
                fill('#parameters [name=radial_cycles]','1');click('#calculate');complete()
                choose('#timelike-view','maps')
                assert page.evaluate('!byId("orbit-map-panel").hidden&&byId("orbit-map-sampling-label").hidden')
                fingerprint=page.evaluate('response.physics_sha256')
                assert 'ppm' in page.evaluate('byId("orbit-map-legend-title").textContent')
                fill('#orbit-map-index','13');click('#orbit-map-measure')
                assert 'Sonda estática 13' in page.evaluate('byId("orbit-map-reading").textContent')
                visible_reading();capture('clock-map-measurement')
                check('discover-clock-map-and-measurement-brought-fully-into-view')
                choose('#orbit-map-quantity','curvature')
                assert 'log10' in page.evaluate('byId("orbit-map-legend-title").textContent')
                click('#science-view')
                hit=page.evaluate('''(()=>{const r=canvas.getBoundingClientRect(),b=document.body.getBoundingClientRect(),z=Number(getComputedStyle(document.body).zoom)||1;
                  const f=Math.abs(b.width/parseFloat(getComputedStyle(document.body).width)-1)<.02?z:1;
                  const p=projectedArrows.find(p=>p.orbitMap&&p.x>45&&p.y>45&&p.x<canvas.width-45&&p.y<canvas.height-45&&
                    (r.y+p.y*r.height/canvas.height)*f>30&&(r.y+p.y*r.height/canvas.height)*f<innerHeight-30);
                  return p?{x:p.x/canvas.width,y:p.y/canvas.height,index:p.orbitMap.index}:null;})()''')
                assert hit,'No visible map probe for genuine mouse picking'
                at('#science-view',hit['x'],hit['y'],'visible curvature probe');visible_reading()
                assert 'Kretschmann' in page.evaluate('byId("orbit-map-reading").textContent')
                capture('curvature-picking');check('visible-curvature-option-and-native-scene-picking')
                choose('#orbit-map-quantity','radial')
                assert page.evaluate('!byId("orbit-map-sampling-label").hidden&&byId("orbit-map-sampling").value==="internal"')
                fill('#orbit-map-index','2');click('#orbit-map-measure')
                assert 'Nó interno original 2' in page.evaluate('byId("orbit-map-reading").textContent')
                choose('#orbit-map-sampling','grid');choose('#orbit-map-quantity','metric')
                fill('#orbit-map-index','24');click('#orbit-map-measure');visible_reading()
                assert 'reconstruída' in page.evaluate('byId("orbit-map-reading").textContent')
                assert 'simétrica' in page.evaluate('byId("orbit-map-legend-note").textContent')
                capture('signed-residual-grid');check('radial-and-metric-options-original-nodes-public-grid-and-signed-legend')
                choose('#orbit-map-quantity','difference')
                click('#time-index');window.key(37)
                time_index=page.evaluate('byId("time-index").value')
                fill('#orbit-map-index','20');click('#orbit-map-measure');visible_reading()
                assert 'Vetor GR − Newton' in page.evaluate('byId("orbit-map-reading").textContent')
                assert page.evaluate('byId("time-index").value')==time_index and page.evaluate('response.physics_sha256')==fingerprint
                check('physical-model-difference-time-control-and-independent-measurement',time_index=time_index)
                drag_and_zoom();click('#orbit-map-restore-view')
                assert page.evaluate('azimuth===.5&&elevation===.35&&zoom===1')
                assert 'Selecione um ponto' in page.evaluate('byId("orbit-map-reading").textContent')
                assert page.evaluate('byId("time-index").value')==time_index
                check('native-drag-wheel-and-restore-keep-time-and-confirmed-physics')
                click('[data-force=gravity][data-control=visible]');complete()
                assert page.evaluate('byId("orbit-map-measure").disabled&&byId("orbit-map-legend").hidden')
                assert 'Referência oculta' in page.evaluate('byId("orbit-map-context").textContent')
                assert page.evaluate('response.physics_sha256')==fingerprint
                click('[data-force=gravity][data-control=visible]');complete()
                click('[data-force=gravity][data-control=acting]');complete()
                assert page.evaluate('response.result.timelike.diagnostic_maps.context.reference_only')
                assert 'não avaliam a reta' in page.evaluate('byId("orbit-map-context").textContent')
                click('[data-force=gravity][data-control=acting]');complete()
                check('visibility-and-reference-intervention-explain-state-and-recover')
                confirmed=page.evaluate('JSON.stringify(response)')
                fill('#parameters [name=radial_cycles]','1.5');click('#calculate','!pending&&byId("force-status").classList.contains("error")')
                assert page.evaluate('JSON.stringify(response)')==confirmed
                error_box=rect('#result-draft-note');recovery_box=rect('#restore-result-conditions')
                for box in [error_box,recovery_box]:assert box['y']>=-1 and box['y']+box['h']<=box['vh']+2,box
                assert 'inteiro' in page.evaluate('byId("result-draft-message").textContent')
                capture('real-error-preserves-result')
                click('#restore-result-conditions')
                assert page.evaluate('byId("parameters").elements.radial_cycles.value')=='1'
                assert page.evaluate('JSON.stringify(response)')==confirmed
                check('fractional-cycle-error-preserves-confirmed-map-and-restores-conditions')
                choose('#parameters [name=orbit_kind]','circular');click('#calculate');complete()
                choose('#orbit-map-quantity','clock')
                assert 'Valor constante' in page.evaluate('byId("orbit-map-legend-note").textContent')
                assert page.evaluate('response.result.timelike.diagnostic_maps.static_probes.points.every(p=>p.clock_color01===.5)')
                fill('#orbit-map-index','1');click('#orbit-map-measure');visible_reading();capture('constant-legend-and-reading')
                check('constant-circular-map-has-explicit-legend-and-uniform-color')
                click('#save-forces','!pending&&byId("force-status").textContent.startsWith("Condições do resultado exibido salvas.")')
                click('#export-forces','!pending&&lastForcesExport?.result.timelike.diagnostic_maps')
                assert page.evaluate('JSON.stringify(lastForcesExport.result.timelike.diagnostic_maps)===JSON.stringify(response.result.timelike.diagnostic_maps)')
                choose('#timelike-view','clocks')
                assert page.evaluate('byId("orbit-map-panel").hidden&&byId("timelike-readings").textContent.includes("Atraso aplicado")')
                choose('#timelike-view','orbits')
                click('a.back','location.pathname==="/"&&typeof appState!=="undefined"&&appState&&!pending');stable()
                assert page.evaluate('appState.mode==="atlas"')
                check('save-export-existing-orbit-clock-views-and-original-return-to-atlas')
            scale=1;choose('#ui-scale','1');stable()
            proof['owner_phase_after']=material(get()['physics'])
            capture('owner-atlas-return')
            assert not proof['javascript_errors'],proof['javascript_errors']
            assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
            proof.update(accepted=True,completed=True,owner_phase_preserved=True)
        except Exception:
            proof['failure']=traceback.format_exc()
            try:capture('failure')
            except Exception:proof['failure_capture_error']=traceback.format_exc()
        finally:proof['actions']=list(window.actions);persist()
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','step','checks','failure']},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
