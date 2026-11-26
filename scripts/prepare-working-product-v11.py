"""Seal the accepted map service/UI as an unselected owner-delivery candidate."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.29.0'
STAGE=ROOT/'output/c214-orbit-maps-ui-staging-v4'
BACKEND=ROOT/'output/c214-orbit-maps-service-staging-v1'
TARGET=ROOT/'output/original-flow-hotfix-product0.30.0'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    names=['c214-orbit-maps-offline-20261126a.json','c214-orbit-maps-http-20261126a.json',
           'c214-orbit-maps-ui-20261126c.json','c214-orbit-maps-visual-review-20261126c.json']
    for name in names:
        gate=json.loads((ROOT/'evidence'/name).read_text());assert gate['accepted'] and gate['completed']
        assert all(sha(ROOT/n)==s for n,s in gate.get('source_sha256',{}).items())
    previous=json.loads((PARENT/'build-manifest.json').read_text())
    prepared=json.loads((STAGE/'preparation.json').read_text())
    backend=json.loads((BACKEND/'preparation.json').read_text())
    assert all(sha(PARENT/n)==s for n,s in previous['files_sha256'].items())
    assert all(sha(STAGE/n)==s for n,s in prepared['files_sha256'].items())
    admitted={n:s for n,s in backend['files_sha256'].items() if not n.startswith('app/ui/')}
    assert all(prepared['files_sha256'][n]==s for n,s in admitted.items())
    for folder in ['app','data']:shutil.copytree(STAGE/folder,TARGET/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    old={n:s for n,s in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
    changed=sorted(n for n,s in old.items() if files[n]!=s)
    added=sorted(set(files)-set(previous['files_sha256']))
    assert len(old)==145 and changed==['app/science_contracts.py','app/timelike_force_adapter.py']
    assert added==['app/orbit_maps.py','app/ui/orbit-map-view.css','app/ui/orbit-map-view.js']
    manifest=dict(schema=4,candidate='0.30.0',promoted=False,native_user_flow_accepted=False,files_sha256=files,
      parent_product=PARENT.relative_to(ROOT).as_posix(),parent_manifest_sha256=sha(PARENT/'build-manifest.json'),
      inherited_scientific_python=145,scientific_python_unchanged=143,changed_scientific_python=changed,
      changed_app_files=sorted(n for n in previous['files_sha256'] if files[n]!=previous['files_sha256'][n]),
      added_app_files=added,backend_files_sha256=admitted,ui_preparation_sha256=sha(STAGE/'preparation.json'),
      proof_sha256={name:sha(ROOT/'evidence'/name) for name in names},preparation_script_sha256=sha(Path(__file__)),
      scope='Unselected local map delivery candidate. Accepted CPU/HTTP/isolated UI; original launcher/native journey pending. No transferred orbit profile or C2-14 promotion.')
    (TARGET/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,candidate='0.30.0',scientific_python_unchanged=143,changed=changed,added=added,selected=False)))


if __name__=='__main__':main()
