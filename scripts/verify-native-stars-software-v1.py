"""Review only0323 CSS via original controls, paired native/CEF pixels and context guards."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import base64
import hashlib
import json
import time
import traceback

from cef_page_v2 import Page
from ordinary_option_input_v4 import OptionInput

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.32.5'
prior=SourceFileLoader('local_scale_observations',str(ROOT/'scripts/verify-native-working-stars-layer-v1.py')).load_module()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    folder=ROOT/'output/native-stars-software-20261203a'
    out=ROOT/'evidence/native-stars-software-20261203a.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    proof=dict(accepted=False,completed=False,visual_accepted=False,captures=[],actions=[],checks=[],javascript_errors=[],
        scope='Browser software compositor and raster trial0325 confirmed through Chromium SystemInfo. Byte-identical app/data0322, unchanged scientific3D. Owner-path100/150%  load/hide/show/restore and paired Windows-before/CEF/Windows-after. Functional success requires separate pixel review. Exact phase/sky/context guards; no data/science re-audit, selection or performance claim.')
    window=None
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        entry_path=ROOT/'evidence/working-stars-layer-entry-20261203d.json'
        entry=json.loads(entry_path.read_text());assert entry['accepted'] and entry['completed']
        saved_path=ROOT/'evidence/stars-layer-session-preservation-20261203d.json'
        saved=json.loads(saved_path.read_text());assert saved['accepted']
        session=json.loads((ROOT/'output/session.json').read_text());assert session==entry['session']
        assert session['localProductVersion']=='0.32.5' and session['browserGraphics']=='software'
        observation_path=ROOT/'evidence/cef-renderer-observation-20261203c.json'
        observation=json.loads(observation_path.read_text());assert observation['accepted'] and observation['session']==session
        assert observation['features']['rasterization']=='disabled_software' and observation['features']['gpu_compositing']=='disabled_software'
        proof['browser_features']=observation['features']
        manifest=json.loads((PRODUCT/'build-manifest.json').read_text())
        sources={(PRODUCT/n).relative_to(ROOT).as_posix():s for n,s in manifest['files_sha256'].items()}
        sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),entry_path,saved_path,observation_path,ROOT/'scripts/open-working-cosmos2-v16.py',ROOT/'scripts/launch-working-cosmos2-v16.py',PRODUCT/'build-manifest.json',ROOT/'scripts/ordinary_native_input_v10.py',ROOT/'scripts/ordinary_option_input_v4.py']})
        protected={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'config/local-working-product.json',ROOT/'config/window.json',
            ROOT/'output/original-flow-hotfix-product0.31.1/gravity-sessions/latest.json',PRODUCT/'navigation/favorites.json']}
        proof.update(session=session,source_sha256=sources,protected_sha256=protected)
        assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        assert 'DisableAcceleratedRendering = true' not in (ROOT/'.runtime-is4-stream/cosmos2.cfg').read_text()
        with Page() as page:
            page.on('pageerror',lambda e:proof['javascript_errors'].append(e))
            window=OptionInput(session['app'],page)
            def wait(expr):page.wait_for_function(expr,timeout=45000)
            def click(selector,expr=None):
                proof['step']=selector;save();window.click(selector)
                if expr:wait(expr)
            def settled(expected,visible=None):
                end=time.monotonic()+45
                while True:
                    state=prior.get('/api/star-layer/state')
                    if not state['busy']:
                        assert state['phase']==expected,state
                        if visible is not None:assert state['visible'] is visible,state
                        return state
                    assert time.monotonic()<end;time.sleep(.1)
            def stable():
                assert prior.live.material(prior.get()['physics'])==phase
                now=prior.live.context()
                assert all(now[k]==before[k] for k in ['et','utc','paused','rate'])
                for key,value in before['navigation'].items():
                    assert all(abs(a-b)<=1e-12 for a,b in zip(value,now['navigation'][key],strict=True)) if key=='Up' else value==now['navigation'][key],key
            def pair(name):
                time.sleep(2)
                target=folder/(name+'-native-before.png');row=window.capture(target)
                row.update(path=target.relative_to(ROOT).as_posix(),sha256=sha(target));proof['captures'].append(row)
                result=page.call('Page.captureScreenshot',dict(format='png',fromSurface=True,captureBeyondViewport=False))
                target=folder/(name+'-cef.png');target.write_bytes(base64.b64decode(result['data'],validate=True))
                proof['captures'].append(dict(path=target.relative_to(ROOT).as_posix(),sha256=sha(target),method='Unedited CEF CDP bitmap'))
                target=folder/(name+'-native-after.png');row=window.capture(target)
                row.update(path=target.relative_to(ROOT).as_posix(),sha256=sha(target));proof['captures'].append(row)
                proof.setdefault('DOM_readings',{})[name]=page.evaluate('({summary:document.querySelector("#gaia-layer-panel summary").textContent,status:document.getElementById("gaia-layer-status").textContent,checkbox:document.getElementById("gaia-layer-visible").parentElement.textContent,bodyZoom:getComputedStyle(document.body).zoom,panelZoom:getComputedStyle(document.getElementById("gaia-layer-panel")).zoom,font:getComputedStyle(document.getElementById("gaia-layer-status")).fontSize})')
                stable();save()
            wait('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"')
            click('#experiment','!pending&&appState.mode==="experiment"')
            click('#load','!pending&&appState.physics?.paused')
            phase=prior.live.material(prior.get()['physics']);proof['physical_before']=phase
            assert phase['system_id']==saved['saved_phase_metadata']['system_id'] and phase['revision']==saved['saved_phase_metadata']['revision']
            click('#atlas','!pending&&appState.mode==="atlas"')
            if not prior.get('/api/navigation/state')['paused']:
                click('#time-panel summary');click('#atlas-pause','!pending&&navigationState?.paused')
            before=prior.live.context();original=prior.scene()
            proof.update(native_context_before=before,scene_before=original)
            assert not original['exists'] and before['paused']
            for scale in [1,1.5]:
                prefix=str(scale).replace('.','-');window.select('#ui-scale',str(scale));stable()
                click('#open-content','location.pathname==="/content.html"')
                click('#star-catalog-link','location.pathname==="/stars.html"')
                click('#show-gaia-layer','location.pathname==="/"&&document.getElementById("gaia-layer-panel").open&&appState&&!pending')
                click('#gaia-layer-load');state=settled('ready',True);assert state['count']==100000
                wait('document.getElementById("gaia-layer-status").textContent.includes("100.000")')
                native=prior.scene();assert native['visible'] and native['count']==100000
                pair(prefix+'-visible')
                click('#gaia-layer-visible');settled('ready',False);wait('!document.getElementById("gaia-layer-visible").checked');pair(prefix+'-hidden')
                click('#gaia-layer-visible');settled('ready',True);wait('document.getElementById("gaia-layer-visible").checked');pair(prefix+'-visible-again')
                click('#gaia-layer-restore');settled('idle',False);assert prior.scene()==original
                wait('document.getElementById("gaia-layer-status").textContent.includes("removida")');pair(prefix+'-restored')
                proof['checks'].append(dict(scale=scale,native_count=native['count'],sky_restored=True,context_and_phase_preserved=True));save()
                click('#gaia-layer-catalogue','location.pathname==="/stars.html"')
                click('#back-content','location.pathname==="/content.html"')
                click('header a.back','location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"')
            window.select('#ui-scale','1');stable()
            proof.update(physical_after=prior.live.material(prior.get()['physics']),native_context_after=prior.live.context(),scene_after=prior.scene())
        assert not proof['javascript_errors'] and all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if window is not None:proof['actions']=window.actions
    save();print(json.dumps({k:proof.get(k) for k in ['accepted','completed','visual_accepted','checks','step','failure']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
