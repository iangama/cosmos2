"""Supplementary Chromium checks of the new catalogue, using real Gaia HTTP and frozen content context."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import traceback
import urllib.request

from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/c204-stars-ui-staging-v1'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder=ROOT/f'output/c204-stars-ui-{args.label}';out=ROOT/f'evidence/c204-stars-ui-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    prepared=json.loads((STAGE/'preparation.json').read_text())
    assert prepared['accepted'] and all(sha(STAGE/name)==value for name,value in prepared['files_sha256'].items())
    sources={(STAGE/name).relative_to(ROOT).as_posix():value for name,value in prepared['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),STAGE/'preparation.json']})
    protected={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'output/session.json',ROOT/'config/local-working-product.json']}
    proof=dict(accepted=False,completed=False,checks=[],screenshots=[],javascript_errors=[],unexpected_requests=[],
        source_sha256=sources,protected_sha256=protected,native_user_flow_accepted=False,
        scope='Headless Chromium supplemental only: actual Gaia HTTP/list/ficha/error/recovery at100/150%, frozen Atlas/packages responses only for data-page return context. No original launcher/native journey or milestone acceptance.')
    database=STAGE/'data/stars-gaia-dr3/catalogue.sqlite3';hidden=database.with_suffix('.held')
    process=browser=None
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    base=f'http://127.0.0.1:{port}'

    def call(path,body=None):
        request=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        with OPENER.open(request,timeout=10) as response:return json.load(response)

    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

    def shot(page,name):
        target=folder/(name+'.png');page.screenshot(path=str(target));proof['screenshots'].append(target.relative_to(ROOT).as_posix())

    packages=[]
    for suffix in ['a','b']:
        packages.append(dict(id='fixture-'+suffix,name='Pacote de teste '+suffix.upper(),version='1',credits='Fixture local de contexto',
            content_kind='catalog_visualization',terms=dict(note='Somente fixture de UI'),coverage=dict(extent='Contexto de teste'),
            units=['pc'],frame='ICRS',files=[],total_bytes=0,last_verification=None,verification_cache_current=False))
    atlas=dict(epoch=dict(utc='2026-11-27T00:00:00Z',et_tdb_s=0),bodies=[
        dict(id='sol:naif:'+sid,naif_id=sid,name=name,properties=[]) for sid,name in [('399','Terra'),('599','Júpiter')]])
    try:
        env=os.environ.copy();env.update(COSMOS2_ROOT=str(ROOT),COSMOS2_STORAGE=str(folder/'private-storage'))
        with (folder/'server.log').open('xb') as log:
            process=subprocess.Popen([sys.executable,'-u','-Xutf8',str(STAGE/'app/server.py'),'--port',str(port)],
                cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
        end=time.monotonic()+40
        while True:
            assert process.poll() is None,'UI candidate exited.'
            try:call('/health');break
            except OSError:assert time.monotonic()<end;time.sleep(.05)
        with sync_playwright() as p:
            executable=Path(p.chromium.executable_path)
            if not executable.is_file():executable=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
            assert executable.is_file();proof['browser_executable']=str(executable)
            browser=p.chromium.launch(headless=True,executable_path=str(executable),args=['--disable-background-networking'])
            for scale in [1,1.5]:
                context=browser.new_context(viewport=dict(width=1440,height=900),device_scale_factor=1)
                context.add_init_script("localStorage.setItem('cosmos2-ui-scale',"+json.dumps(str(scale))+")")
                def route(request):
                    url=request.request.url
                    if url==base+'/api/atlas/state':return request.fulfill(json=atlas)
                    if url==base+'/api/packages/catalog':return request.fulfill(json=dict(packages=packages,manifest_sha256='fixture-context'))
                    if not url.startswith(base+'/'):
                        proof['unexpected_requests'].append(url);return request.abort()
                    request.continue_()
                context.route('**/*',route)
                page=context.new_page();page.set_default_timeout(15000)
                page.on('pageerror',lambda error:proof['javascript_errors'].append(str(error)))
                def step(name):proof['step']=str(scale)+':'+name;save()
                def ready():expect(page.locator('#search-stars')).to_be_enabled()
                def search(query):
                    page.locator('#star-query').fill(query);page.locator('#search-stars').click();ready()
                def check(name):proof['checks'].append(dict(scale=scale,name=name));save()
                step('content_entry')
                page.goto(base+'/content.html?body=599');expect(page.locator('#content-status')).to_contain_text('Dados locais carregados')
                page.locator('#show-packages').click();page.locator('#package-search').fill('B')
                page.locator('#package-list button[data-package-id="fixture-b"]').click()
                page.locator('#star-catalog-link').click();ready();expect(page.locator('.star-row')).to_have_count(20)
                assert page.evaluate("document.documentElement.style.getPropertyValue('--ui-scale')")==str(scale)
                assert 'return=' in page.url
                check('discover_from_content_with_preserved_context')
                step('pagination')
                first_id=page.locator('.star-row').first.get_attribute('data-source-id')
                page.locator('#next-page').click();ready();expect(page.locator('#result-count')).to_contain_text('21–40')
                assert page.locator('.star-row').first.get_attribute('data-source-id')!=first_id
                page.locator('#previous-page').click();ready();assert page.locator('.star-row').first.get_attribute('data-source-id')==first_id
                assert page.locator('#star-list').evaluate('(e)=>e.scrollHeight>e.clientHeight')
                page.locator('#star-list').hover();page.mouse.wheel(0,800)
                page.wait_for_function("document.getElementById('star-list').scrollTop>0")
                check('pagination_and_list_wheel_scrolling')
                step('ficha')
                page.locator('.star-row').first.click();expect(page.locator('#source-card')).to_be_visible()
                expect(page.locator('.source-id')).to_have_text('gaia:dr3:'+first_id)
                assert type(first_id) is str and int(first_id)>2**53
                expect(page.locator('#source-card')).to_contain_text('J2016.0 TCB')
                expect(page.locator('#source-card')).to_contain_text('sigma radial')
                expect(page.locator('#source-card')).to_contain_text('ESA/Gaia/DPAC')
                assert not page.get_by_role('button',name='Viajar').count()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                shot(page,'source-'+str(scale).replace('.','-'))
                page.locator('#source-panel').hover();page.mouse.wheel(0,1800)
                page.wait_for_function("document.getElementById('source-panel').scrollTop>0")
                page.locator('#source-card summary').click();expect(page.locator('#source-card details')).to_have_attribute('open','')
                check('full_text_id_epoch_units_limits_and_detail_scrolling')
                step('empty_and_null')
                search('%');expect(page.locator('#empty-results')).to_be_visible();expect(page.locator('.star-row')).to_have_count(0)
                search('3864972938605115520');expect(page.locator('.star-row')).to_have_count(1)
                page.locator('.star-row').click();expect(page.locator('.source-id')).to_have_text('gaia:dr3:3864972938605115520')
                assert page.locator('dt',has_text='Velocidade radial média catalogada').locator('xpath=following-sibling::dd[1]').inner_text()=='Não disponível'
                page.locator('#clear-search').click();ready();expect(page.locator('.star-row')).to_have_count(20)
                check('escaped_empty_search_real_null_radial_velocity_and_clear')
                if scale==1:
                    step('missing_package_recovery')
                    database.rename(hidden)
                    page.locator('#clear-search').click();expect(page.locator('#reload-catalog')).to_be_visible()
                    expect(page.locator('#catalog-status')).to_contain_text('pacote GaiaDR3 mudou')
                    page.locator('#reload-catalog').click();expect(page.locator('#catalog-status')).to_contain_text('não está disponível')
                    shot(page,'missing-package')
                    hidden.rename(database);page.locator('#reload-catalog').click();ready();expect(page.locator('.star-row')).to_have_count(20)
                    check('actual_missing_package_error_and_button_recovery')
                step('return_context')
                page.locator('#back-content').click();expect(page.locator('#show-packages')).to_have_attribute('aria-pressed','true')
                expect(page.locator('#package-search')).to_have_value('B')
                expect(page.locator('#package-title')).to_have_text('Pacote de teste B')
                expect(page.locator('#reference-body')).to_have_value('599')
                check('return_preserves_tab_body_package_and_filter')
                context.close()
            assert not proof['javascript_errors'] and not proof['unexpected_requests']
            browser.close();browser=None
        call('/api/shutdown',{});assert process.wait(timeout=20)==0;process=None
        assert all(sha(ROOT/name)==value for name,value in (sources|protected).items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if hidden.exists() and not database.exists():hidden.rename(database)
        if browser:
            try:browser.close()
            except Exception:pass
        if process and process.poll() is None:
            try:call('/api/shutdown',{});process.wait(timeout=20)
            except Exception:process.terminate();process.wait(timeout=10)
        save()
    print(json.dumps({k:v for k,v in proof.items() if k not in ['source_sha256','protected_sha256']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
