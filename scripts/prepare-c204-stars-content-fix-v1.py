"""Correct the real content coverage schema failure exposed by native Gaia return; preserve the refused candidate."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.31.0'
TARGET=ROOT/'output/c204-stars-ui-staging-v2'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    refusal_path=ROOT/'evidence/native-working-stars-20261127a.json';refusal=json.loads(refusal_path.read_text())
    assert not refusal['accepted'] and 'renderPackage' in json.dumps(refusal['javascript_errors'])
    previous=json.loads((PARENT/'build-manifest.json').read_text())
    assert all(sha(PARENT/name)==value for name,value in previous['files_sha256'].items())
    for folder in ['app','data']:shutil.copytree(PARENT/folder,TARGET/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copy2(ROOT/'scripts/content-package-coverage-v1.js',TARGET/'app/ui/content-package-coverage.js')
    p=TARGET/'app/ui/content.html';text=p.read_text();before='<script src="content.js"></script>';assert text.count(before)==1
    p.write_text(text.replace(before,'<script src="content-package-coverage.js"></script>\n'+before),encoding='utf8')
    p=TARGET/'app/ui/content.js';text=p.read_text()
    start=text.index('  const c=p.coverage,coverage=');end=text.index('\n',start)
    assert 'c.N.join' in text[start:end]
    text=text[:start]+'  const coverage=packageCoverageText(p.coverage);'+text[end:];p.write_text(text,encoding='utf8')
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data']
        for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=sorted(name for name,value in previous['files_sha256'].items() if files[name]!=value)
    added=sorted(set(files)-set(previous['files_sha256']))
    assert changed==['app/ui/content.html','app/ui/content.js'] and added==['app/ui/content-package-coverage.js']
    proof=dict(accepted=True,completed=True,installed=False,native_user_flow_accepted=False,files_sha256=files,
        changed_app_files=changed,added_app_files=added,backend_files_sha256=previous['backend_files_sha256'],
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),PARENT/'build-manifest.json',refusal_path,
            ROOT/'scripts/content-package-coverage-v1.js',ROOT/'output/c204-stars-content-packages-20261127a.json']},
        scope='Content coverage text only; all Gaia UI, data and backend bytes unchanged. Actual package schema regression/return verification required; refusal retained.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,changed=changed,added=added,gaia_ui_backend_unchanged=True,selected=False)))


if __name__=='__main__':main()
