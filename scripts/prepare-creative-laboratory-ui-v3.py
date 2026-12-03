"""Separate unified laboratory UI; preserve approved forces and solver bytes."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/creative-laboratory-staging-v2'
TARGET=ROOT/'output/creative-laboratory-ui-staging-v3'
SOURCE=ROOT/'scripts/creative-laboratory-v3'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def once(value,old,new):
    assert value.count(old)==1,old[:80]
    return value.replace(old,new,1)


def main():
    assert not TARGET.exists()
    gate=ROOT/'evidence/creative-composition-20261203b.json'
    accepted=json.loads(gate.read_text());assert accepted['accepted'] and accepted['completed']
    prior=json.loads((PARENT/'preparation.json').read_text());assert prior['accepted']
    assert all(sha(PARENT/n)==h for n,h in prior['files_sha256'].items())
    for name in ('app','data'):shutil.copytree(PARENT/name,TARGET/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name in ('laboratory.js','laboratory.css'):shutil.copy2(SOURCE/name,TARGET/'app/ui'/name)
    p=TARGET/'app/ui/index.html';value=p.read_text()
    value=once(value,'<link rel="stylesheet" href="star-layer.css">','<link rel="stylesheet" href="star-layer.css">\n<link rel="stylesheet" href="laboratory.css">')
    value=once(value,'<aside class="glass" id="lab-panel" hidden>','<aside class="glass" id="lab-panel" hidden>\n'+(SOURCE/'laboratory-panel.html').read_text())
    value=once(value,'</body>','<script src="laboratory.js"></script>\n</body>')
    p.write_text(value,encoding='utf8')
    p=TARGET/'app/ui/reference-panels.js';value=p.read_text()
    value=once(value,"active&&button.id!=='open-'+kind&&button.id!=='open-stellar-reference'", "active&&!['experiment','open-spatial','open-layers','open-stellar-reference'].includes(button.id)")
    value=once(value,'  function open(kind){',"  function open(kind){\n    if(window.creativeLaboratory){window.creativeLaboratory.openInstrument(kind);return;}")
    p.write_text(value,encoding='utf8')
    p=TARGET/'app/ui/app.js';value=p.read_text()
    value=once(value,'appState=await response.json();mode(appState.mode);','appState=await response.json();mode(appState.mode);if(window.updateCreativeLaboratory)updateCreativeLaboratory();')
    p.write_text(value,encoding='utf8')
    original=ROOT/'output/original-flow-hotfix-product0.32.6'
    manifest=json.loads((original/'build-manifest.json').read_text())
    assert all(sha(TARGET/n)==h for n,h in manifest['files_sha256'].items() if n.startswith('data/') or '/forces.' in n)
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ('app','data') for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=[n for n,h in prior['files_sha256'].items() if files[n]!=h]
    assert set(changed)=={'app/ui/index.html','app/ui/reference-panels.js','app/ui/app.js'}
    proof=dict(accepted=True,completed=True,installed=False,native_user_flow_accepted=False,
               parent=PARENT.relative_to(ROOT).as_posix(),parent_preparation_sha256=sha(PARENT/'preparation.json'),
               composition_gate_sha256=sha(gate),files_sha256=files,changed_ui=changed,
               source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),*(SOURCE/n for n in ('laboratory.js','laboratory.css','laboratory-panel.html'))]},
               scope='Single native-view laboratory panel with preserved controls, guarded atomic composition, frozen references and saved comparison versions. Forces examples, scientific data and integrators unchanged. Isolated and native acceptance pending.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof[k] for k in ('accepted','installed','changed_ui')}))


if __name__=='__main__':main()
