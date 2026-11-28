"""Derive a display-only correction after native default point sizes failed visual review."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.32.0'
TARGET=ROOT/'output/c204-stars-layer-staging-v2'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    previous=json.loads((PARENT/'build-manifest.json').read_text())
    assert all(sha(PARENT/n)==s for n,s in previous['files_sha256'].items())
    functional=ROOT/'evidence/native-working-stars-layer-20261128a.json';gate=json.loads(functional.read_text())
    assert gate['accepted'] and gate['completed'] and not gate['visual_accepted']
    refusal=ROOT/'evidence/c204-stars-layer-visual-review-20261128a.json';review=json.loads(refusal.read_text())
    assert review['completed'] and not review['accepted']
    for name in ['app','data']:shutil.copytree(PARENT/name,TARGET/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    path=TARGET/'app/star_layer.py';text=path.read_text()
    before='        code = \'openspace.setPropertyValueSingle("Scene.\' + NODE + \'.Renderable.Enabled",true);\'\n'
    after='''        # Fixed angular display cap; no stellar radius or photometric encoding.
        code = 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Sizing.EnableMaxSizeControl",true);'
        code += 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Sizing.MaxSize",0.06);'
        code += 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Sizing.ScaleExponent",18);'
        code += 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Enabled",true);'
'''
    assert text.count(before)==1;path.write_text(text.replace(before,after),encoding='utf8')
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=sorted(n for n,s in previous['files_sha256'].items() if files[n]!=s);assert changed==['app/star_layer.py']
    assert set(files)==set(previous['files_sha256'])
    proof=dict(accepted=True,completed=True,installed=False,files_sha256=files,changed_app_files=changed,added_files=[],
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),PARENT/'build-manifest.json',functional,refusal]},
        scope='Only apply native point display angular cap0.06degrees and exponent18 while disabled before enabling Gaia. Asset/CSV/scientific modules and UI unchanged. Prior functional journey retained; new native display/restore review pending.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,changed=changed,installed=False)))


if __name__=='__main__':main()
