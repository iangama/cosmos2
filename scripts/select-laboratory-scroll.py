"""Preserve the user's laboratory and select the isolated, tested panel correction."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import hashlib
import json
import os
import shutil
import tempfile
import traceback
import urllib.request
import uuid

import psutil
from ordinary_native_input_v11 import NativeInput


ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'output/original-flow-hotfix-product0.33.0'
TARGET = ROOT / 'output/original-flow-hotfix-product0.33.1'
STAGE = ROOT / 'output/creative-laboratory-scroll-staging'
BACKUP = ROOT / 'output/laboratory-scroll-preservation-20261204a'
REPORT = ROOT / 'evidence/laboratory-scroll-switch-20261204a.json'
ENTRIES = ('Iniciar-Cosmos2.cmd', 'Abrir-Planetas.cmd', 'Abrir-Planetas-e-Luas.cmd')
CONFIG = 'config/local-working-product.json'


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def atomic_write(path, data):
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        temp.write_bytes(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def preserve(path):
    saved = BACKUP / path.relative_to(ROOT)
    saved.parent.mkdir(exist_ok=True, parents=True)
    before = sha(path)
    shutil.copy2(path, saved)
    assert sha(path) == sha(saved) == before, path
    return before


def freeze():
    previous = read(PARENT / 'build-manifest.json')
    stage = read(STAGE / 'preparation.json')
    gate = ROOT / 'evidence/creative-laboratory-ui-20261204scrolla.json'
    tested = read(gate)
    assert tested['accepted'] and tested['completed']
    assert stage['parent_sha256'] == sha(PARENT / 'build-manifest.json')
    css = 'app/ui/laboratory.css'
    assert tested['sources_sha256'][(STAGE / css).relative_to(ROOT).as_posix()] == stage['files_sha256'][css]
    assert set(stage['files_sha256']) == set(previous['files_sha256'])
    assert [k for k, v in previous['files_sha256'].items() if stage['files_sha256'][k] != v] == [css]
    manifest = dict(schema=16, candidate='0.33.1', parent_product=PARENT.relative_to(ROOT).as_posix(),
                    parent_manifest_sha256=stage['parent_sha256'], files_sha256=stage['files_sha256'],
                    changed_app_files=[css], backend_files_sha256=previous['backend_files_sha256'],
                    admissions_sha256=previous['admissions_sha256'] | {gate.relative_to(ROOT).as_posix(): sha(gate)},
                    promoted=False, native_user_flow_accepted=False,
                    scope='Large-scale workspace scrolling for the existing laboratory and its frozen references.')
    with tempfile.TemporaryDirectory(dir=TARGET.parent) as work:
        prepared = Path(work) / 'product'
        for folder in ('app', 'data'):
            shutil.copytree(STAGE / folder, prepared / folder, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        assert all(sha(prepared / n) == h for n, h in manifest['files_sha256'].items())
        (prepared / 'build-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
        prepared.rename(TARGET)


def main():
    assert os.name == 'nt' and not REPORT.exists() and not TARGET.exists() and not BACKUP.exists()
    BACKUP.mkdir()
    proof = dict(accepted=False, completed=False, protected={}, copied={}, entries={})
    touched = []
    try:
        assert read(ROOT / CONFIG)['candidate'] == '0.33.0'
        freeze()
        selection = dict(schema=1, product=TARGET.relative_to(ROOT).as_posix(), runtime='.runtime-is4-stream',
                         candidate='0.33.1', scope='Laboratório com área de rolagem unificada na escala ampliada.')
        entry = SourceFileLoader('laboratory_scroll_entry', str(ROOT / 'scripts/open-working-cosmos2-v19.py')).load_module()
        assert entry.selection(selection)[1] == TARGET
        recent = read(ROOT / 'evidence/laboratory-reference-journey-20261204a.json')
        session = read(ROOT / 'output/session.json')
        assert session['started'] == recent['session_started'] and Path(session['serverScript']) == PARENT / 'app/server.py'
        for n, h in recent['protected_sha256'].items():
            assert sha(ROOT / n) == h, n
        processes = entry.legacy.running()
        if processes:
            assert len(processes) == 1 and processes[0].pid == session['app']
            with urllib.request.urlopen('http://127.0.0.1:4700/api/state', timeout=10) as response:
                live = json.load(response)
            original = read(ROOT / 'evidence/creative-laboratory-session-preservation-20261203b.json')['physical_before']
            assert live['mode'] == 'atlas' and all(live['physics'].get(k) == v for k, v in original.items()), 'A fase em uso mudou.'
            saved = read(PARENT / 'gravity-sessions/latest.json')
            assert live['physics']['system_id'] == saved['system_id'] and live['physics']['revision'] == saved['revision']
            old = SourceFileLoader('laboratory_context', str(ROOT / 'scripts/preserve-creative-laboratory-session-v2.py')).load_module()
            proof['context_before_close'] = old.context()
            proof['closed_saved_system'] = saved['system_id']
            owned = [psutil.Process(session[k]) for k in ('app', 'server', 'launcher')]
            NativeInput(session['app']).key(115, alt=True)
            _, alive = psutil.wait_procs(owned, timeout=60)
            assert not alive, 'A sessão não confirmou o encerramento normal.'
        idle = SourceFileLoader('working_idle', str(ROOT / 'scripts/preserve-working-stars-layer-session-v1.py')).load_module().idle
        proof['idle_before'] = idle()
        for n in (*ENTRIES, CONFIG, 'config/window.json', 'output/session.json', '.runtime-is4-stream/cosmos2.cfg'):
            proof['protected'][n] = preserve(ROOT / n)
        for path in (ROOT / 'user').rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                proof['protected'][path.relative_to(ROOT).as_posix()] = preserve(path)
        for item in PARENT.iterdir():
            if item.name in ('app', 'data', 'build-manifest.json', '__pycache__'):
                continue
            for path in ([item] if item.is_file() else item.rglob('*')):
                if not path.is_file() or '__pycache__' in path.parts:
                    continue
                n = path.relative_to(ROOT).as_posix()
                proof['protected'][n] = preserve(path)
                dest = TARGET / path.relative_to(PARENT)
                dest.parent.mkdir(exist_ok=True, parents=True)
                shutil.copy2(BACKUP / n, dest)
                assert sha(dest) == proof['protected'][n]
                proof['copied'][dest.relative_to(ROOT).as_posix()] = proof['protected'][n]
        for n, h in recent['protected_sha256'].items():
            assert sha(ROOT / n) == h
        assert idle()
        for n in ENTRIES:
            previous = (BACKUP / n).read_bytes()
            assert previous.count(b'open-working-cosmos2-v18.py') == 1
            atomic_write(ROOT / n, previous.replace(b'open-working-cosmos2-v18.py', b'open-working-cosmos2-v19.py'))
            touched.append(n)
            proof['entries'][n] = sha(ROOT / n)
        atomic_write(ROOT / CONFIG, (json.dumps(selection, ensure_ascii=False, indent=2) + '\n').encode())
        touched.append(CONFIG)
        assert entry.selection()[1] == TARGET
        proof.update(accepted=True, completed=True)
    except Exception:
        proof['failure'] = traceback.format_exc()
        for n in reversed(touched):
            atomic_write(ROOT / n, (BACKUP / n).read_bytes())
    REPORT.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: proof.get(k) for k in ('accepted', 'failure')} | {'copied': len(proof['copied'])}), flush=True)
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
