"""Only the new layer through native owner controls100/150%; CDP/native APIs read state."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import hashlib
import json
import re
import time
import traceback
import urllib.request

from websockets.sync.client import connect
from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.32.0'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
live=SourceFileLoader('gaia_layer_native_context',str(ROOT/'scripts/preserve-working-maps-session-v2.py')).load_module()


def get(path='/api/state'):
    return json.load(urllib.request.urlopen('http://127.0.0.1:4700'+path,timeout=20))


def scene():
    code='''local r={originals={}};
      for _,name in ipairs({"CatalogStars","MilkyWaySky","MilkyWayVolume"}) do
        r.originals[name]=openspace.propertyValue("Scene."..name..".Renderable.Enabled");
      end;
      r.exists=openspace.hasSceneGraphNode("CosmosGaiaDR3Fixed2016");
      if r.exists then
        r.count=openspace.propertyValue("Scene.CosmosGaiaDR3Fixed2016.Renderable.NumberOfDataPoints");
        r.visible=openspace.propertyValue("Scene.CosmosGaiaDR3Fixed2016.Renderable.Enabled");
      end;return r'''
    with connect('ws://127.0.0.1:4682',open_timeout=3,close_timeout=.2,ping_interval=None) as ws:
        ws.send(json.dumps(dict(type='apiHandshake',apiVersion=dict(major=1,minor=0,patch=0))))
        ws.send(json.dumps(dict(topic=1,type='luascript',payload={'script':code,'return':True})))
        end=time.monotonic()+15
        while time.monotonic()<end:
            response=json.loads(ws.recv(timeout=max(.1,end-time.monotonic())))
            if response.get('topic')==1:return response['payload']['1']
        raise TimeoutError('Native layer observation')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert re.fullmatch('[a-z0-9-]{1,20}',args.label)
    folder=ROOT/f'output/native-working-stars-layer-{args.label}';out=ROOT/f'evidence/native-working-stars-layer-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    session=json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
    entry_path=ROOT/'evidence/working-stars-layer-entry-20261128a.json';entry=json.loads(entry_path.read_text());assert entry['accepted'] and entry['session']==session
    saved_path=ROOT/'evidence/stars-layer-session-preservation-20261128a.json';saved=json.loads(saved_path.read_text());assert saved['accepted']
    assert Path(session['serverScript']).resolve()==PRODUCT/'app/server.py'
    manifest=json.loads((PRODUCT/'build-manifest.json').read_text())
    sources={(PRODUCT/n).relative_to(ROOT).as_posix():s for n,s in manifest['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),entry_path,saved_path,PRODUCT/'build-manifest.json',ROOT/'C2-04-ESTRELAS-CAMADA-CONTRATO-20261128.md',ROOT/'scripts/ordinary_option_input_v3.py',ROOT/'scripts/ordinary_native_input_v9.py',ROOT/'scripts/cef_page_v2.py']})
    protected={n:sha(ROOT/n) for n in ['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd','config/window.json','output/original-flow-hotfix-product0.31.1/gravity-sessions/latest.json','output/original-flow-hotfix-product0.31.1/navigation/favorites.json','output/original-flow-hotfix-product0.32.0/navigation/favorites.json']}
    proof=dict(accepted=False,completed=False,visual_accepted=False,checks=[],captures=[],actions=[],javascript_errors=[],session=session,source_sha256=sources,protected_sha256=protected,
        scope='New fixed-epoch Gaia layer only: original owner shortcut/data/catalogue entry, actual100000 native parser count, Windows mouse load/hide/show/missing-file/retry/restore/catalogue return100/150%. Native and CDP reads are observations. No point picking, identity-per-GPU-vertex, stellar travel, performance or milestone acceptance.')
    csv=PRODUCT/'data/stars-gaia-scene/stars.csv';held=csv.with_suffix('.held');window=None;scale=1
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        with Page() as page:
            page.on('pageerror',lambda error:proof['javascript_errors'].append(error))
            window=OptionInput(session['app'],page)
            def wait(expression):page.wait_for_function(expression,timeout=45000)
            def click(selector,expression=None):
                proof['step']=str(scale)+':'+selector;save();window.click(selector)
                if expression:wait(expression)
            def capture(name):
                path=folder/(str(scale).replace('.','-')+'-'+name+'.png');assert not path.exists();time.sleep(.25)
                row=window.capture(path);row['path']=path.relative_to(ROOT).as_posix();row['sha256']=sha(path);proof['captures'].append(row);save()
            def check(name,**values):proof['checks'].append(dict(scale=scale,name=name,**values));save()
            def layer(expected):
                end=time.monotonic()+45
                while True:
                    state=get('/api/star-layer/state')
                    if not state['busy']:
                        assert state['phase']==expected,state;return state
                    assert time.monotonic()<end;time.sleep(.08)
            def stable():
                assert live.material(get()['physics'])==phase
                now=live.context();before=proof['native_context_before']
                assert all(now[k]==before[k] for k in ['et','utc','paused','rate'])
                for k,v in before['navigation'].items():
                    assert all(abs(a-b)<=1e-12 for a,b in zip(v,now['navigation'][k],strict=True)) if k=='Up' else v==now['navigation'][k],k
            wait('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"')
            click('#experiment','!pending&&appState.mode==="experiment"')
            click('#load','!pending&&appState.physics?.paused')
            phase=live.material(get()['physics']);proof['physical_before']=phase
            assert phase['system_id']==saved['saved_phase_metadata']['system_id'] and phase['revision']==saved['saved_phase_metadata']['revision']
            click('#save','!pending')
            metadata=json.loads((PRODUCT/'gravity-sessions/latest.json').read_text());assert metadata['system_id']==phase['system_id'] and metadata['revision']==phase['revision']
            assert sha(PRODUCT/'gravity-sessions'/metadata['binary'])==metadata['sha256']
            click('#atlas','!pending&&appState.mode==="atlas"')
            if not get('/api/navigation/state')['paused']:
                click('#time-panel summary');click('#atlas-pause','!pending&&navigationState?.paused')
            proof['native_context_before']=live.context();proof['scene_before']=scene()
            assert not proof['scene_before']['exists'];assert layer('idle')['active'] is False
            for scale in [1,1.5]:
                window.select('#ui-scale',str(scale));stable()
                click('#open-content','location.pathname==="/content.html"')
                click('#star-catalog-link','location.pathname==="/stars.html"&&typeof available!=="undefined"&&available&&!busy')
                click('.star-row','!sourceBusy&&!document.getElementById("source-card").hidden')
                source=page.evaluate('selected');assert isinstance(source,str) and int(source.split(':')[-1])>2**53
                catalogue_context=page.evaluate('location.pathname+location.search')
                click('#show-gaia-layer','location.pathname==="/"&&document.getElementById("gaia-layer-panel").open&&appState&&!pending')
                assert page.evaluate('Number(getComputedStyle(document.body).zoom)')==scale
                assert layer('idle')['active'] is False and not scene()['exists'];stable()
                capture('entry-before-load');check('ordinary_data_catalogue_layer_entry_no_automatic_load',source_id=source)
                assert not held.exists();csv.rename(held)
                try:
                    click('#gaia-layer-load');state=layer('error')
                    wait('document.getElementById("gaia-layer-status").textContent.includes("Não foi possível carregar")')
                    assert not state['active'] and not state['recovery_required'] and scene()==proof['scene_before'];stable()
                    capture('missing-package-error');check('missing_positions_error_keeps_original_scene_and_offers_retry')
                finally:held.rename(csv)
                click('#gaia-layer-load');state=layer('ready')
                wait('document.getElementById("gaia-layer-status").textContent.includes("100.000")')
                native=scene();assert state['count']==native['count']==100000 and native['visible']
                assert native['originals']==dict(CatalogStars=False,MilkyWaySky=False,MilkyWayVolume=proof['scene_before']['originals']['MilkyWayVolume'])
                stable();capture('native-100000-visible');check('native_count_100000_after_ordinary_retry_and_previous_sky_hidden',native=native)
                click('#gaia-layer-visible');state=layer('ready');assert not state['visible'] and not scene()['visible'];stable()
                capture('native-gaia-hidden')
                click('#gaia-layer-visible');state=layer('ready');assert state['visible'] and scene()['visible'];stable()
                click('#gaia-layer-panel summary','!document.getElementById("gaia-layer-panel").open')
                assert get('/api/star-layer/state')['active']
                click('#gaia-layer-panel summary','document.getElementById("gaia-layer-panel").open')
                check('ordinary_visibility_and_panel_collapse_keep_layer_control_and_context')
                click('#gaia-layer-catalogue','location.pathname==="/stars.html"&&typeof available!=="undefined"&&available&&!busy&&!sourceBusy&&selected')
                assert page.evaluate('location.pathname+location.search')==catalogue_context
                assert page.evaluate('selected')==source and get('/api/star-layer/state')['active'];stable()
                click('#show-gaia-layer','location.pathname==="/"&&document.getElementById("gaia-layer-panel").open&&appState&&!pending')
                assert layer('ready')['count']==100000
                click('#gaia-layer-restore');assert layer('idle')['active'] is False
                assert scene()==proof['scene_before'] and not (PRODUCT/'star-layer-session.json').exists();stable()
                capture('sky-restored');check('catalogue_roundtrip_keeps_selected_ID_and_exit_restores_exact_sky')
                click('#gaia-layer-catalogue','location.pathname==="/stars.html"&&typeof available!=="undefined"&&available&&!busy&&!sourceBusy&&selected')
                click('#back-content','location.pathname==="/content.html"')
                click('header a.back','location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"')
                stable()
            window.select('#ui-scale','1');stable();capture('owner-atlas-returned')
            proof['physical_after']=live.material(get()['physics']);proof['native_context_after']=live.context();proof['scene_after']=scene()
            assert proof['physical_after']==phase and proof['scene_after']==proof['scene_before']
        assert not proof['javascript_errors'],proof['javascript_errors']
        assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        assert json.loads((ROOT/'output/session.json').read_text())==session
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if held.exists() and not csv.exists():held.rename(csv)
        if window is not None:proof['actions']=window.actions
    save();print(json.dumps({k:proof.get(k) for k in ['accepted','completed','step','checks','javascript_errors','failure']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
