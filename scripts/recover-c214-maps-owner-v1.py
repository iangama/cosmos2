"""Return through the real header after a refused map profile; retain its refusal."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import hashlib
import json
import time
import traceback

import psutil

from cef_page_v2 import Page
from ordinary_native_input_v9 import NativeInput

ROOT = Path(__file__).resolve().parents[1]
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
h = SourceFileLoader('maps_recovery_native', str(ROOT/'scripts/benchmark-body-points-native.py')).load_module()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    parser.add_argument('--profile-label', required=True)
    args = parser.parse_args()
    for label in [args.label, args.profile_label]:
        assert label and len(label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in label)
    out = ROOT/f'evidence/c214-maps-owner-recovery-{args.label}.json'
    folder = ROOT/f'output/c214-maps-owner-recovery-{args.label}'
    assert not out.exists() and not folder.exists()
    folder.mkdir()
    profile_path = ROOT/f'evidence/c214-maps-profile-{args.profile_label}.json'
    profile = json.loads(profile_path.read_text())
    proof = dict(accepted=False, completed=False, actions=[], scope=(
        'Recovery only by the original native header. The separate map profile remains refused; '
        'phase, navigation, favorites and all sealed sources/protected files must match its pre-profile baseline.'))
    window = None
    try:
        assert profile['completed'] is False
        session = json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
        assert session == profile['session']
        status = json.loads((ROOT/f'output/c214-maps-profile-{args.profile_label}/collector-status.json').read_text())
        assert not psutil.pid_exists(status['collector_pid']), 'Collector still running.'
        with Page() as page:
            page.evaluate('if(window.__c214Profile)window.__c214Profile.enabled=false;document.body.inert=false;animating=false')
            window = NativeInput(session['app'], page)
            # Let CEF observe SW_RESTORE before locating the ordinary header control.
            time.sleep(.5)
            page.wait_for_function('innerWidth==='+str(window.bounds()[2])+'&&innerHeight==='+str(window.bounds()[3]), timeout=10000)
            proof['window_before_return'] = dict(client=list(window.bounds()[2:]), cef=page.evaluate('({width:innerWidth,height:innerHeight,url:location.href})'))
            if page.evaluate('location.pathname') != '/':
                window.click('a.back')
            page.wait_for_function('location.pathname==="/"&&typeof appState!=="undefined"&&appState.mode==="atlas"&&!pending', timeout=30000)
            before = profile['owner_phase_before']
            phase = h.get('/api/state')['physics']
            proof['phase_preserved'] = {key: phase.get(key) for key in before} == before
            assert proof['phase_preserved']
            previous, current = profile['owner_navigation_before'], h.get('/api/navigation/state')
            assert all(previous[key] == current[key] for key in ['et', 'target', 'paused', 'rate'])
            for key, value in previous['navigation'].items():
                assert all(abs(a-b) <= 1e-12 for a, b in zip(value, current['navigation'][key], strict=True)) if key == 'Up' else value == current['navigation'][key], key
            proof['navigation_preserved'] = True
            assert h.get('/api/navigation/favorites')['views'] == profile['owner_favorites_before']
            proof['favorites_preserved'] = True
            assert all(sha(ROOT/name) == digest for name, digest in profile['source_sha256'].items())
            proof['sealed_files_preserved'] = len(profile['source_sha256'])
            proof['capture'] = window.capture(folder/'restored-owner-atlas.png')
            proof['capture']['sha256'] = sha(folder/'restored-owner-atlas.png')
        proof.update(accepted=True, completed=True)
    except Exception:
        proof['failure'] = traceback.format_exc()
    finally:
        if window is not None:
            proof['actions'] = window.actions
        proof['source_sha256'] = {path.relative_to(ROOT).as_posix(): sha(path) for path in [Path(__file__), profile_path]}
        out.write_text(json.dumps(proof, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({key: proof.get(key) for key in ['accepted', 'completed', 'phase_preserved', 'navigation_preserved', 'failure']}, ensure_ascii=False), flush=True)
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
