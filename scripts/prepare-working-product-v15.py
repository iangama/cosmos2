"""Freeze the tested explicit Gaia layer candidate, without selecting it."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.31.1'
SOURCE=ROOT/'output/c204-stars-layer-staging-v1'
TARGET=ROOT/'output/original-flow-hotfix-product0.32.0'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    gates=[ROOT/'evidence/c204-stars-layer-20261128a.json',ROOT/'evidence/c204-stars-layer-http-ui-20261128b.json']
    for path in gates:
        gate=json.loads(path.read_text());assert gate['accepted'] and gate['completed']
        assert all(sha(ROOT/n)==s for n,s in gate['source_sha256'].items())
    previous=json.loads((PARENT/'build-manifest.json').read_text());prepared=json.loads((SOURCE/'preparation.json').read_text())
    assert all(sha(PARENT/n)==s for n,s in previous['files_sha256'].items())
    assert all(sha(SOURCE/n)==s for n,s in prepared['files_sha256'].items())
    for name in ['app','data']:shutil.copytree(SOURCE/name,TARGET/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    assert files==prepared['files_sha256']
    manifest=dict(schema=8,candidate='0.32.0',promoted=False,native_user_flow_accepted=False,
        parent_product=PARENT.relative_to(ROOT).as_posix(),parent_manifest_sha256=sha(PARENT/'build-manifest.json'),
        files_sha256=files,changed_app_files=prepared['changed_app_files'],added_files=prepared['added_files'],
        inherited_python_modules=149,python_modules_unchanged=149,inherited_scientific_python=146,scientific_python_unchanged=146,
        backend_files_sha256=previous['backend_files_sha256'],
        admissions_sha256=previous['admissions_sha256']|{p.relative_to(ROOT).as_posix():sha(p) for p in gates},
        preparation_sha256=sha(SOURCE/'preparation.json'),preparation_script_sha256=sha(Path(__file__)),
        scope='Explicit recoverable fixed-epoch Gaia scene layer. Local native journey pending; no stellar selection/navigation, performance claim or milestone promotion.')
    (TARGET/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,candidate='0.32.0',selected=False,changed=manifest['changed_app_files'],added=manifest['added_files'])))


if __name__=='__main__':main()
