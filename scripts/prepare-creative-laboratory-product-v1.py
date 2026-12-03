"""Freeze the admitted laboratory work as a separately reviewable native candidate."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.32.6'
STAGE=ROOT/'output/creative-laboratory-ui-staging-v3'
TARGET=ROOT/'output/original-flow-hotfix-product0.33.0'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    gates=[ROOT/'evidence/creative-composition-20261203b.json',ROOT/'evidence/creative-laboratory-ui-20261203d.json']
    for p in gates:
        gate=json.loads(p.read_text());assert gate['accepted'] and gate['completed']
    old=json.loads((PARENT/'build-manifest.json').read_text());stage=json.loads((STAGE/'preparation.json').read_text())
    assert stage['accepted'] and all(sha(STAGE/n)==h for n,h in stage['files_sha256'].items())
    assert all(sha(PARENT/n)==h for n,h in old['files_sha256'].items())
    for folder in ('app','data'):shutil.copytree(STAGE/folder,TARGET/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ('app','data') for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    assert files==stage['files_sha256']
    changed=sorted(n for n,h in old['files_sha256'].items() if files[n]!=h)
    assert changed==['app/laboratory.py','app/ui/app.js','app/ui/index.html','app/ui/reference-panels.js','app/worker.py']
    added=sorted(set(files)-set(old['files_sha256']))
    assert added==['app/experiment_composer.py','app/ui/laboratory.css','app/ui/laboratory.js']
    inherited={n:h for n,h in old['files_sha256'].items() if n.endswith('.py') and n not in ('app/server.py','app/artifacts.py')}
    assert len(inherited)==150
    scientific=json.loads((ROOT/'output/original-flow-hotfix-product0.30.1/build-manifest.json').read_text())
    scientific_names={n for n in scientific['files_sha256'] if n.endswith('.py') and n not in ('app/server.py','app/artifacts.py')}
    assert len(scientific_names)==146
    changed_scientific=sorted(n for n in scientific_names if files[n]!=old['files_sha256'][n]);assert changed_scientific==['app/laboratory.py','app/worker.py']
    manifest=dict(schema=15,candidate='0.33.0',promoted=False,native_user_flow_accepted=False,
                  parent_product=PARENT.relative_to(ROOT).as_posix(),parent_manifest_sha256=sha(PARENT/'build-manifest.json'),
                  files_sha256=files,changed_app_files=changed,added_files=added,
                  inherited_python_modules=150,python_modules_unchanged=sum(files[n]==h for n,h in inherited.items()),
                  inherited_scientific_python=146,scientific_python_unchanged=144,changed_scientific_python=changed_scientific,
                  backend_files_sha256={n:files[n] for n in old['backend_files_sha256']}|{'app/experiment_composer.py':files['app/experiment_composer.py']},
                  admissions_sha256=old['admissions_sha256']|{p.relative_to(ROOT).as_posix():sha(p) for p in gates},
                  stage_preparation_sha256=sha(STAGE/'preparation.json'),preparation_script_sha256=sha(Path(__file__)),
                  scope='First creative laboratory: unified retractable panel, same-instant atomic mass/velocity edits, existing gravitational evolution, frozen spatial/magnetic instruments and saved comparison versions. Forces examples, source data, Session physics and integrators unchanged. Original native owner journey pending; future scheduling and cross-model adapters pending.')
    assert manifest['python_modules_unchanged']==148
    assert all(files[n]==h for n,h in old['files_sha256'].items() if n.startswith('data/') or '/forces.' in n)
    (TARGET/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,candidate='0.33.0',selected=False,changed=changed,added=added)))


if __name__=='__main__':main()
