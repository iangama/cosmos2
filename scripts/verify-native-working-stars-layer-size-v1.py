"""Native review of changed Gaia point sizing only; prior functional groups are retained."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import hashlib
import json
import re
import time
import traceback

from websockets.sync.client import connect
from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.32.1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prior=SourceFileLoader('gaia_layer_native_readers',str(ROOT/'scripts/verify-native-working-stars-layer-v1.py')).load_module()


def sizing():
    code='''return {maximum=openspace.propertyValue("Scene.CosmosGaiaDR3Fixed2016.Renderable.Sizing.MaxSize"),
      enabled=openspace.propertyValue("Scene.CosmosGaiaDR3Fixed2016.Renderable.Sizing.EnableMaxSizeControl"),
      exponent=openspace.propertyValue("Scene.CosmosGaiaDR3Fixed2016.Renderable.Sizing.ScaleExponent")}'''
    with connect('ws://127.0.0.1:4682',open_timeout=3,close_timeout=.2,ping_interval=None) as ws:
        ws.send(json.dumps(dict(type='apiHandshake',apiVersion=dict(major=1,minor=0,patch=0))))
        ws.send(json.dumps(dict(topic=1,type='luascript',payload={'script':code,'return':True})))
        end=time.monotonic()+15
        while time.monotonic()<end:
            value=json.loads(ws.recv(timeout=max(.1,end-time.monotonic())))
            if value.get('topic')==1:return value['payload']['1']
        raise TimeoutError('Native point sizing read')


def main():
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);args=p.parse_args();assert re.fullmatch('[a-z0-9-]{1,20}',args.label)
    folder=ROOT/f'output/native-working-stars-layer-size-{args.label}';out=ROOT/f'evidence/native-working-stars-layer-size-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    entry_path=ROOT/'evidence/working-stars-layer-entry-20261128b.json';entry=json.loads(entry_path.read_text());assert entry['accepted']
    saved_path=ROOT/'evidence/stars-layer-session-preservation-20261128b.json';saved=json.loads(saved_path.read_text());assert saved['accepted']
    session=json.loads((ROOT/'output/session.json').read_text());assert session==entry['session'] and Path(session['serverScript']).resolve()==PRODUCT/'app/server.py'
    manifest=json.loads((PRODUCT/'build-manifest.json').read_text())
    sources={(PRODUCT/n).relative_to(ROOT).as_posix():s for n,s in manifest['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),entry_path,saved_path,PRODUCT/'build-manifest.json',ROOT/'scripts/verify-native-working-stars-layer-v1.py']})
    protected={n:sha(ROOT/n) for n in ['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd','config/window.json','output/original-flow-hotfix-product0.31.1/gravity-sessions/latest.json','output/original-flow-hotfix-product0.32.0/gravity-sessions/latest.json','output/original-flow-hotfix-product0.32.1/navigation/favorites.json']}
    proof=dict(accepted=False,completed=False,visual_accepted=False,checks=[],captures=[],actions=[],javascript_errors=[],source_sha256=sources,protected_sha256=protected,session=session,
        scope='Only corrected native point representation100/150% from original data/catalogue entry, native angular sizing/count confirmation, mouse hide/show/restore and exact camera/epoch/phase guards. Prior complete functional journey retained separately; no performance, stellar selection or milestone acceptance.')
    scale=1;window=None
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        with Page() as page:
            page.on('pageerror',lambda error:proof['javascript_errors'].append(error));window=OptionInput(session['app'],page)
            def wait(expr):page.wait_for_function(expr,timeout=45000)
            def click(selector,expr=None):
                proof['step']=str(scale)+':'+selector;save();window.click(selector)
                if expr:wait(expr)
            def capture(name):
                path=folder/(str(scale).replace('.','-')+'-'+name+'.png');time.sleep(.25);row=window.capture(path);row['path']=path.relative_to(ROOT).as_posix();row['sha256']=sha(path);proof['captures'].append(row);save()
            def layer():
                end=time.monotonic()+45
                while True:
                    state=prior.get('/api/star-layer/state')
                    if not state['busy']:return state
                    assert time.monotonic()<end;time.sleep(.07)
            def stable():
                assert prior.live.material(prior.get()['physics'])==phase
                now=prior.live.context();before=proof['native_context_before']
                assert all(now[k]==before[k] for k in ['et','utc','paused','rate'])
                for k,v in before['navigation'].items():
                    assert all(abs(a-b)<=1e-12 for a,b in zip(v,now['navigation'][k],strict=True)) if k=='Up' else v==now['navigation'][k],k
            wait('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"')
            click('#experiment','!pending&&appState.mode==="experiment"');click('#load','!pending&&appState.physics?.paused')
            phase=prior.live.material(prior.get()['physics']);proof['physical_before']=phase
            assert phase==saved['physical_after']
            click('#atlas','!pending&&appState.mode==="atlas"')
            proof['native_context_before']=prior.live.context();assert proof['native_context_before']['paused']
            proof['scene_before']=prior.scene();assert not proof['scene_before']['exists']
            for scale in [1,1.5]:
                window.select('#ui-scale',str(scale));stable()
                click('#open-content','location.pathname==="/content.html"');click('#star-catalog-link','location.pathname==="/stars.html"')
                click('#show-gaia-layer','location.pathname==="/"&&document.getElementById("gaia-layer-panel").open&&appState&&!pending')
                click('#gaia-layer-load');state=layer();assert state['phase']=='ready' and state['count']==100000,state
                wait('document.getElementById("gaia-layer-status").textContent.includes("100.000")')
                measured=sizing();assert measured['enabled'] is True and abs(measured['maximum']-.06)<1e-8 and measured['exponent']==18,measured
                native=prior.scene();assert native['visible'] and native['count']==100000
                stable();capture('corrected-visible')
                proof['checks'].append(dict(scale=scale,name='native_count_and_point_display_cap_confirmed_before_visual_review',native_sizing=measured,native_scene=native));save()
                click('#gaia-layer-visible');assert layer()['visible'] is False;stable();capture('corrected-hidden')
                click('#gaia-layer-visible');assert layer()['visible'] is True
                click('#gaia-layer-restore');assert layer()['phase']=='idle' and prior.scene()==proof['scene_before'];stable()
                capture('sky-restored')
                proof['checks'].append(dict(scale=scale,name='new_display_hide_show_exit_restores_exact_sky_without_context_change'));save()
                click('#gaia-layer-catalogue','location.pathname==="/stars.html"');click('#back-content','location.pathname==="/content.html"')
                click('header a.back','location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"');stable()
            window.select('#ui-scale','1');stable();capture('owner-atlas-returned')
            proof['physical_after']=prior.live.material(prior.get()['physics']);proof['native_context_after']=prior.live.context();proof['scene_after']=prior.scene()
        assert not proof['javascript_errors'] and all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if window is not None:proof['actions']=window.actions
    save();print(json.dumps({k:proof.get(k) for k in ['accepted','completed','step','checks','javascript_errors','failure']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
