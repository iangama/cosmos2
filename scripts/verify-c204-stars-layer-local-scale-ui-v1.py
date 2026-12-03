"""Changed panel JS only: actual Chromium mutation counts under stable polled states."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import traceback

from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/c204-stars-layer-staging-v4'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args();assert re.fullmatch('[a-z0-9-]{1,20}',args.label)
    out=ROOT/f'evidence/c204-stars-layer-local-scale-ui-{args.label}.json';assert not out.exists()
    proof=dict(accepted=False,completed=False,checks=[],javascript_errors=[],native_user_flow_accepted=False,
        scope='Only new panel polling repaint behavior in isolated actual Chromium100/150%, frozen layer states. MutationObserver proves no repeated text reconstruction. Not native paint or lifecycle re-test.')
    paths=[Path(__file__),STAGE/'app/ui/star-layer.js',STAGE/'app/ui/index.html',STAGE/'app/ui/star-layer.css',STAGE/'preparation.json']
    proof['source_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    try:
        with sync_playwright() as pw:
            exe=Path(pw.chromium.executable_path)
            if not exe.exists():exe=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
            browser=pw.chromium.launch(headless=True,executable_path=str(exe))
            for scale in [1,1.5]:
                state=dict(ok=True,phase='idle',message='A camada Gaia ainda não foi carregada.',busy=False,active=False,recovery_required=False,count=None,visible=False,epoch='J2016.0 TCB',frame='GALACTIC',origin='Baricentro do Sistema Solar',unit='m')
                ui=STAGE/'app/ui';html=(ui/'index.html').read_text()
                html=re.sub(r'<script\b[^>]*>[\s\S]*?</script>','',html)
                html=html.replace('<html lang="pt-BR">','<html lang="pt-BR" style="--ui-scale:'+str(scale)+'">')
                html=html.replace('</body></html>','<script>'+ (ui/'star-layer.js').read_text()+'</script></body></html>')
                context=browser.new_context(viewport=dict(width=1440,height=900))
                def route(r):
                    path=r.request.url.split('paint.test',1)[-1].split('?',1)[0]
                    if path=='/api/star-layer/state':return r.fulfill(json=state)
                    if path=='/api/star-layer/command':
                        body=r.request.post_data_json
                        if body['action']=='load':state.update(phase='ready',active=True,visible=True,count=100000,message='100.000 posições Gaia confirmadas na cena · J2016.0 TCB.')
                        elif body['action']=='visibility':state.update(visible=body['visible'],message='Camada Gaia visível.' if body['visible'] else 'Camada Gaia oculta. O céu anterior será devolvido ao sair.')
                        else:state.update(phase='idle',active=False,visible=False,count=None,message='Camada Gaia removida; as duas camadas anteriores do céu foram restauradas.')
                        return r.fulfill(json=state)
                    if path=='/':return r.fulfill(body=html,content_type='text/html')
                    file=(ui/path.lstrip('/')).resolve()
                    if file.is_relative_to(ui.resolve()) and file.is_file():return r.fulfill(path=str(file))
                    return r.fulfill(status=404,body='')
                context.route('**/*',route);page=context.new_page();page.on('pageerror',lambda e:proof['javascript_errors'].append(str(e)))
                page.goto('http://paint.test/?gaia=1');expect(page.locator('#gaia-layer-load')).to_be_enabled()
                page.evaluate('window.textChanges=[];new MutationObserver(records=>textChanges.push(...records.map(r=>r.type))).observe(document.getElementById("gaia-layer-panel"),{subtree:true,childList:true,characterData:true})')
                for name in ['idle','ready','hidden','restored']:
                    if name=='ready':page.locator('#gaia-layer-load').click();expect(page.locator('#gaia-layer-status')).to_contain_text('100.000')
                    elif name=='hidden':page.locator('#gaia-layer-visible').click();expect(page.locator('#gaia-layer-status')).to_contain_text('oculta')
                    elif name=='restored':page.locator('#gaia-layer-restore').click();expect(page.locator('#gaia-layer-status')).to_contain_text('removida')
                    page.wait_for_timeout(450);page.evaluate('textChanges=[]');page.wait_for_timeout(1800)
                    changes=page.evaluate('textChanges.length');assert changes==0,(scale,name,changes)
                    bounds=page.locator('#gaia-layer-panel').bounding_box();assert bounds and bounds['x']>=0 and bounds['x']+bounds['width']<=1441,bounds
                    assert abs(page.locator('#gaia-layer-status').evaluate('(e)=>parseFloat(getComputedStyle(e).fontSize)')-12*scale)<.01
                    proof['checks'].append(dict(scale=scale,state=name,stable_text_mutations_over_1800ms=changes,bounds=bounds))
                context.close()
            browser.close()
        assert not proof['javascript_errors']
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','checks','failure']}),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
