"""Record only the selected map cut after separate functional and visual acceptance."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.30.1'
OUT=ROOT/'evidence/orbit-maps-delivery-20261126a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not OUT.exists()
    names=['maps-session-preservation-20261126a','working-product-switch-20261126a',
        'maps-session-preservation-20261126b','working-product-switch-20261126c',
        'working-maps-readiness-20261126b','working-maps-entry-20261126b',
        'native-working-maps-20261126c','native-working-maps-visual-20261126b',
        'c214-orbit-maps-offline-20261126a','c214-orbit-maps-http-20261126a']
    gates={}
    for n in names:
        p=ROOT/'evidence'/(n+'.json');d=json.loads(p.read_text());assert d['accepted'] and d['completed'],n
        gates[n]=dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p))
    native=json.loads((ROOT/'evidence/native-working-maps-20261126c.json').read_text())
    assert len(native['checks'])==18 and native['owner_phase_preserved'] and not native['javascript_errors']
    assert native['owner_phase_before']==native['owner_phase_after']
    assert all(sha(ROOT/n)==s for n,s in (native['source_sha256']|native['protected_sha256']).items())
    manifest=json.loads((PRODUCT/'build-manifest.json').read_text());parent=ROOT/manifest['parent_product']
    previous=json.loads((parent/'build-manifest.json').read_text())
    assert manifest['scientific_python_unchanged']==146
    assert all(sha(PRODUCT/n)==s for n,s in manifest['files_sha256'].items())
    assert [n for n,s in previous['files_sha256'].items() if manifest['files_sha256'][n]!=s]==['app/ui/forces.js']
    choice=json.loads((ROOT/'config/local-working-product.json').read_text());assert choice['candidate']=='0.30.1'
    current=json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'));assert current==native['session']
    result=dict(accepted=True,completed=True,candidate='0.30.1',promoted=False,gates=gates,
        manifest_sha256=sha(PRODUCT/'build-manifest.json'),script_sha256=sha(Path(__file__)),
        native_groups=18,native_scales=[1,1.5],scientific_python_unchanged_from_maps_candidate=146,
        owner_system_id=native['owner_phase_after']['system_id'],owner_time=native['owner_phase_after']['time'],
        owner_revision=native['owner_phase_after']['revision'],owner_phase_preserved=True,
        entry_sha256={n:sha(ROOT/n) for n in ['Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd','config/local-working-product.json']},
        session=current,refusals_retained=['native-working-maps-20261126a','native-working-maps-visual-20261126a','working-product-switch-20261126b'],
        scope='Local map delivery through the three original Windows entries and original Forças header. Quantitative palettes, picking, nodes/grid, time, view, intervention/visibility, explicit visible error/recovery, save/export and original return accepted100/150%. No performance profile transfer, final unified panel, IS6/K5A or complete C2-14 promotion.')
    OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:result[k] for k in ['accepted','candidate','native_groups','owner_phase_preserved','promoted']}))


if __name__=='__main__':main()
