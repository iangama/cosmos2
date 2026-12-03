"""Save and preserve the live0326 session before integrated-laboratory review."""
from pathlib import Path
import hashlib
import json
import shutil
import time
import traceback
import urllib.request
import psutil
from websockets.sync.client import connect
from cef_page_v3 import Page
from ordinary_option_input_v4 import OptionInput
from ordinary_native_input_v11 import NativeInput

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'output/original-flow-hotfix-product0.32.6'
FOLDER=ROOT/'output/creative-laboratory-session-preservation-20261203b'
OUT=ROOT/'evidence/creative-laboratory-session-preservation-20261203b.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def get(route):return json.load(urllib.request.urlopen('http://127.0.0.1:4700'+route,timeout=30))
def material(p):return {k:p.get(k) for k in ['system_id','revision','time','paused','bodies','atlas_initial','interventions']}


def context():
    script='local n=openspace.navigation.getNavigationState("Root");return {navigation=n,et=openspace.time.currentTime(),utc=openspace.time.UTC(),paused=openspace.time.isPaused(),rate=openspace.time.deltaTime()}'
    with connect('ws://127.0.0.1:4682',open_timeout=3,close_timeout=.2,ping_interval=None) as ws:
        ws.send(json.dumps(dict(type='apiHandshake',apiVersion=dict(major=1,minor=0,patch=0))))
        ws.send(json.dumps(dict(topic=1,type='luascript',payload={'script':script,'return':True})))
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            value=json.loads(ws.recv(timeout=max(.1,deadline-time.monotonic())))
            if value.get('topic')==1:return value['payload']['1']
        raise TimeoutError('Native read-only context')


def main():
    assert not FOLDER.exists() and not OUT.exists();FOLDER.mkdir()
    proof=dict(accepted=False,completed=False,files=[],actions=[],scope='Real original Save session button and read-only phase/camera/epoch checks; preserve all mutable disk state before normal shutdown and UI-only selection.')
    try:
        session=json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
        assert Path(session['serverScript']).resolve()==OLD/'app/server.py'
        proof['session']=session
        proof['processes']={k:dict(pid=session[k],created=psutil.Process(session[k]).create_time(),exe=psutil.Process(session[k]).exe()) for k in ['app','server','launcher']}
        NativeInput(session['app']).focus();time.sleep(2)
        with Page() as recovery_page:
            recovery_window=OptionInput(session['app'],recovery_page)
            if recovery_page.evaluate('location.pathname==="/content.html"'):
                recovery_window.capture(FOLDER/'package-error-before-recovery.png')
                recovery_window.click('header a.back')
                recovery_page.wait_for_function('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"',timeout=45000)
            proof['preparation_actions']=recovery_window.actions
        for kind in ['spatial','layers','particles','solar-zone']:
            value=get('/api/'+kind+'/state');assert not value.get('active') and not value.get('busy') and not value.get('recovery_required'),kind
        initial=get('/api/state');assert initial['mode'] in ('atlas','experiment') and initial['physics']['paused']
        proof['physical_before']=material(initial['physics']);proof['context_before']=context()
        # Retain both the pre-save bytes and the refreshed native save.
        shutil.copytree(OLD/'gravity-sessions',FOLDER/'gravity-before')
        with Page() as page:
            window=OptionInput(session['app'],page)
            page.wait_for_function('location.pathname==="/"&&appState&&!pending')
            for kind in ['layers','spatial']:
                if page.evaluate('!document.getElementById('+json.dumps(kind+'-panel')+').hidden'):
                    window.click('#'+kind+'-panel-close')
            if initial['mode']=='atlas':
                window.click('#experiment');page.wait_for_function('!pending&&appState.mode==="experiment"')
            assert material(get('/api/state')['physics'])==proof['physical_before']
            began=time.time();window.click('#save');page.wait_for_function('!pending&&document.getElementById("notice").textContent!=="Aplicando comando…"')
            path=OLD/'gravity-sessions/latest.json';assert path.stat().st_mtime>=began-1
            metadata=json.loads(path.read_text());assert metadata['system_id']==proof['physical_before']['system_id']
            assert sha(path.parent/metadata['binary'])==metadata['sha256']
            assert material(get('/api/state')['physics'])==proof['physical_before']
            if initial['mode']=='atlas':
                window.click('#atlas');page.wait_for_function('!pending&&appState.mode==="atlas"')
            proof['context_after']=context()
            before,after=proof['context_before'],proof['context_after']
            assert all(before[k]==after[k] for k in ['et','utc','paused','rate'])
            for k,v in before['navigation'].items():
                assert all(abs(a-b)<=1e-12 for a,b in zip(v,after['navigation'][k],strict=True)) if k=='Up' else v==after['navigation'][k],k
            proof['physical_after']=material(get('/api/state')['physics']);assert proof['physical_after']==proof['physical_before']
            capture=FOLDER/'saved-owner-atlas.png';proof['capture']=window.capture(capture);proof['capture']['sha256']=sha(capture);proof['actions']=window.actions
        selected=[]
        for p in OLD.rglob('*'):
            relative=p.relative_to(OLD)
            if p.is_file() and relative.parts[0] not in {'app','data','__pycache__'} and '__pycache__' not in relative.parts:
                selected.append((p,Path('mutable-state')/relative))
        for p in (ROOT/'user').rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:selected.append((p,Path('root-user')/p.relative_to(ROOT/'user')))
        names=['config/local-working-product.json','config/window.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd',
            'output/session.json','scripts/open-working-cosmos2-v5.py','scripts/launch-working-cosmos2-v5.py',
            'scripts/open-working-cosmos2-v6.py','scripts/launch-working-cosmos2-v6.py',
            'scripts/open-working-cosmos2-v9.py','scripts/launch-working-cosmos2-v9.py',
            'scripts/open-working-cosmos2-v17.py','scripts/launch-working-cosmos2-v17.py','.runtime-is4-stream/cosmos2.cfg']
        selected.extend((ROOT/n,Path('entry-before')/n) for n in names)
        for source,relative in selected:
            destination=FOLDER/relative;destination.parent.mkdir(parents=True,exist_ok=True)
            digest=sha(source);shutil.copy2(source,destination);assert sha(source)==sha(destination)==digest
            proof['files'].append(dict(source=source.relative_to(ROOT).as_posix(),preserved=destination.relative_to(ROOT).as_posix(),sha256=digest,bytes=source.stat().st_size))
        proof['saved_phase_metadata']={k:metadata.get(k) for k in ['schema','binary','sha256','system_id','revision','body_count']}
        assert all(sha(ROOT/r['source'])==sha(ROOT/r['preserved'])==r['sha256'] for r in proof['files'])
        proof['script_sha256']=sha(Path(__file__));proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','failure']}|dict(files=len(proof['files'])),ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
