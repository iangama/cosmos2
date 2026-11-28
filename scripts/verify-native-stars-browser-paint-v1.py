"""Investigate incomplete text in150% screenshots, using delayed ordinary control captures."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import time
import traceback

from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput

ROOT=Path(__file__).resolve().parents[1]
prior=SourceFileLoader('gaia_paint_readers',str(ROOT/'scripts/verify-native-working-stars-layer-size-v1.py')).load_module()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    folder=ROOT/'output/native-stars-browser-paint-20261128a';out=ROOT/'evidence/native-stars-browser-paint-20261128a.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    proof=dict(accepted=False,completed=False,visual_accepted=False,captures=[],actions=[],scope='Only investigation of150% native repaint settling after existing layer toggles. Ordinary input, read-only state; delayed captures require visual review.')
    session=json.loads((ROOT/'output/session.json').read_text());window=None
    assert session['localProductVersion']=='0.32.2' and session['browserRendering']=='software'
    cfg=ROOT/'.runtime-is4-stream/cosmos2.cfg';assert 'ModuleConfigurations.WebBrowser.DisableAcceleratedRendering = true' in cfg.read_text()
    product=ROOT/'output/original-flow-hotfix-product0.32.2';manifest=json.loads((product/'build-manifest.json').read_text())
    proof['source_sha256']={(product/n).relative_to(ROOT).as_posix():s for n,s in manifest['files_sha256'].items()}
    proof['source_sha256'][Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__))
    proof['source_sha256'][cfg.relative_to(ROOT).as_posix()]=sha(cfg)
    proof['browser_rendering']='software';proof['scope']='Native owner-path100/150% Gaia display/control paint under explicit software CEF texture configuration. Product/scientific code unchanged; no prior-browser performance-profile inheritance. Visual review required.'
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        phase=None;before=prior.prior.live.context();original=prior.prior.scene()
        with Page() as page:
            window=OptionInput(session['app'],page)
            def click(selector,expr=None):
                proof['step']=selector;save();window.click(selector)
                if expr:page.wait_for_function(expr,timeout=45000)
            def settled():
                end=time.monotonic()+40
                while prior.prior.get('/api/star-layer/state')['busy']:
                    assert time.monotonic()<end;time.sleep(.1)
            def capture(name,delay=2):
                time.sleep(delay);path=folder/(str(scale).replace('.','-')+'-'+name+'.png');r=window.capture(path);r['path']=path.relative_to(ROOT).as_posix();r['sha256']=sha(path);r['delay_seconds']=delay;proof['captures'].append(r);save()
            page.wait_for_function('location.pathname==="/"&&appState&&!pending',timeout=45000)
            click('#experiment','!pending&&appState.mode==="experiment"');click('#load','!pending&&appState.physics?.paused')
            phase=prior.prior.live.material(prior.prior.get()['physics']);proof['physical_before']=phase
            saved=json.loads((ROOT/'evidence/stars-layer-session-preservation-20261128d.json').read_text());assert phase==saved['physical_after']
            click('#atlas','!pending&&appState.mode==="atlas"');before=prior.prior.live.context();original=prior.prior.scene()
            for scale in [1,1.5]:
                window.select('#ui-scale',str(scale))
                click('#open-content','location.pathname==="/content.html"');click('#star-catalog-link','location.pathname==="/stars.html"')
                click('#show-gaia-layer','location.pathname==="/"&&document.getElementById("gaia-layer-panel").open&&appState&&!pending')
                click('#gaia-layer-load');settled();capture('visible-after-2s')
                click('#gaia-layer-visible');settled();capture('hidden-after-2s');capture('hidden-after-5s',3)
                click('#gaia-layer-visible');settled();capture('visible-again-after-2s')
                click('#gaia-layer-restore');settled();capture('restored-after-2s')
            proof['DOM_readings']=page.evaluate('Object.fromEntries(["gaia-layer-visible","gaia-layer-load","gaia-layer-restore"].map(id=>{const e=document.getElementById(id),r=e.getBoundingClientRect();return[id,{text:e.textContent,hidden:e.hidden,visible:getComputedStyle(e).visibility,rect:{x:r.x,y:r.y,w:r.width,h:r.height}}]}))')
            click('#gaia-layer-catalogue','location.pathname==="/stars.html"');click('#back-content','location.pathname==="/content.html"')
            click('header a.back','location.pathname==="/"&&appState&&!pending');window.select('#ui-scale','1')
        assert prior.prior.live.material(prior.prior.get()['physics'])==phase and prior.prior.scene()==original
        after=prior.prior.live.context();assert all(before[k]==after[k] for k in ['et','utc','paused','rate'])
        for key,value in before['navigation'].items():
            assert all(abs(a-b)<=1e-12 for a,b in zip(value,after['navigation'][key],strict=True)) if key=='Up' else value==after['navigation'][key],key
        proof['physical_after']=prior.prior.live.material(prior.prior.get()['physics'])
        assert all(sha(ROOT/n)==v for n,v in proof['source_sha256'].items())
        proof.update(accepted=True,completed=True,native_context_before=before,native_context_after=after,script_sha256=sha(Path(__file__)))
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if window is not None:proof['actions']=window.actions
    save();print(json.dumps({k:proof.get(k) for k in ['accepted','completed','step','failure']}),flush=True)


if __name__=='__main__':main()
