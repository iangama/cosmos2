"""Select the tested lab build after preserving the existing product and owner state."""
import argparse
import json
import os
from pathlib import Path
from importlib.machinery import SourceFileLoader
import shutil
import tempfile
import traceback
import urllib.request

import psutil
from ordinary_native_input_v11 import NativeInput


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/local-working-product.json'
ENTRY = SourceFileLoader('guidance_entry', str(ROOT / 'scripts/open-working-cosmos2-v20.py')).load_module()
previous = SourceFileLoader('previous_switch', str(ROOT / 'scripts/select-laboratory-scroll.py')).load_module()
read, sha, atomic_write = previous.read, previous.sha, previous.atomic_write
idle = SourceFileLoader('idle_check', str(ROOT / 'scripts/preserve-working-stars-layer-session-v1.py')).load_module().idle
RELEASES = {
    '0.33.2': (17, 'guidance', 'Leitura de diferenças por corpo e época de referências magnéticas.', [
        'creative-laboratory-delivery-20261210a', 'creative-laboratory-ui-20261210guidanceb', 'laboratory-guidance-20261210b',
    ]),
    '0.33.3': (18, 'clock', 'Cópia compatível com relógio independente e diferenças por corpo à vista.', [
        'native-laboratory-guidance-20261210b', 'creative-laboratory-ui-20261210clocka', 'laboratory-independent-clock-20261210a',
    ]),
    '0.34.0': (19, 'events', 'Agenda de mudanças de massa e impulsos em segundos do experimento.', [
        'laboratory-clock-delivery-20261212a', 'laboratory-events-20261212c', 'creative-laboratory-ui-20261212eventsb',
    ]),
    '0.34.1': (20, 'overview', 'Leitura da agenda e enquadramento de Sol, Terra, Lua e Júpiter.', [
        'native-laboratory-events-20261212a', 'laboratory-overview-20261212a', 'creative-laboratory-ui-20261212overviewa',
    ]),
    '0.35.0': (21, 'empty', 'Cena vazia com retorno à anterior e busca entre até 128 ramos.', [
        'native-laboratory-overview-20261212b', 'laboratory-empty-20261212b', 'creative-laboratory-ui-20261212emptyb',
    ]),
    '0.36.0': (22, 'studies', 'Cópias independentes das forças, conversão de GM e comparação com o exemplo.', [
        'native-laboratory-empty-20261212c', 'laboratory-studies-20261212b', 'creative-laboratory-ui-20261212studiesb',
    ]),
    '0.36.1': (23, 'samples', 'Precisão das comparações e origem das massas nas cópias das forças.', [
        'native-laboratory-studies-20261212a', 'laboratory-samples-20261212a', 'creative-laboratory-ui-20261212samplesb',
    ]),
}


def product_manifest(schema, parent_folder, stage_folder, scope, proofs):
    version, predecessor, expected = ENTRY.LAB_RELEASES[schema]
    parent_file = parent_folder / 'build-manifest.json'
    parent = read(parent_file)
    stage = read(stage_folder / 'preparation.json')
    assert predecessor == parent['candidate'] and stage['changed'] == expected
    assert sha(parent_file) == stage['parent_sha256']
    admissions = dict(parent['admissions_sha256'])
    for name in proofs:
        path = ROOT / 'evidence' / (name + '.json')
        admitted = read(path)
        assert admitted['accepted'] and admitted['completed']
        for source, h in admitted.get('sources_sha256', {}).items():
            assert sha(ROOT / source) == h, source
        admissions[path.relative_to(ROOT).as_posix()] = sha(path)
    files = stage['files_sha256']
    backend = {n: files[n] for n in (*parent['backend_files_sha256'], 'app/laboratory_readings.py')}
    if schema >= 22:
        backend['app/force_studies.py'] = files['app/force_studies.py']
    return dict(schema=schema, candidate=version, parent_product=parent_folder.relative_to(ROOT).as_posix(),
                parent_manifest_sha256=sha(parent_file), files_sha256=files, changed_app_files=stage['changed'],
                backend_files_sha256=backend, admissions_sha256=admissions, promoted=False,
                native_user_flow_accepted=False, scope=scope)


def snapshots(path, destination):
    before = sha(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, destination)
    assert sha(path) == sha(destination) == before, path
    return before


