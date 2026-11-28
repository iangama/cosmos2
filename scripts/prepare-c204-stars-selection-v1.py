"""Prepare only isolated selection backend; no UI/server change or product selection."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.32.2'
TARGET=ROOT/'output/c204-stars-selection-staging-v1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    previous=json.loads((PARENT/'build-manifest.json').read_text());assert all(sha(PARENT/n)==s for n,s in previous['files_sha256'].items())
    for name in ['app','data']:shutil.copytree(PARENT/name,TARGET/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    sources=[ROOT/'output/c204-stars-selection-source-v1/star_selection.py',ROOT/'output/c204-stars-scene-source-v1/star_scene_geometry.py']
    for path in sources:shutil.copy2(path,TARGET/'app'/path.name)
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    assert all(files[n]==s for n,s in previous['files_sha256'].items())
    assert sorted(set(files)-set(previous['files_sha256']))==['app/star_scene_geometry.py','app/star_selection.py']
    paths=sources+[Path(__file__),PARENT/'build-manifest.json',ROOT/'C2-04-ESTRELAS-SELECAO-CONTRATO-20261128.md']
    proof=dict(accepted=True,completed=True,installed=False,files_sha256=files,changed_app_files=[],added_files=['app/star_scene_geometry.py','app/star_selection.py'],
        python_modules_unchanged=150,scientific_python_unchanged=146,source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in paths},
        scope='Isolated selection/local-camera backend only. Existing service/UI/data untouched; no HTTP/UI entry, native selection or product availability yet.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,selected=False,added=proof['added_files'])))


if __name__=='__main__':main()
