"""Freeze0322 bytes as0324 for a browser CPU-rasterization-only trial; no selection."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.32.2'
TARGET=ROOT/'output/original-flow-hotfix-product0.32.5'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    gate=ROOT/'evidence/cef-renderer-observation-20261203a.json'
    observation=json.loads(gate.read_text());assert observation['accepted'] and observation['features']['rasterization']=='enabled'
    previous=json.loads((PARENT/'build-manifest.json').read_text())
    assert all(sha(PARENT/n)==s for n,s in previous['files_sha256'].items())
    for name in ['app','data']:shutil.copytree(PARENT/name,TARGET/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    assert files==previous['files_sha256']
    modules={n:s for n,s in files.items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']};assert len(modules)==150
    manifest=dict(schema=13,candidate='0.32.5',promoted=False,native_user_flow_accepted=False,
        parent_product=PARENT.relative_to(ROOT).as_posix(),parent_manifest_sha256=sha(PARENT/'build-manifest.json'),
        files_sha256=files,changed_app_files=[],added_files=[],inherited_python_modules=150,python_modules_unchanged=150,
        inherited_scientific_python=146,scientific_python_unchanged=146,backend_files_sha256=previous['backend_files_sha256'],
        admissions_sha256=previous['admissions_sha256']|{gate.relative_to(ROOT).as_posix():sha(gate)},
        browser_graphics='software',chromium_flags=['--disable-gpu'],preparation_script_sha256=sha(Path(__file__)),
        scope='App/data are byte-identical to0322. Trial disables GPU acceleration inside Chromium, covering compositor and rasterization; scientific3D code and configuration unchanged. Native flag confirmation and visual acceptance pending; no prior performance inheritance.')
    (TARGET/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,candidate='0.32.5',selected=False,changed_app_files=[])))


if __name__=='__main__':main()
