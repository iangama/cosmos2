"""Freeze only the display-size correction; previous Gaia functional journey is retained."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.32.0'
SOURCE=ROOT/'output/c204-stars-layer-staging-v2'
TARGET=ROOT/'output/original-flow-hotfix-product0.32.1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    gate_path=ROOT/'evidence/c204-stars-layer-size-20261128a.json';gate=json.loads(gate_path.read_text())
    assert gate['accepted'] and gate['completed'] and all(sha(ROOT/n)==s for n,s in gate['source_sha256'].items())
    previous=json.loads((PARENT/'build-manifest.json').read_text());prepared=json.loads((SOURCE/'preparation.json').read_text())
    assert all(sha(PARENT/n)==s for n,s in previous['files_sha256'].items())
    for name in ['app','data']:shutil.copytree(SOURCE/name,TARGET/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    assert files==prepared['files_sha256']
    changed=sorted(n for n,s in previous['files_sha256'].items() if files[n]!=s);assert changed==['app/star_layer.py'] and set(files)==set(previous['files_sha256'])
    modules={n:s for n,s in previous['files_sha256'].items() if n.endswith('.py') and n not in ['app/server.py','app/artifacts.py']}
    assert len(modules)==150 and sum(files[n]==s for n,s in modules.items())==149
    manifest=dict(schema=9,candidate='0.32.1',promoted=False,native_user_flow_accepted=False,
        parent_product=PARENT.relative_to(ROOT).as_posix(),parent_manifest_sha256=sha(PARENT/'build-manifest.json'),
        files_sha256=files,changed_app_files=changed,added_files=[],inherited_python_modules=150,python_modules_unchanged=149,
        inherited_scientific_python=146,scientific_python_unchanged=146,backend_files_sha256=previous['backend_files_sha256'],
        admissions_sha256=previous['admissions_sha256']|{gate_path.relative_to(ROOT).as_posix():sha(gate_path)},
        preparation_sha256=sha(SOURCE/'preparation.json'),preparation_script_sha256=sha(Path(__file__)),
        scope='Only Gaia angular point size correction after refused visual review. Prior functional journey retained; native corrected display100/150% pending. No stellar selection/performance or milestone acceptance.')
    (TARGET/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,candidate='0.32.1',selected=False,changed=changed)))


if __name__=='__main__':main()
