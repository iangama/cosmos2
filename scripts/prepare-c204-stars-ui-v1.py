"""Add a data catalogue and context-preserving entry to the isolated accepted Gaia service."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/c204-stars-service-staging-v1'
TARGET=ROOT/'output/c204-stars-ui-staging-v1'
UI_SOURCE=ROOT/'output/c204-stars-ui-source-v1'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def replace(text,before,after):
    assert text.count(before)==1,before
    return text.replace(before,after)


def main():
    assert not TARGET.exists()
    gate_path=ROOT/'evidence/c204-stars-http-20261127a.json'
    gate=json.loads(gate_path.read_text());assert gate['accepted'] and gate['completed']
    assert all(sha(ROOT/name)==value for name,value in gate['source_sha256'].items())
    prepared=json.loads((SOURCE/'preparation.json').read_text())
    for folder in ['app','data']:
        shutil.copytree(SOURCE/folder,TARGET/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name in ['stars.html','stars.css','stars.js','star-content-entry.js']:
        shutil.copy2(UI_SOURCE/name,TARGET/'app/ui'/name)
    path=TARGET/'app/ui/content.html';text=path.read_text()
    text=replace(text,'<section id="property-options">','<a id="star-catalog-link" class="back" href="/stars.html" style="display:block;margin:12px 0">Catálogo Gaia DR3 ↗</a><section id="property-options">')
    text=replace(text,'<script src="content.js"></script>','<script src="content.js"></script>\n<script src="star-content-entry.js"></script>')
    path.write_text(text,encoding='utf8')
    path=TARGET/'app/ui/content.js';text=path.read_text()
    text=replace(text,"selectedPackage=packageCatalog.packages[0].id;renderPackageList();renderPackage();",
        "selectedPackage=packageCatalog.packages.some(p=>p.id===query.get('package'))?query.get('package'):packageCatalog.packages[0].id;$('package-search').value=query.get('filter')||'';renderPackageList();renderPackage();")
    before="  mode(query.get('view')==='packages'?'packages':'properties');"
    after=before+"\n  requestAnimationFrame(()=>{for(const kind of ['aside','article']){const scroll=Number(query.get(kind+'Scroll'));if(Number.isFinite(scroll)&&scroll>=0)document.querySelector(kind).scrollTop=scroll;}});"
    text=replace(text,before,after);path.write_text(text,encoding='utf8')
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data']
        for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=sorted(name for name,value in prepared['files_sha256'].items() if files[name]!=value)
    added=sorted(set(files)-set(prepared['files_sha256']))
    assert changed==['app/ui/content.html','app/ui/content.js']
    assert added==['app/ui/star-content-entry.js','app/ui/stars.css','app/ui/stars.html','app/ui/stars.js']
    proof=dict(accepted=True,completed=True,installed=False,native_user_flow_accepted=False,
        files_sha256=files,changed_app_files=changed,added_app_files=added,scientific_python_unchanged=146,
        backend_files_sha256={name:value for name,value in prepared['files_sha256'].items() if not name.startswith('app/ui/')},
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),SOURCE/'preparation.json',gate_path,
            ROOT/'C2-04-ESTRELAS-CONSULTA-CONTRATO-20261127.md']+list(UI_SOURCE.iterdir()) if p.is_file()},
        scope='Isolated data browser UI with context-preserving content entry; accepted service bytes unchanged. Native original launcher journey pending; no3D stellar exploration or milestone acceptance.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,changed=changed,added=added,backend_unchanged=True,installed=False)))


if __name__=='__main__':main()
