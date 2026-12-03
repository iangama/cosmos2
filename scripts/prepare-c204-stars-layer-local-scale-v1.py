"""Isolate Gaia panel text from fractional inherited zoom; native pixel validation pending."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'output/original-flow-hotfix-product0.32.2'
TARGET=ROOT/'output/c204-stars-layer-staging-v4'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not TARGET.exists()
    manifest=json.loads((PARENT/'build-manifest.json').read_text());assert all(sha(PARENT/n)==s for n,s in manifest['files_sha256'].items())
    for name in ['app','data']:shutil.copytree(PARENT/name,TARGET/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    path=TARGET/'app/ui/star-layer.css'
    with path.open('a',encoding='utf8') as stream:
        stream.write('''
/* Candidate workaround: keep this panel at net zoom1; scale its actual metrics. */
#gaia-layer-panel{zoom:calc(1 / var(--ui-scale));padding:calc(12px * var(--ui-scale));margin:calc(10px * var(--ui-scale)) 0 calc(16px * var(--ui-scale))}
#gaia-layer-panel summary{font-size:calc(12px * var(--ui-scale));line-height:1.6}
#gaia-layer-panel[open] summary{margin-bottom:calc(10px * var(--ui-scale))}
#gaia-layer-badge{font-size:calc(10px * var(--ui-scale))}
#gaia-layer-panel .field-help{font-size:calc(9px * var(--ui-scale))!important;line-height:1.6!important;margin:calc(10px * var(--ui-scale)) 0 calc(16px * var(--ui-scale))!important}
#gaia-layer-panel .wide{font-size:calc(11px * var(--ui-scale));padding:calc(10px * var(--ui-scale));margin:calc(6px * var(--ui-scale)) 0 calc(10px * var(--ui-scale))}
#gaia-layer-panel .compact-check{font-size:calc(11px * var(--ui-scale));margin:calc(9px * var(--ui-scale)) 0}
#gaia-layer-panel input{width:calc(13px * var(--ui-scale));height:calc(13px * var(--ui-scale));margin-top:calc(3px * var(--ui-scale))}
#gaia-layer-status,#gaia-layer-panel a{font-size:calc(12px * var(--ui-scale));line-height:1.6}
''')
    files={p.relative_to(TARGET).as_posix():sha(p) for folder in ['app','data'] for p in (TARGET/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    changed=sorted(n for n,s in manifest['files_sha256'].items() if files[n]!=s);assert changed==['app/ui/star-layer.css'] and set(files)==set(manifest['files_sha256'])
    proof=dict(accepted=True,completed=True,installed=False,native_visual_accepted=False,files_sha256=files,changed_app_files=changed,added_files=[],
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),PARENT/'build-manifest.json']},
        scope='CSS-only isolated hypothesis: Gaia panel net zoom1 with scaled font/spacing at100/150%. No native acceptance; paired CEF/window diagnosis showed missing glyphs already in CEF. Backend150Python modules, UI behavior, catalogue and scene bytes unchanged.')
    (TARGET/'preparation.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(prepared=True,changed=changed,native_visual_accepted=False)))


if __name__=='__main__':main()
