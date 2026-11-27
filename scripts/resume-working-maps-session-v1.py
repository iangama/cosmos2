"""Preserve an idle selected product, open its original shortcut, and load its saved phase."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import socket
import time
import traceback

import psutil

from cef_page_v2 import Page
from ordinary_option_input_v3 import OptionInput
from importlib.machinery import SourceFileLoader

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ROOT/'output/original-flow-hotfix-product0.30.1'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
h = SourceFileLoader('resume_maps_native', str(ROOT/'scripts/benchmark-body-points-native.py')).load_module()


def idle():
    processes = []
    for process in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            name = (process.info['name'] or '').lower()
            arguments = process.info['cmdline'] or []
            if name == 'openspace.exe' or (name.startswith('python') and any(
                'cosmos2' in value.lower() and any(part in value.lower() for part in
                ['server.py', 'launch-working', 'open-working']) for value in arguments)):
                processes.append(process.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    ports = {}
    for port in [4700, 8088, 4682]:
        with socket.socket() as connection:
            connection.settimeout(.5)
            ports[str(port)] = connection.connect_ex(('127.0.0.1', port)) == 0
    assert not processes and not any(ports.values()), 'Preserve the live owner session instead of launching.'
    return dict(utc=dt.datetime.now(dt.timezone.utc).isoformat(), processes=processes, connected=ports)


def material(phase):
    return {key: phase.get(key) for key in
            ['system_id', 'revision', 'time', 'paused', 'bodies', 'atlas_initial', 'interventions']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label and len(args.label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    folder = ROOT/f'output/maps-session-resume-{args.label}'
    receipt = ROOT/f'evidence/maps-session-resume-{args.label}.json'
    assert os.name == 'nt' and not folder.exists() and not receipt.exists()
    folder.mkdir()
    proof = dict(accepted=False, completed=False, files=[], actions=[], scope=(
        'The former engine/server were absent. Preserve idle saved bytes, then open the selected original cmd and '
        'load the saved phase with ordinary input. Does not claim continuity of a closed in-memory camera. '
        'Records the newly opened navigation baseline for the separate map profile.'))
    try:
        proof['idle_before'] = idle()
        choice = json.loads((ROOT/'config/local-working-product.json').read_text())
        assert choice['candidate'] == '0.30.1' and ROOT/choice['product'] == PRODUCT
        manifest = json.loads((PRODUCT/'build-manifest.json').read_text())
        assert all(sha(PRODUCT/name) == digest for name, digest in manifest['files_sha256'].items())
        selected = []
        for path in PRODUCT.rglob('*'):
            relative = path.relative_to(PRODUCT)
            if path.is_file() and relative.parts[0] not in {'app', 'data', '__pycache__', 'execution-logs'} and '__pycache__' not in relative.parts:
                selected.append((path, Path('mutable-state')/relative))
        selected.extend((path, Path('root-user')/path.relative_to(ROOT/'user'))
                        for path in (ROOT/'user').rglob('*') if path.is_file() and '__pycache__' not in path.parts)
        for name in ['config/local-working-product.json', 'config/window.json', 'Iniciar-Cosmos2.cmd',
                     'Abrir-Planetas.cmd', 'Abrir-Planetas-e-Luas.cmd', 'output/session.json',
                     'scripts/open-working-cosmos2-v6.py', 'scripts/launch-working-cosmos2-v6.py',
                     '.runtime-is4-stream/cosmos2.cfg']:
            selected.append((ROOT/name, Path('entry-before')/name))
        for source, relative in selected:
            destination = folder/relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            digest = sha(source)
            shutil.copy2(source, destination)
            assert sha(source) == sha(destination) == digest
            proof['files'].append(dict(source=source.relative_to(ROOT).as_posix(),
                preserved=destination.relative_to(ROOT).as_posix(), sha256=digest, bytes=source.stat().st_size))
        saved = json.loads((PRODUCT/'gravity-sessions/latest.json').read_text())
        assert sha(PRODUCT/'gravity-sessions'/saved['binary']) == saved['sha256']
        proof['saved_phase'] = {key: saved.get(key) for key in ['schema', 'binary', 'sha256', 'system_id', 'revision', 'body_count']}
        previous = json.loads((ROOT/'evidence/c214-maps-profile-20261126a.json').read_text())['owner_phase_before']
        proof['expected_phase'] = previous
        proof['idle_after_copy'] = idle()
        started = time.time()
        os.startfile(str(ROOT/'Iniciar-Cosmos2.cmd'))
        deadline = time.monotonic()+300
        while True:
            try:
                session = json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
                assert Path(session['serverScript']).resolve() == PRODUCT/'app/server.py'
                assert psutil.Process(session['app']).create_time() >= started-1
                assert (ROOT/'output/bootstrap-ui.json').stat().st_mtime >= started-1
                assert all(psutil.Process(session[key]).is_running() for key in ['app', 'server', 'launcher'])
                break
            except (OSError, ValueError, KeyError, AssertionError, psutil.NoSuchProcess):
                assert time.monotonic() < deadline, 'Original shortcut startup did not complete.'
                time.sleep(.2)
        proof['session'] = session
        with Page() as page:
            page.wait_for_function('location.pathname==="/"&&appState&&!pending&&appState.mode==="atlas"', timeout=60000)
            window = OptionInput(session['app'], page)
            if page.evaluate('document.querySelector("#ui-scale").value') != '1':
                window.select('#ui-scale', '1')
            proof['opened_capture'] = window.capture(folder/'opened-original-atlas.png')
            proof['navigation_on_open'] = h.get('/api/navigation/state')
            window.click('#experiment')
            page.wait_for_function('!pending&&appState.mode==="experiment"', timeout=60000)
            window.click('#load')
            page.wait_for_function('!pending&&appState.mode==="experiment"&&appState.physics?.system_id==='+json.dumps(saved['system_id']), timeout=60000)
            proof['restored_phase'] = material(h.get('/api/state')['physics'])
            assert proof['restored_phase'] == previous, 'Saved physical phase differs from the last recorded owner phase.'
            window.click('#atlas')
            page.wait_for_function('!pending&&appState.mode==="atlas"', timeout=30000)
            proof['navigation_after'] = h.get('/api/navigation/state')
            proof['favorites'] = h.get('/api/navigation/favorites')['views']
            assert material(h.get('/api/state')['physics']) == previous
            assert proof['favorites'] == json.loads((ROOT/'evidence/c214-maps-profile-20261126a.json').read_text())['owner_favorites_before']
            proof['capture'] = window.capture(folder/'restored-owner-atlas.png')
            assert window.bounds()[2:] == (1440, 900)
            assert page.evaluate('Number(getComputedStyle(document.body).zoom)') == 1
            proof['actions'] = window.actions
        # Startup may replace runtime/entry logs. Mutable product and user saves must not change.
        protected = [row for row in proof['files'] if row['preserved'].startswith(('output/maps-session-resume-'+args.label+'/mutable-state/',
                                                                                 'output/maps-session-resume-'+args.label+'/root-user/'))]
        assert all(sha(ROOT/row['source']) == sha(ROOT/row['preserved']) == row['sha256'] for row in protected)
        proof['protected_unchanged'] = len(protected)
        proof['script_sha256'] = sha(Path(__file__))
        proof.update(accepted=True, completed=True)
    except Exception:
        proof['failure'] = traceback.format_exc()
    receipt.write_text(json.dumps(proof, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({key: proof.get(key) for key in ['accepted', 'completed', 'protected_unchanged', 'failure']} |
                     dict(files=len(proof['files'])), ensure_ascii=False), flush=True)
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
