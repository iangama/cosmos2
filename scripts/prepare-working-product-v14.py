"""Freeze the focused data-page coverage correction as0.31.1; Gaia science/backend/UI unchanged."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.31.0'
SOURCE=ROOT/'output/c204-stars-ui-staging-v2'
TARGET=ROOT/'output/original-flow-hotfix-product0.31.1'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    admission_path=ROOT/'evidence/c204-stars-content-ui-20261127a.json';gate=json.loads(admission_path.read_text())
    assert gate['accepted'] and gate['completed'] and all(sha(ROOT/n)==s for n,s in gate['source_sha256'].items())
    previous=json.loads((PARENT/'build-manifest.json').read_text());prepared=json.loads((SOURCE/'preparation.json').read_text())
    assert all(sha(PARENT/n)==s for n,s in previous['files_sha256'].items())
    for folder in ['app','data']:shutil.copytree(SOURCE/folder,TARGET/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    assert files==prepared['files_sha256']
    changed=sorted(n for n,s in previous['files_sha256'].items() if files[n]!=s)
    added=sorted(set(files)-set(previous['files_sha256']))
    assert changed==['app/ui/content.html','app/ui/content.js'] and added==['app/ui/content-package-coverage.js']
    modules=[n for n in previous['files_sha256'] if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']]
    assert len(modules)==149 and all(files[n]==previous['files_sha256'][n] for n in modules)
    manifest=dict(schema=7,candidate='0.31.1',promoted=False,native_user_flow_accepted=False,
        parent_product=PARENT.relative_to(ROOT).as_posix(),parent_manifest_sha256=sha(PARENT/'build-manifest.json'),
        files_sha256=files,inherited_scientific_python=146,scientific_python_unchanged=146,
        inherited_python_modules=149,python_modules_unchanged=149,
        changed_app_files=changed,added_files=added,backend_files_sha256=previous['backend_files_sha256'],
        admissions_sha256=previous['admissions_sha256']|{admission_path.relative_to(ROOT).as_posix():sha(admission_path)},
        preparation_sha256=sha(SOURCE/'preparation.json'),preparation_script_sha256=sha(Path(__file__)),
        scope='Focused package coverage and data-page return correction only; Gaia UI/backend unchanged. Native correction and150% catalogue journey pending, no milestone promotion.')
    (TARGET/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,candidate='0.31.1',changed=changed,added=added,python_modules_unchanged=149,selected=False)))


if __name__=='__main__':main()
