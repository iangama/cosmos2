"""Targeted regression for real package coverage and Gaia return; inherit unchanged Gaia UI checks."""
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
STAGE=ROOT/'output/c204-stars-ui-staging-v2'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder=ROOT/f'output/c204-stars-content-ui-{args.label}';out=ROOT/f'evidence/c204-stars-content-ui-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    prepared=json.loads((STAGE/'preparation.json').read_text())
    assert prepared['accepted'] and all(sha(STAGE/n)==s for n,s in prepared['files_sha256'].items())
    fixture_path=ROOT/'output/c204-stars-content-packages-20261127a.json';packages=json.loads(fixture_path.read_text())
    decays=next(p for p in packages['packages'] if p['id']=='science:decays')
    assert isinstance(decays['coverage']['states'],str) and not any(k in decays['coverage'] for k in ['N','Z','A'])
    sources={(STAGE/n).relative_to(ROOT).as_posix():s for n,s in prepared['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),STAGE/'preparation.json',fixture_path]})
    protected={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'output/session.json',ROOT/'config/local-working-product.json']}
    proof=dict(accepted=False,completed=False,checks=[],javascript_errors=[],screenshots=[],source_sha256=sources,
        protected_sha256=protected,scope='Targeted headless content metadata and Gaia return100/150%;14actual package schemas frozen from original endpoint. Gaia endpoints actual; unchanged Gaia controls/data/science not retested. Native correction journey pending.')
    process=browser=None
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    base=f'http://127.0.0.1:{port}';opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    atlas=dict(epoch=dict(utc='2026-11-27T00:00:00Z',et_tdb_s=0),bodies=[dict(id='sol:naif:599',naif_id='599',name='Júpiter',properties=[])])
    def call(path,body=None):
        request=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        with opener.open(request,timeout=10) as response:return json.load(response)
    try:
        env=os.environ.copy();env.update(COSMOS2_ROOT=str(ROOT),COSMOS2_STORAGE=str(folder/'private-storage'))
        with (folder/'server.log').open('xb') as log:
            process=subprocess.Popen([sys.executable,'-u','-Xutf8',str(STAGE/'app/server.py'),'--port',str(port)],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
        end=time.monotonic()+40
        while True:
            assert process.poll() is None
            try:call('/health');break
            except OSError:assert time.monotonic()<end;time.sleep(.05)
        with sync_playwright() as p:
            executable=Path(p.chromium.executable_path)
            if not executable.is_file():executable=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
            browser=p.chromium.launch(headless=True,executable_path=str(executable),args=['--disable-background-networking'])
            for scale in [1,1.5]:
                context=browser.new_context(viewport=dict(width=1440,height=900))
                context.add_init_script("localStorage.setItem('cosmos2-ui-scale',"+json.dumps(str(scale))+")")
                context.route('**/api/atlas/state',lambda route:route.fulfill(json=atlas))
                context.route('**/api/packages/catalog',lambda route:route.fulfill(json=packages))
                page=context.new_page();page.set_default_timeout(15000)
                page.on('pageerror',lambda error:proof['javascript_errors'].append(str(error)))
                page.goto(base+'/content.html?body=599&view=packages')
                expect(page.locator('#content-status')).to_contain_text('Dados locais carregados')
                if scale==1:
                    for package in packages['packages']:
                        page.locator('[data-package-id='+json.dumps(package['id'])+']').click()
                        expect(page.locator('#package-title')).to_have_text(package['name'])
                        assert page.locator('#package-metadata').inner_text().strip()
                    proof['checks'].append(dict(name='all14actual_coverage_schemas_render_without_exceptions',count=len(packages['packages'])))
                page.locator('#package-search').fill(decays['name'])
                page.locator('[data-package-id="science:decays"]').click()
                expect(page.locator('#package-metadata')).to_contain_text('10 núcleos pais')
                expect(page.locator('#package-metadata')).to_contain_text('19 canais')
                page.locator('article').hover();page.mouse.wheel(0,720);page.wait_for_timeout(150)
                scroll=page.locator('article').evaluate('(e)=>e.scrollTop')
                page.locator('#star-catalog-link').click();expect(page.locator('#search-stars')).to_be_enabled()
                assert page.locator('.star-row').count()==20
                page.locator('#back-content').click()
                expect(page.locator('#content-status')).to_contain_text('Dados locais carregados')
                expect(page.locator('#show-packages')).to_have_attribute('aria-pressed','true')
                expect(page.locator('#package-title')).to_have_text(decays['name'])
                expect(page.locator('#package-search')).to_have_value(decays['name'])
                expect(page.locator('#reference-body')).to_have_value('599')
                page.wait_for_timeout(100);assert abs(page.locator('article').evaluate('(e)=>e.scrollTop')-scroll)<=1
                target=folder/('returned-decays-'+str(scale).replace('.','-')+'.png');page.screenshot(path=str(target))
                proof['screenshots'].append(target.relative_to(ROOT).as_posix());proof['checks'].append(dict(scale=scale,name='real_decays_metadata_and_complete_return_context',article_scroll=scroll))
                context.close()
            browser.close();browser=None
        assert not proof['javascript_errors']
        call('/api/shutdown',{});assert process.wait(timeout=20)==0;process=None
        assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if browser:
            try:browser.close()
            except Exception:pass
        if process and process.poll() is None:
            try:call('/api/shutdown',{});process.wait(timeout=20)
            except Exception:process.terminate();process.wait(timeout=10)
        out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in proof.items() if k not in ['source_sha256','protected_sha256']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
