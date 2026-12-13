"""One owner entry point: preserve live sessions and open the selected local product."""
from pathlib import Path
from importlib.machinery import SourceFileLoader
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import traceback

import psutil
from ordinary_native_input_v11 import NativeInput

ROOT = Path(__file__).resolve().parents[1]


legacy = SourceFileLoader('cosmos2_previous_entry', str(ROOT / 'scripts/open-working-cosmos2-v19.py')).load_module()
running = legacy.running

LAB_RELEASES = {
    17: ('0.33.2', '0.33.1', [
        'app/laboratory_readings.py', 'app/server.py', 'app/ui/app.js', 'app/ui/branches.js',
        'app/ui/index.html', 'app/ui/is6-layers.js', 'app/ui/laboratory.js', 'app/ui/reference-panels.js',
    ]),
    18: ('0.33.3', '0.33.2', [
        'app/server.py', 'app/ui/branches.js', 'app/ui/index.html', 'app/ui/laboratory.css', 'app/ui/laboratory.js',
    ]),
    19: ('0.34.0', '0.33.3', [
        'app/experiment_composer.py', 'app/laboratory.py', 'app/session.py', 'app/ui/index.html',
        'app/ui/laboratory.css', 'app/ui/laboratory.js', 'app/worker.py',
    ]),
    20: ('0.34.1', '0.34.0', [
        'app/laboratory.py', 'app/ui/app.js', 'app/ui/index.html', 'app/ui/laboratory.css', 'app/ui/laboratory.js',
    ]),
    21: ('0.35.0', '0.34.1', [
        'app/branch_store.py', 'app/session.py', 'app/ui/branches.js', 'app/ui/index.html',
        'app/ui/laboratory.css', 'app/ui/laboratory.js',
    ]),
    22: ('0.36.0', '0.35.0', [
        'app/force_studies.py', 'app/server.py', 'app/ui/app.js', 'app/ui/force-studies.js',
        'app/ui/index.html', 'app/ui/laboratory.css', 'app/ui/laboratory.js',
    ]),
    23: ('0.36.1', '0.36.0', [
        'app/force_studies.py', 'app/ui/force-studies.js', 'app/ui/index.html', 'app/ui/laboratory.css',
    ]),
}
LAB_VERSIONS = {version for version, _, _ in LAB_RELEASES.values()} | {'0.33.0','0.33.1'}


def selection(choice=None):
    if choice is None:
        choice = json.loads((ROOT / 'config/local-working-product.json').read_text(encoding='utf8'))
    product = (ROOT / choice['product']).resolve()
    assert product.is_relative_to(ROOT / 'output')
    manifest = json.loads((product / 'build-manifest.json').read_text(encoding='utf8'))
    schema = manifest['schema']
    if schema not in LAB_RELEASES:
        return legacy.selection(choice)
    version, predecessor, expected = LAB_RELEASES[schema]
    assert choice['schema'] == 1 and manifest['candidate'] == choice['candidate'] == version
    assert product == ROOT / ('output/original-flow-hotfix-product' + version)
    assert choice['runtime'] == '.runtime-is4-stream'
    assert not any(choice.get(key) for key in ('browserRendering', 'browserGraphics', 'browserRasterization'))
    parent = ROOT / ('output/original-flow-hotfix-product' + predecessor)
    assert manifest['parent_product'] == parent.relative_to(ROOT).as_posix()
    parent_path = parent / 'build-manifest.json'
    assert hashlib.sha256(parent_path.read_bytes()).hexdigest() == manifest['parent_manifest_sha256']
    previous = json.loads(parent_path.read_text(encoding='utf8'))
    assert previous['candidate'] == predecessor and previous['schema'] == schema - 1
    files = manifest['files_sha256']
    inherited = previous['files_sha256']
    additions = {'app/laboratory_readings.py'}
    if schema >= 22:
        additions.update({'app/force_studies.py','app/ui/force-studies.js'})
    assert set(files) == set(inherited) | additions
    changed = sorted(name for name in files if files[name] != inherited.get(name))
    assert changed == manifest['changed_app_files'] == expected
    backend = set(previous['backend_files_sha256']) | {n for n in additions if n.endswith('.py')}
    assert manifest['backend_files_sha256'] == {n: files[n] for n in backend}
    assert manifest['admissions_sha256'].items() >= previous['admissions_sha256'].items()
    assert len(manifest['admissions_sha256']) > len(previous['admissions_sha256'])
    for name, value in manifest['admissions_sha256'].items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT / 'evidence') and hashlib.sha256(path.read_bytes()).hexdigest() == value
        admitted = json.loads(path.read_text(encoding='utf8'))
        assert admitted['accepted'] and admitted['completed']
    for name, value in files.items():
        path = (product / name).resolve()
        assert path.is_relative_to(product) and hashlib.sha256(path.read_bytes()).hexdigest() == value, name
    runtime = ROOT / choice['runtime']
    assert (runtime / 'bin/OpenSpace.exe').is_file()
    return choice, product, runtime


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    value, product, runtime = selection()
    if args.check:
        print(json.dumps(dict(valid=True, candidate=value['candidate'], product=str(product), runtime=str(runtime))))
        return 0
    engines = running()
    if engines:
        assert len(engines) == 1, 'Há mais de uma sessão do Cosmos2. Preserve-as antes de continuar.'
        NativeInput(engines[0].pid).focus()
        current = json.loads((ROOT / 'output/session.json').read_text(encoding='utf-8-sig'))
        if Path(current['serverScript']).resolve() != product / 'app/server.py':
            print('A sessão atual foi preservada e ativada. Salve e feche essa janela para abrir a versão local atual.', flush=True)
            return 0
        print('Cosmos2 já está aberto. Sua sessão foi mantida.', flush=True)
        return 0
    stamp = str(time.time_ns())
    folder = ROOT / 'output/local-product-launches' / stamp
    folder.mkdir(parents=True)
    started = time.time()
    with (folder / 'launcher.log').open('xb') as log, (folder / 'launcher-errors.log').open('xb') as error:
        process = subprocess.Popen([sys.executable, '-u', '-Xutf8', str(ROOT / 'scripts/launch-working-cosmos2-v20.py'), '--record', str(folder)],
                                   cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=error,
                                   creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    deadline = time.monotonic()+300
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError('Não foi possível abrir o Cosmos2. Consulte '+str(folder / 'launcher-errors.log'))
        try:
            current = json.loads((ROOT / 'output/session.json').read_text(encoding='utf-8-sig'))
            engine = psutil.Process(current['app'])
            ready = ROOT / 'output/bootstrap-ui.json'
            if (current.get('localWorkingProduct') and Path(current['serverScript']).resolve() == product / 'app/server.py'
                    and engine.create_time() >= started-1 and ready.stat().st_mtime >= engine.create_time()):
                NativeInput(engine.pid).focus()
                print('Cosmos2 aberto: planetas, luas, forças, malha e camadas.', flush=True)
                return 0
        except (OSError, ValueError, KeyError, psutil.NoSuchProcess):
            pass
        time.sleep(.1)
    raise TimeoutError('A janela não confirmou a inicialização. Consulte '+str(folder))


if __name__ == '__main__':
    try:
        code = main()
    except Exception:
        log = ROOT / 'output' / ('local-product-open-error-' + str(time.time_ns()) + '.log')
        log.write_text(traceback.format_exc(), encoding='utf8')
        print('Não foi possível abrir o Cosmos2. A sessão existente foi preservada. Registro: '+str(log), file=sys.stderr, flush=True)
        code = 1
    raise SystemExit(code)
