"""Derive a UI-only map revision that reveals the real rejection and recovery."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.30.0'
TARGET=ROOT/'output/original-flow-hotfix-product0.30.1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    previous=json.loads((PARENT/'build-manifest.json').read_text())
    assert all(sha(PARENT/n)==s for n,s in previous['files_sha256'].items())
    functional=json.loads((ROOT/'evidence/native-working-maps-20261126b.json').read_text());assert functional['accepted']
    visual=json.loads((ROOT/'evidence/native-working-maps-visual-20261126a.json').read_text());assert visual['completed'] and not visual['accepted']
    old="else{draftNotice('As alterações não foram aplicadas. Gráfico, salvamento e exportação mantêm o último resultado: '+catalog.scenarios[config.scenario].name+'.');status(error.message,true);}"
    new="else{draftNotice(error.message+' As alterações não foram aplicadas. Gráfico, salvamento e exportação mantêm o último resultado: '+catalog.scenarios[config.scenario].name+'.');status(error.message,true);byId('result-draft-note').scrollIntoView({block:'nearest'});}"
    source=(PARENT/'app/ui/forces.js').read_text();assert source.count(old)==1
    for folder in ['app','data']:shutil.copytree(PARENT/folder,TARGET/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    (TARGET/'app/ui/forces.js').write_text(source.replace(old,new),encoding='utf8')
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file()}
    changed=[n for n,s in previous['files_sha256'].items() if files[n]!=s]
    assert changed==['app/ui/forces.js'] and set(files)==set(previous['files_sha256'])
    scientific=sum(n.endswith('.py') and n not in ['app/server.py','app/artifacts.py'] for n in files)
    assert scientific==146
    manifest=dict(schema=5,candidate='0.30.1',promoted=False,native_user_flow_accepted=False,
        parent_product=PARENT.relative_to(ROOT).as_posix(),parent_manifest_sha256=sha(PARENT/'build-manifest.json'),
        files_sha256=files,inherited_scientific_python=scientific,scientific_python_unchanged=scientific,
        changed_app_files=changed,backend_files_sha256=previous['backend_files_sha256'],
        preparation_script_sha256=sha(Path(__file__)),contract_sha256=sha(ROOT/'C2-14-MAPAS-ERRO-VISIVEL-20261126.md'),
        refusal_receipt_sha256=sha(ROOT/'evidence/native-working-maps-visual-20261126a.json'),
        scope='UI-only rejection explanation/recovery visibility correction; map CPU/HTTP unchanged. Unselected; native journey pending, no profile transfer or milestone promotion.')
    (TARGET/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,candidate='0.30.1',changed=changed,scientific_python_unchanged=scientific,selected=False)))


if __name__=='__main__':main()
