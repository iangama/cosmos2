"""One owner entry point: preserve live sessions and open the selected local product."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import traceback

import psutil
from ordinary_native_input_v9 import NativeInput

ROOT = Path(__file__).resolve().parents[1]


def selection(choice=None):
    value = json.loads((ROOT / 'config/local-working-product.json').read_text(encoding='utf8')) if choice is None else dict(choice)
    assert value['schema'] == 1
    product = (ROOT / value['product']).resolve()
    runtime = (ROOT / value['runtime']).resolve()
    assert product.is_relative_to(ROOT / 'output') and runtime.parent == ROOT and runtime.name.startswith('.runtime')
    manifest = json.loads((product / 'build-manifest.json').read_text(encoding='utf8'))
    assert manifest['candidate'] == value['candidate']
    if manifest['schema']==1:
        assert manifest['scientific_python_unchanged']==137
    elif manifest['schema']==2:
        assert manifest['schema']==2
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        old={n:seal for n,seal in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
        changed=[n for n,seal in old.items() if manifest['files_sha256'][n]!=seal]
        assert len(old)==manifest['inherited_scientific_python']==140
        assert sorted(changed)==sorted(manifest['changed_scientific_python'])==['app/forces.py','app/science_contracts.py']
        assert len(old)-len(changed)==manifest['scientific_python_unchanged']==138
        for n,seal in manifest['accepted_backend_sha256'].items():
            assert manifest['files_sha256']['app/'+n]==seal
    elif manifest['schema']==3:
        assert manifest['schema']==3
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        old={n:seal for n,seal in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
        changed=[n for n,seal in old.items() if manifest['files_sha256'][n]!=seal]
        assert len(old)==manifest['inherited_scientific_python']==143
        assert sorted(changed)==sorted(manifest['changed_scientific_python'])==['app/forces.py','app/science_contracts.py']
        assert len(old)-len(changed)==manifest['scientific_python_unchanged']==141
        for name,seal in manifest['backend_files_sha256'].items():assert manifest['files_sha256'][name]==seal
    elif manifest['schema']==4:
        assert manifest['candidate']=='0.30.0'
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['candidate']=='0.29.0'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        old={n:s for n,s in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
        changed=sorted(n for n,s in old.items() if manifest['files_sha256'][n]!=s)
        assert len(old)==manifest['inherited_scientific_python']==145
        assert changed==sorted(manifest['changed_scientific_python'])==['app/science_contracts.py','app/timelike_force_adapter.py']
        assert manifest['scientific_python_unchanged']==143
        assert sorted(set(manifest['files_sha256'])-set(previous['files_sha256']))==['app/orbit_maps.py','app/ui/orbit-map-view.css','app/ui/orbit-map-view.js']
        for name,seal in manifest['backend_files_sha256'].items():assert manifest['files_sha256'][name]==seal
    elif manifest['schema']==5:
        assert manifest['schema']==5 and manifest['candidate']=='0.30.1'
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['schema']==4 and previous['candidate']=='0.30.0'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        assert set(previous['files_sha256'])==set(manifest['files_sha256'])
        changed=[n for n,s in previous['files_sha256'].items() if manifest['files_sha256'][n]!=s]
        assert changed==manifest['changed_app_files']==['app/ui/forces.js']
        scientific=sum(n.endswith('.py') and n not in ['app/server.py','app/artifacts.py'] for n in previous['files_sha256'])
        assert scientific==manifest['inherited_scientific_python']==manifest['scientific_python_unchanged']==146
        assert manifest['backend_files_sha256']==previous['backend_files_sha256']
    elif manifest['schema']==6:
        assert manifest['schema']==6 and manifest['candidate']=='0.31.0'
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['schema']==5 and previous['candidate']=='0.30.1'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        changed=sorted(n for n,value in previous['files_sha256'].items() if manifest['files_sha256'][n]!=value)
        assert changed==manifest['changed_app_files']==['app/server.py','app/ui/content.html','app/ui/content.js']
        old={n:value for n,value in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
        assert len(old)==manifest['inherited_scientific_python']==manifest['scientific_python_unchanged']==146
        assert all(manifest['files_sha256'][n]==value for n,value in old.items())
        assert sorted(set(manifest['files_sha256'])-set(previous['files_sha256']))==manifest['added_files']==[
            'app/star_browser.py','app/star_catalogue.py','app/star_http.py','app/ui/star-content-entry.js',
            'app/ui/stars.css','app/ui/stars.html','app/ui/stars.js',
            'data/stars-gaia-dr3/catalogue.sqlite3','data/stars-gaia-dr3/index.json']
        for name,seal in manifest['backend_files_sha256'].items():assert manifest['files_sha256'][name]==seal
        for name,seal in manifest['admissions_sha256'].items():
            path=(ROOT/name).resolve();assert path.is_relative_to(ROOT/'evidence')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==seal
            admitted=json.loads(path.read_text(encoding='utf8'));assert admitted['accepted'] and admitted['completed']
    elif manifest['schema']==7:
        assert manifest['schema']==7 and manifest['candidate']=='0.31.1'
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['schema']==6 and previous['candidate']=='0.31.0'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        changed=sorted(n for n,seal in previous['files_sha256'].items() if manifest['files_sha256'][n]!=seal)
        assert changed==manifest['changed_app_files']==['app/ui/content.html','app/ui/content.js']
        assert sorted(set(manifest['files_sha256'])-set(previous['files_sha256']))==manifest['added_files']==['app/ui/content-package-coverage.js']
        modules={n:seal for n,seal in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
        assert len(modules)==manifest['inherited_python_modules']==manifest['python_modules_unchanged']==149
        assert manifest['inherited_scientific_python']==manifest['scientific_python_unchanged']==146
        assert all(manifest['files_sha256'][n]==seal for n,seal in modules.items())
        assert manifest['backend_files_sha256']==previous['backend_files_sha256']
        for name,seal in manifest['admissions_sha256'].items():
            path=(ROOT/name).resolve();assert path.is_relative_to(ROOT/'evidence')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==seal
            admitted=json.loads(path.read_text(encoding='utf8'));assert admitted['accepted'] and admitted['completed']
    elif manifest['schema']==8:
        assert manifest['schema']==8 and manifest['candidate']=='0.32.0'
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['schema']==7 and previous['candidate']=='0.31.1'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        changed=sorted(n for n,seal in previous['files_sha256'].items() if manifest['files_sha256'][n]!=seal)
        assert changed==manifest['changed_app_files']==['app/server.py','app/ui/index.html','app/ui/stars.html']
        assert sorted(set(manifest['files_sha256'])-set(previous['files_sha256']))==manifest['added_files']==[
            'app/star_layer.py','app/ui/star-layer-entry.js','app/ui/star-layer.css','app/ui/star-layer.js',
            'data/stars-gaia-scene/gaia-fixed.asset','data/stars-gaia-scene/scene.json','data/stars-gaia-scene/stars.csv']
        modules={n:seal for n,seal in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
        assert len(modules)==manifest['inherited_python_modules']==manifest['python_modules_unchanged']==149
        assert manifest['inherited_scientific_python']==manifest['scientific_python_unchanged']==146
        assert all(manifest['files_sha256'][n]==seal for n,seal in modules.items())
        assert manifest['backend_files_sha256']==previous['backend_files_sha256']
        for name,seal in manifest['admissions_sha256'].items():
            path=(ROOT/name).resolve();assert path.is_relative_to(ROOT/'evidence')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==seal
            admitted=json.loads(path.read_text(encoding='utf8'));assert admitted['accepted'] and admitted['completed']
    elif manifest['schema']==9:
        assert manifest['schema']==9 and manifest['candidate']=='0.32.1'
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['schema']==8 and previous['candidate']=='0.32.0'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        assert set(previous['files_sha256'])==set(manifest['files_sha256'])
        changed=sorted(n for n,seal in previous['files_sha256'].items() if manifest['files_sha256'][n]!=seal)
        assert changed==manifest['changed_app_files']==['app/star_layer.py'] and manifest['added_files']==[]
        modules={n:seal for n,seal in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
        assert len(modules)==manifest['inherited_python_modules']==150
        assert sum(manifest['files_sha256'][n]==seal for n,seal in modules.items())==manifest['python_modules_unchanged']==149
        assert manifest['scientific_python_unchanged']==manifest['inherited_scientific_python']==146
        assert manifest['backend_files_sha256']==previous['backend_files_sha256']
        for name,seal in manifest['admissions_sha256'].items():
            path=(ROOT/name).resolve();assert path.is_relative_to(ROOT/'evidence')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==seal
            admitted=json.loads(path.read_text(encoding='utf8'));assert admitted['accepted'] and admitted['completed']
    elif manifest['schema']==10:
        assert manifest['schema']==10 and manifest['candidate']=='0.32.2'
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['schema']==9 and previous['candidate']=='0.32.1'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        assert set(previous['files_sha256'])==set(manifest['files_sha256'])
        changed=sorted(n for n,seal in previous['files_sha256'].items() if manifest['files_sha256'][n]!=seal)
        assert changed==manifest['changed_app_files']==['app/ui/star-layer.js'] and manifest['added_files']==[]
        modules={n:seal for n,seal in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
        assert len(modules)==manifest['inherited_python_modules']==manifest['python_modules_unchanged']==150
        assert all(manifest['files_sha256'][n]==seal for n,seal in modules.items())
        assert manifest['scientific_python_unchanged']==manifest['inherited_scientific_python']==146
        assert manifest['backend_files_sha256']==previous['backend_files_sha256']
        for name,seal in manifest['admissions_sha256'].items():
            path=(ROOT/name).resolve();assert path.is_relative_to(ROOT/'evidence')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==seal
            admitted=json.loads(path.read_text(encoding='utf8'));assert admitted['accepted'] and admitted['completed']
    elif manifest['schema']==11:
        assert manifest['schema']==11 and manifest['candidate']=='0.32.3'
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['schema']==10 and previous['candidate']=='0.32.2'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        assert set(previous['files_sha256'])==set(manifest['files_sha256'])
        changed=sorted(n for n,seal in previous['files_sha256'].items() if manifest['files_sha256'][n]!=seal)
        assert changed==manifest['changed_app_files']==['app/ui/star-layer.css'] and manifest['added_files']==[]
        modules={n:seal for n,seal in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
        assert len(modules)==manifest['inherited_python_modules']==manifest['python_modules_unchanged']==150
        assert all(manifest['files_sha256'][n]==seal for n,seal in modules.items())
        assert manifest['scientific_python_unchanged']==manifest['inherited_scientific_python']==146
        assert manifest['backend_files_sha256']==previous['backend_files_sha256']
        for name,seal in manifest['admissions_sha256'].items():
            path=(ROOT/name).resolve();assert path.is_relative_to(ROOT/'evidence')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==seal
            admitted=json.loads(path.read_text(encoding='utf8'));assert admitted['accepted'] and admitted['completed']
    elif manifest['schema']==12:
        assert manifest['schema']==12 and manifest['candidate']=='0.32.4'
        assert value.get('browserRasterization')=='software'
        assert manifest['browser_rasterization']=='software' and manifest['chromium_flags']==['--disable-gpu-rasterization']
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['schema']==10 and previous['candidate']=='0.32.2'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        assert manifest['files_sha256']==previous['files_sha256'] and manifest['changed_app_files']==[] and manifest['added_files']==[]
        assert manifest['inherited_python_modules']==manifest['python_modules_unchanged']==150
        assert manifest['inherited_scientific_python']==manifest['scientific_python_unchanged']==146
        assert manifest['backend_files_sha256']==previous['backend_files_sha256']
        for name,seal in manifest['admissions_sha256'].items():
            path=(ROOT/name).resolve();assert path.is_relative_to(ROOT/'evidence')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==seal
            admitted=json.loads(path.read_text(encoding='utf8'));assert admitted['accepted'] and admitted['completed']
    else:
        assert manifest['schema']==13 and manifest['candidate']=='0.32.5'
        assert value.get('browserGraphics')=='software'
        assert manifest['browser_graphics']=='software' and manifest['chromium_flags']==['--disable-gpu']
        parent=ROOT/manifest['parent_product'];previous=json.loads((parent/'build-manifest.json').read_text(encoding='utf8'))
        assert previous['schema']==10 and previous['candidate']=='0.32.2'
        assert hashlib.sha256((parent/'build-manifest.json').read_bytes()).hexdigest()==manifest['parent_manifest_sha256']
        assert manifest['files_sha256']==previous['files_sha256'] and manifest['changed_app_files']==[] and manifest['added_files']==[]
        assert manifest['inherited_python_modules']==manifest['python_modules_unchanged']==150
        assert manifest['inherited_scientific_python']==manifest['scientific_python_unchanged']==146
        assert manifest['backend_files_sha256']==previous['backend_files_sha256']
        for name,seal in manifest['admissions_sha256'].items():
            path=(ROOT/name).resolve();assert path.is_relative_to(ROOT/'evidence')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==seal
            admitted=json.loads(path.read_text(encoding='utf8'));assert admitted['accepted'] and admitted['completed']
    for name, digest in manifest['files_sha256'].items():
        path = (product / name).resolve()
        assert path.is_relative_to(product) and hashlib.sha256(path.read_bytes()).hexdigest() == digest, 'A versão local foi alterada: ' + name
    assert (runtime / 'bin/OpenSpace.exe').is_file()
    return value, product, runtime


def running():
    result = []
    for p in psutil.process_iter(['pid', 'name', 'exe']):
        try:
            if (p.info['name'] or '').lower() == 'openspace.exe' and Path(p.info['exe']).is_relative_to(ROOT):
                result.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied, TypeError):
            pass
    return result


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
        process = subprocess.Popen([sys.executable, '-u', '-Xutf8', str(ROOT / 'scripts/launch-working-cosmos2-v16.py'), '--record', str(folder)],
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
