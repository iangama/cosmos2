"""Freeze the isolated Gaia data consultation as local product0.31.0, still unselected."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.30.1'
SOURCE=ROOT/'output/c204-stars-ui-staging-v1'
TARGET=ROOT/'output/original-flow-hotfix-product0.31.0'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    previous=json.loads((PARENT/'build-manifest.json').read_text())
    prepared=json.loads((SOURCE/'preparation.json').read_text())
    admissions=[ROOT/('evidence/c204-stars-'+name+'-20261127a.json') for name in ['audit','browser','http','ui']]
    for path in admissions:
        gate=json.loads(path.read_text());assert gate['accepted'] and gate['completed']
        assert all(sha(ROOT/name)==value for name,value in gate['source_sha256'].items())
    assert all(sha(SOURCE/name)==value for name,value in prepared['files_sha256'].items())
    assert all(sha(PARENT/name)==value for name,value in previous['files_sha256'].items())
    for folder in ['app','data']:
        shutil.copytree(SOURCE/folder,TARGET/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data']
        for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    assert files==prepared['files_sha256']
    changed=sorted(name for name,value in previous['files_sha256'].items() if files[name]!=value)
    added=sorted(set(files)-set(previous['files_sha256']))
    assert changed==['app/server.py','app/ui/content.html','app/ui/content.js']
    science=[name for name in previous['files_sha256'] if name.endswith('.py') and name not in ['app/server.py','app/artifacts.py']]
    assert len(science)==146 and all(files[name]==previous['files_sha256'][name] for name in science)
    manifest=dict(schema=6,candidate='0.31.0',promoted=False,native_user_flow_accepted=False,
        parent_product=PARENT.relative_to(ROOT).as_posix(),parent_manifest_sha256=sha(PARENT/'build-manifest.json'),
        files_sha256=files,inherited_scientific_python=146,scientific_python_unchanged=146,
        changed_app_files=changed,added_files=added,backend_files_sha256=prepared['backend_files_sha256'],
        admissions_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in admissions},
        preparation_sha256=sha(SOURCE/'preparation.json'),preparation_script_sha256=sha(Path(__file__)),
        scope='Local GaiaDR3 data consultation candidate; inherited146scientific modules unchanged. Native owner journey still pending, no stellar3D exploration or milestone promotion.')
    (TARGET/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,candidate='0.31.0',changed=changed,added=added,scientific_python_unchanged=146,selected=False)))


if __name__=='__main__':main()
