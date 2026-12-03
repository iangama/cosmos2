"""Review only0323 CSS via original controls, paired native/CEF pixels and context guards."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import base64
import subprocess
import unicodedata
import hashlib
import json
import time
import traceback

from cef_page_v2 import Page
from ordinary_option_input_v4 import OptionInput

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.32.6'
prior=SourceFileLoader('local_scale_observations',str(ROOT/'scripts/verify-native-working-stars-layer-v1.py')).load_module()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    folder=ROOT/'output/native-stars-layer-text-20261203b'
    out=ROOT/'evidence/native-stars-layer-text-20261203b.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    proof=dict(accepted=False,completed=False,visual_accepted=False,captures=[],actions=[],checks=[],javascript_errors=[],
        scope='Unchanged0322 app/data in0326, default browser, original owner-path100/150% load/hide/show/restore and paired Windows-before/CEF/Windows-after. Functional success requires separate pixel review. Exact phase/sky/context guards; no data/science re-audit, selection or performance claim.')
    window=None
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        entry_path=ROOT/'evidence/working-stars-layer-entry-20261203h.json'
        entry=json.loads(entry_path.read_text());assert entry['accepted'] and entry['completed']
        saved_path=ROOT/'evidence/stars-layer-session-preservation-20261203h.json'
        saved=json.loads(saved_path.read_text());assert saved['accepted']
        session=json.loads((ROOT/'output/session.json').read_text());assert session==entry['session']
        assert session['localProductVersion']=='0.32.6'
        manifest=json.loads((PRODUCT/'build-manifest.json').read_text())
        sources={(PRODUCT/n).relative_to(ROOT).as_posix():s for n,s in manifest['files_sha256'].items()}
        sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),entry_path,saved_path,ROOT/'evidence/native-text-review-audit-20261203a.json',ROOT/'scripts/read-native-screenshot-text-v3.ps1',PRODUCT/'build-manifest.json']})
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
                ocr_path=folder/(name+'-native-before-ocr.json')
                source=folder/(name+'-native-before.png')
                result=subprocess.run(['powershell.exe','-MTA','-NoProfile','-File',str(ROOT/'scripts/read-native-screenshot-text-v3.ps1'),'-ImagePath',str(source),'-OutputPath',str(ocr_path)],cwd=ROOT,capture_output=True,text=True,encoding='utf8',timeout=45)
                assert result.returncode==0,result.stdout+result.stderr
                reading=json.loads(ocr_path.read_text());assert reading['SHA256']==sha(source)
                def norm(value):return ''.join(c for c in unicodedata.normalize('NFKD',value).casefold() if c.isalnum())
                required=['Estrelas Gaia DR3','Exibir posições Gaia','Capturar imagem']
                required.append('Camada Gaia removida' if name.endswith('restored') else 'Camada Gaia visível' if name.endswith('visible-again') else 'Camada Gaia oculta' if name.endswith('hidden') else '100.000 posições Gaia confirmadas')
                dom=proof['DOM_readings'][name]
                assert 'Estrelas Gaia DR3' in dom['summary'] and 'Exibir posições Gaia' in dom['checkbox']
                assert ('100.000' in dom['status']) if name.endswith('-visible') else ('Camada Gaia' in dom['status'])
                missing=[value for value in required if norm(value) not in norm(reading['Text'])]
                proof.setdefault('ocr_checks',[]).append(dict(state=name,receipt=ocr_path.relative_to(ROOT).as_posix(),sha256=sha(ocr_path),source_sha256=sha(source),required=required,unconfirmed=missing))
                if scale==1.5:assert not missing,(name,missing,reading['Text'])
                else:proof['ocr_checks'][-1]['limitation']='Small100% text may be mistranscribed by OCR; exact DOM labels and native100000 count checked, real OS controls tested. Strict full-string OCR required at150%.'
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
        assert len(proof['ocr_checks'])==8 and all(not c['unconfirmed'] for c in proof['ocr_checks'] if c['state'].startswith('1-5-'))
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if window is not None:proof['actions']=window.actions
    save();print(json.dumps({k:proof.get(k) for k in ['accepted','completed','visual_accepted','checks','step','failure']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
