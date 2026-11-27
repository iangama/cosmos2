"""Curate only the new Gaia consultation from the original launcher and data page with Windows input."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import hashlib
import json
import time
import traceback
import urllib.request

from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput
from ordinary_native_input_v9 import user

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.31.1'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
live=SourceFileLoader('stars_native_context',str(ROOT/'scripts/preserve-working-maps-session-v2.py')).load_module()


def get(path='/api/state'):
    return json.load(urllib.request.urlopen('http://127.0.0.1:4700'+path,timeout=20))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder=ROOT/f'output/native-working-stars-{args.label}';out=ROOT/f'evidence/native-working-stars-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    session=json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
    entry=json.loads((ROOT/'evidence/working-stars-entry-20261127b.json').read_text())
    saved=json.loads((ROOT/'evidence/stars-session-preservation-20261127b.json').read_text())
    assert entry['accepted'] and entry['session']==session and saved['accepted']
    assert Path(session['serverScript']).resolve()==PRODUCT/'app/server.py'
    manifest=json.loads((PRODUCT/'build-manifest.json').read_text())
    sources={(PRODUCT/name).relative_to(ROOT).as_posix():value for name,value in manifest['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),PRODUCT/'build-manifest.json',
        ROOT/'scripts/ordinary_option_input_v3.py',ROOT/'scripts/ordinary_native_input_v9.py',ROOT/'scripts/cef_page_v2.py',
        ROOT/'scripts/preserve-working-maps-session-v2.py',ROOT/'C2-04-ESTRELAS-CONSULTA-CONTRATO-20261127.md']})
    protected={row['source']:row['sha256'] for row in saved['files'] if row['source'].startswith('user/') or row['source'].startswith('output/original-flow-hotfix-product0.30.1/')}
    proof=dict(accepted=False,completed=False,visual_accepted=False,checks=[],captures=[],actions=[],javascript_errors=[],
        session=session,source_sha256=sources,protected_sha256=protected,
        scope='Only new Gaia data consultation: original cmd→Dados e fontes→catalogue, genuine Windows mouse/keyboard100/150%, search/page/ficha/scroll/null/error/recovery/return. Native context read-only. No stellar3D exploration, old-feature retesting, performance or milestone acceptance.')
    database=PRODUCT/'data/stars-gaia-dr3/catalogue.sqlite3';hidden=database.with_suffix('.held')
    prior_path=ROOT/'evidence/native-working-stars-20261127a.json'
    prior=json.loads(prior_path.read_text());assert not prior['accepted'] and len(prior['checks'])==5
    assert all('renderPackage' in json.dumps(error) for error in prior['javascript_errors'])
    previous=json.loads((ROOT/'output/original-flow-hotfix-product0.31.0/build-manifest.json').read_text())
    inherited_names=[name for name in previous['files_sha256'] if name.startswith(('app/star_','app/ui/stars.','data/stars-gaia-dr3/'))]
    assert inherited_names and all(manifest['files_sha256'][name]==previous['files_sha256'][name] for name in inherited_names)
    proof['inherited_100_percent_checks']=prior['checks']
    proof['inherited_100_percent_receipt_sha256']=sha(prior_path)
    proof['inherited_100_percent_scope']='Only five individually completed100% Gaia groups with identical Gaia source/data bytes; the old whole-journey receipt remains refused. Return is newly tested100/150%, and remaining Gaia150% groups run now.'
    window=None;scale=1

    def persist():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

    try:
        assert all(sha(ROOT/name)==value for name,value in (sources|protected).items())
        with Page() as page:
            page.on('pageerror',lambda error:proof['javascript_errors'].append(error))
            window=OptionInput(session['app'],page)
            def wait(expression):page.wait_for_function(expression,timeout=45000)
            def click(selector,expression=None):
                proof['step']=str(scale)+':'+selector;persist();window.click(selector)
                if expression:wait(expression)
            def fill(selector,value):
                proof['step']=str(scale)+':'+selector+'='+value;persist();window.fill(selector,value)
                wait('document.querySelector('+json.dumps(selector)+').value==='+json.dumps(value))
            def ready():wait('typeof available!=="undefined"&&available&&!busy&&!sourceBusy')
            def capture(name):
                path=folder/(str(scale).replace('.','-')+'-'+name+'.png');assert not path.exists();time.sleep(.2)
                record=window.capture(path);record['path']=path.relative_to(ROOT).as_posix();record['sha256']=sha(path)
                proof['captures'].append(record);persist()
            def check(name,**details):proof['checks'].append(dict(scale=scale,name=name,**details));persist()
            def stable():assert live.material(get()['physics'])==phase
            def wheel(selector,delta):
                expression='''(()=>{const e=document.querySelector(SELECTOR),r=e.getBoundingClientRect(),b=document.body.getBoundingClientRect(),z=Number(getComputedStyle(document.body).zoom)||1;
                const factor=Math.abs(b.width/parseFloat(getComputedStyle(document.body).width)-1)<.02?z:1;
                return {x:(r.left+r.width/2)*factor,y:(r.top+Math.min(r.height/2,100))*factor,vw:innerWidth,vh:innerHeight};})()'''.replace('SELECTOR',json.dumps(selector))
                point=page.evaluate(expression);left,top,width,height=window.bounds()
                x=point['x']*width/point['vw'];y=point['y']*height/point['vh'];assert 0<=x<width and 0<=y<height
                window.assert_foreground();user.SetCursorPos(round(left+x),round(top+y));time.sleep(.2)
                user.mouse_event(0x0800,0,0,delta&0xffffffff,0);time.sleep(.25)
                window.actions.append(dict(input='Windows mouse',action='wheel',target=selector,delta=delta))
            wait('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"')
            click('#experiment','!pending&&appState.mode==="experiment"')
            click('#load','!pending&&appState.physics?.paused')
            phase=live.material(get()['physics']);proof['owner_phase_before']=phase
            assert phase['system_id']==saved['saved_phase_metadata']['system_id']
            assert phase['revision']==saved['saved_phase_metadata']['revision'] and len(phase['bodies'])==saved['saved_phase_metadata']['body_count']
            click('#atlas','!pending&&appState.mode==="atlas"')
            if not get('/api/navigation/state')['paused']:
                click('#time-panel summary');click('#atlas-pause','!pending&&navigationState?.paused')
            proof['native_context_before']=live.context()
            for scale in [1,1.5]:
                window.select('#ui-scale',str(scale));stable()
                click('#open-content','location.pathname==="/content.html"&&typeof packageCatalog!=="undefined"&&packageCatalog')
                body=page.evaluate('document.getElementById("reference-body").value')
                click('#show-packages')
                package=page.evaluate('packageCatalog.packages.reduce((best,p)=>p.files.length>best.files.length?p:best)')
                fill('#package-search',package['name'])
                click('[data-package-id='+json.dumps(package['id'])+']')
                wheel('article',-720)
                return_scroll=page.evaluate('document.querySelector("article").scrollTop')
                click('#star-catalog-link','location.pathname==="/stars.html"&&typeof available!=="undefined"');ready()
                assert page.evaluate('Number(getComputedStyle(document.body).zoom)')==scale
                assert page.evaluate('page.total===100000&&page.rows.length===20')
                capture('catalogue-open');check('original_data_entry_discovery_loading_and_current_epoch_label')
                if scale==1.5:
                    first_id=page.evaluate('page.rows[0].source_id');assert type(first_id) is str and int(first_id)>2**53
                    click('#next-page');ready();wait('page.offset===20')
                    click('#previous-page');ready();wait('page.offset===0')
                    wheel('#star-list',-720);wait('document.getElementById("star-list").scrollTop>0')
                    click('.star-row');ready();wait('!document.getElementById("source-card").hidden')
                    assert page.evaluate('document.querySelector(".source-id").textContent')=='gaia:dr3:'+first_id
                    assert page.evaluate('document.getElementById("source-card").textContent.includes("J2016.0 TCB")')
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                    capture('source-ficha');check('ordinary_pagination_wheel_and_ficha_with_exact_id',source_id=first_id)
                    click('#source-card summary')
                    assert page.evaluate('document.querySelector("#source-card details").open')
                    assert page.evaluate('document.querySelector("#source-card").textContent.includes("ESA/Gaia/DPAC")')
                    assert page.evaluate('document.querySelector("#source-panel").scrollTop>0')
                    capture('source-details');check('detail_scrolling_correlations_units_provenance_and_limits')
                    fill('#star-query','%');window.key(13);ready();wait('page.total===0')
                    assert page.evaluate('!document.getElementById("empty-results").hidden');capture('empty-query')
                    fill('#star-query','3864972938605115520');click('#search-stars');ready();wait('page.total===1')
                    click('.star-row');ready();wait('selected==="gaia:dr3:3864972938605115520"')
                    assert page.evaluate('Array.from(document.querySelectorAll("dt")).find(e=>e.textContent==="Velocidade radial média catalogada").nextElementSibling.textContent')=='Não disponível'
                    click('#clear-search');ready();wait('page.total===100000&&document.getElementById("star-query").value===""')
                    check('keyboard_search_empty_message_real_null_and_clear')
                    database.rename(hidden)
                    try:
                        click('#clear-search','!document.getElementById("reload-catalog").hidden&&!busy')
                        assert page.evaluate('document.getElementById("catalog-status").textContent.includes("pacote GaiaDR3 mudou")')
                        click('#reload-catalog','!busy&&document.getElementById("catalog-status").textContent.includes("não está disponível")')
                        capture('missing-package-error')
                    finally:
                        if hidden.exists() and not database.exists():hidden.rename(database)
                    click('#reload-catalog');ready();wait('page.total===100000&&page.rows.length===20')
                    check('actual_package_error_has_visible_action_and_recovers')
                click('#back-content','location.pathname==="/content.html"&&typeof packageCatalog!=="undefined"&&packageCatalog')
                wait('document.getElementById("show-packages").getAttribute("aria-pressed")==="true"')
                assert page.evaluate('selectedPackage')==package['id']
                assert page.evaluate('document.getElementById("package-search").value')==package['name']
                assert page.evaluate('document.getElementById("reference-body").value')==body
                assert abs(page.evaluate('document.querySelector("article").scrollTop')-return_scroll)<=1
                capture('return-data-context')
                click('header a.back','location.pathname==="/"&&typeof appState!=="undefined"&&appState&&!pending&&appState.mode==="atlas"')
                stable();check('return_preserves_data_context_and_physical_phase',article_scroll=return_scroll)
            window.select('#ui-scale','1');stable()
            proof['owner_phase_after']=live.material(get()['physics']);proof['native_context_after']=live.context()
            before,after=proof['native_context_before'],proof['native_context_after']
            assert all(before[key]==after[key] for key in ['et','utc','paused','rate'])
            for key,value in before['navigation'].items():
                assert all(abs(a-b)<=1e-12 for a,b in zip(value,after['navigation'][key],strict=True)) if key=='Up' else value==after['navigation'][key],key
            assert not proof['javascript_errors']
            assert all(sha(ROOT/name)==value for name,value in (sources|protected).items())
            capture('owner-atlas-restored');proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if hidden.exists() and not database.exists():hidden.rename(database)
        if window:proof['actions']=window.actions
        persist()
    print(json.dumps({k:v for k,v in proof.items() if k in ['accepted','completed','visual_accepted','checks','failure','step']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
