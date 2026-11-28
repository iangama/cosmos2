"""Copy0321 and stop repainting identical layer text on every400ms state poll."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    source=ROOT/'output/original-flow-hotfix-product0.32.1';target=ROOT/'output/c204-stars-layer-staging-v3';assert not target.exists()
    old=json.loads((source/'build-manifest.json').read_text());assert all(sha(source/n)==s for n,s in old['files_sha256'].items())
    for name in ['app','data']:shutil.copytree(source/name,target/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    path=target/'app/ui/star-layer.js';s=path.read_text()
    s=s.replace('  function render() {','  function text(id,value) {const e=element(id);if(e.textContent!==value)e.textContent=value;}\n  function render() {',1)
    s=s.replace("element('gaia-layer-load').textContent =", "text('gaia-layer-load',",1).replace("? 'Tentar carregar Gaia novamente' : 'Carregar camada Gaia';", "? 'Tentar carregar Gaia novamente' : 'Carregar camada Gaia');",1)
    s=s.replace("element('gaia-layer-badge').textContent =", "text('gaia-layer-badge',",1).replace("? '· ativa · J2016.0' : '· J2016.0';", "? '· ativa · J2016.0' : '· J2016.0');",1)
    s=s.replace("element('gaia-layer-status').textContent = problem || state.message;", "text('gaia-layer-status',problem || state.message);")
    before="    try {state = await request('/api/star-layer/state');problem = null;render();element('gaia-layer-refresh').hidden = true;}"
    after="    try {const next = await request('/api/star-layer/state');if(JSON.stringify(next)!==JSON.stringify(state)||problem){state=next;problem=null;render();}element('gaia-layer-refresh').hidden = true;}"
    assert s.count(before)==1;path.write_text(s.replace(before,after),encoding='utf8')
    files={p.relative_to(target).as_posix():sha(p) for folder in ['app','data'] for p in (target/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=sorted(n for n,s in old['files_sha256'].items() if files[n]!=s);assert changed==['app/ui/star-layer.js'] and set(files)==set(old['files_sha256'])
    proof=dict(accepted=True,completed=True,installed=False,files_sha256=files,changed_app_files=changed,added_files=[],
        parent_manifest_sha256=sha(source/'build-manifest.json'),source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),source/'build-manifest.json']},
        scope='Only avoid replacing identical UI text/state during polling. All150Python modules, data and sizing unchanged. Native repaint review pending.')
    (target/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':main()
