"""Return the original owner entries to the accepted0311 after failed visual trials."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import os
import shutil
import time
import traceback

import psutil
from cef_page_v2 import Page
from ordinary_option_input_v4 import OptionInput
from ordinary_native_input_v9 import NativeInput
from ordinary_native_input_v9 import NativeInput

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out=ROOT/'evidence/working-stars-baseline-restored-20261203a.json';folder=ROOT/'output/working-stars-baseline-restored-20261203a'
    assert not out.exists() and not folder.exists();folder.mkdir()
    proof=dict(accepted=False,completed=False,scope='Restore accepted0311 owner selection/default browser after refused Gaia visual trials. Normal Save was preserved before close; new process/load from saved disk, no live-process continuity claim. New Gaia candidates remain isolated.')
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        latest=ROOT/'evidence/stars-layer-session-preservation-20261203b.json';saved=json.loads(latest.read_text());assert saved['accepted'] and saved['completed']
        session=saved['session']
        NativeInput(session['app']).key(115,alt=True)
        for key in ['app','server','launcher']:
            try:psutil.Process(session[key]).wait(timeout=30)
            except psutil.NoSuchProcess:pass
        proof['closed_processes']={k:session[k] for k in ['app','server','launcher']};save()
        idle=SourceFileLoader('restored_stars_idle',str(ROOT/'scripts/preserve-working-stars-layer-session-v1.py')).load_module();idle.idle()
        old_path=ROOT/'evidence/stars-layer-session-preservation-20261203a.json';old=json.loads(old_path.read_text());assert old['accepted']
        names=['config/local-working-product.json','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd']
        for name in names:
            row=next(r for r in old['files'] if r['source']==name);source=ROOT/row['preserved'];assert sha(source)==row['sha256'];shutil.copy2(source,ROOT/name)
        proof['restored_entry_sha256']={n:sha(ROOT/n) for n in names};proof['selection_restored']=True;save()
        began=time.time();os.startfile(str(ROOT/'Iniciar-Cosmos2.cmd'));end=time.monotonic()+300
        while True:
            try:
                current=json.loads((ROOT/'output/session.json').read_text());assert current['localProductVersion']=='0.31.1'
                assert psutil.Process(current['app']).create_time()>=began-1 and (ROOT/'output/bootstrap-ui.json').stat().st_mtime>=began-1
                break
            except (OSError,ValueError,KeyError,AssertionError,psutil.NoSuchProcess):
                assert time.monotonic()<end;time.sleep(.2)
        proof['new_session']=current;save()
        with Page() as page:
            page.wait_for_function('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"',timeout=60000)
            window=OptionInput(current['app'],page);window.click('#experiment');page.wait_for_function('!pending&&appState.mode==="experiment"')
            window.click('#load');page.wait_for_function('!pending&&appState.physics?.paused')
            live=SourceFileLoader('restored_stars_context',str(ROOT/'scripts/preserve-working-maps-session-v2.py')).load_module()
            phase=live.material(page.evaluate('appState.physics'));assert phase==saved['physical_after']
            window.click('#atlas');page.wait_for_function('!pending&&appState.mode==="atlas"')
            assert page.evaluate('Number(getComputedStyle(document.body).zoom)')==1
            proof['restored_phase']=phase;proof['native_context']=live.context()
            path=folder/'accepted-owner-atlas-restored.png';time.sleep(1);proof['capture']=window.capture(path);proof['capture']['sha256']=sha(path);proof['actions']=window.actions
        assert 'DisableAcceleratedRendering = true' not in (ROOT/'.runtime-is4-stream/cosmos2.cfg').read_text()
        proof.update(accepted=True,completed=True,previous_preservation_sha256=sha(latest),baseline_preservation_sha256=sha(old_path),script_sha256=sha(Path(__file__)))
    except Exception:proof['failure']=traceback.format_exc()
    save();print(json.dumps({k:proof.get(k) for k in ['accepted','completed','selection_restored','failure']}),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