def close_current(proof, parent):
    session = read(ROOT / 'output/session.json')
    engines = ENTRY.running()
    if not engines:
        return
    assert len(engines) == 1 and engines[0].pid == session['app'] and Path(session['serverScript']) == parent/'app/server.py'
    with urllib.request.urlopen('http://127.0.0.1:4700/api/state', timeout=10) as response:
        live = json.load(response)
    original = read(ROOT / 'evidence/native-creative-laboratory-20261210a.json')['owner_phase_after']
    assert live['mode'] == 'atlas' and all(live['physics'].get(k) == v for k,v in original.items()), 'A cena em uso mudou desde o teste.'
    saved = read(parent / 'gravity-sessions/latest.json')
    assert saved['system_id'] == original['system_id'] and saved['revision'] == original['revision']
    assert sha(parent/'gravity-sessions'/saved['binary']) == saved['sha256']
    context = SourceFileLoader('saved_context', str(ROOT / 'scripts/preserve-creative-laboratory-session-v2.py')).load_module()
    proof['original_context'] = context.context()
    proof['closed_system'] = saved['system_id']
    processes = [psutil.Process(session[k]) for k in ('app','server','launcher')]
    window = NativeInput(session['app'])
    window.focus()
    window.key(115, alt=True)
    _, alive = psutil.wait_procs(processes, timeout=60)
    assert not alive, 'A janela ainda não confirmou o fechamento.'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    parser.add_argument('--candidate', choices=RELEASES, default='0.33.2')
    args = parser.parse_args()
    label = args.label
    assert label.isalnum() and os.name == 'nt'
    schema, feature, scope, gates = RELEASES[args.candidate]
    version, predecessor, _ = ENTRY.LAB_RELEASES[schema]
    parent = ROOT / ('output/original-flow-hotfix-product' + predecessor)
    target = ROOT / ('output/original-flow-hotfix-product' + version)
    stage = ROOT / ('output/creative-laboratory-' + feature + '-staging')
    backup = ROOT / 'output' / f'laboratory-{feature}-preservation-{label}'
    out = ROOT / 'evidence' / f'laboratory-{feature}-selection-{label}.json'
    assert not backup.exists() and not out.exists() and not target.exists()
    proof = dict(accepted=False, completed=False, candidate=version, protected={}, copied={}, entries={})
    touched = []
    try:
        assert ENTRY.selection()[1] == parent
        manifest = product_manifest(schema, parent, stage, scope, gates)
        choice = dict(schema=1, product=target.relative_to(ROOT).as_posix(), runtime='.runtime-is4-stream',
                      candidate=version, scope=scope)
        with tempfile.TemporaryDirectory(dir=target.parent) as working:
            ready = Path(working)/'product'
            for part in ('app','data'):
                shutil.copytree(stage/part, ready/part, ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
            assert all(sha(ready/n)==h for n,h in manifest['files_sha256'].items())
            (ready/'build-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
            close_current(proof, parent)
            proof['idle_before'] = idle()
            saved = read(parent / 'gravity-sessions/latest.json')
            assert sha(parent / 'gravity-sessions' / saved['binary']) == saved['sha256']
            proof['saved_system'] = saved['system_id']
            backup.mkdir()
            files = [ROOT/n for n in (*previous.ENTRIES, 'config/window.json','output/session.json','.runtime-is4-stream/cosmos2.cfg')] + [CONFIG]
            files += [p for p in (ROOT/'user').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
            for p in files:
                n = p.relative_to(ROOT).as_posix()
                proof['protected'][n] = snapshots(p, backup/n)
            for child in parent.iterdir():
                if child.name in ('app','data','build-manifest.json','__pycache__'):
                    continue
                for p in ([child] if child.is_file() else child.rglob('*')):
                    if not p.is_file() or '__pycache__' in p.parts:
                        continue
                    n = p.relative_to(ROOT).as_posix()
                    h = snapshots(p, backup/n)
                    rel = p.relative_to(parent)
                    assert snapshots(backup/n,ready/rel) == h
                    proof['protected'][n] = h
                    proof['copied'][rel.as_posix()] = h
            assert all(sha(ROOT/n)==h for n,h in proof['protected'].items()) and idle()
            ready.rename(target)
            try:
                assert ENTRY.selection(choice)[1] == target
                assert idle()
            except Exception:
                target.rename(backup/'unselected-product')
                raise
        for n in previous.ENTRIES:
            path = ROOT/n
            data = (backup/n).read_bytes()
            if schema == 17:
                assert data.count(b'open-working-cosmos2-v19.py') == 1
                atomic_write(path, data.replace(b'open-working-cosmos2-v19.py', b'open-working-cosmos2-v20.py'))
                touched.append(path)
            assert path.read_bytes().count(b'open-working-cosmos2-v20.py') == 1
            proof['entries'][n] = sha(path)
        assert sha(CONFIG) == proof['protected'][CONFIG.relative_to(ROOT).as_posix()] and idle()
        atomic_write(CONFIG, (json.dumps(choice, ensure_ascii=False, indent=2)+'\n').encode())
        touched.append(CONFIG)
        assert ENTRY.selection()[1] == target
        proof['manifest_sha256'] = sha(target / 'build-manifest.json')
        proof.update(accepted=True, completed=True)
    except Exception:
        proof['failure'] = traceback.format_exc()
        for p in reversed(touched):
            atomic_write(p, (backup/p.relative_to(ROOT)).read_bytes())
    out.write_text(json.dumps(proof, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ('accepted','failure')} | {'copied':len(proof['copied'])}, ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
