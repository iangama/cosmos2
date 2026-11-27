"""Bind existing scientific receipts to the selected code without rerunning their experiments."""
from pathlib import Path
import hashlib
import importlib
import json
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.30.1'
OUT=ROOT/'evidence/c214-evidence-reconciliation-20261126a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not OUT.exists()
    proof=dict(accepted=False,completed=False,receipts={},bindings=[],coverage=[],
        scope='Read-only evidence and source lineage reconciliation; no new numerical, native, image or performance measurements and no milestone promotion.')
    try:
        names=['is6-spatial-20261101c','is6-body-source-20261101a','is6-spatial-artifact-20261101a',
            'is6-product-native-20261102f','is6-product-visual-review-20261102f',
            'native-spatial-roundtrip-20261121b','spatial-roundtrip-delivery-20261121a',
            'c214-orbits-numerics-20261114a','c214-orbits-service-20261114a','native-working-orbits-20261121b',
            'c214-point-lens-offline-20261121b','c214-point-lens-http-20261121a','native-point-lens-20261121a',
            'c214-orbit-maps-offline-20261126a','c214-orbit-maps-http-20261126a',
            'native-working-maps-20261126c','native-working-maps-visual-20261126b','orbit-maps-delivery-20261126a']
        receipts={}
        for n in names:
            p=ROOT/'evidence'/(n+'.json');d=json.loads(p.read_text());assert d['accepted'] and d.get('completed',True),n
            receipts[n]=d;proof['receipts'][n]=dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),scope=d.get('scope'))
        manifest=json.loads((PRODUCT/'build-manifest.json').read_text())
        assert all(sha(PRODUCT/n)==s for n,s in manifest['files_sha256'].items())
        assert json.loads((ROOT/'config/local-working-product.json').read_text())['candidate']=='0.30.1'
        def bind(path,receipt,source):
            expected=receipts[receipt]['source_sha256'][source];assert sha(ROOT/path)==expected,(path,source)
            proof['bindings'].append(dict(path=path,receipt=receipt,source=source,sha256=expected))
        bind('output/is6-spatial-staging-b/is6_spatial.py','is6-spatial-20261101c','output/is6-spatial-staging-b/is6_spatial.py')
        bind('output/is6-body-binding-staging/is6_body_source.py','is6-body-source-20261101a','output/is6-body-binding-staging/is6_body_source.py')
        bind('output/is6-spatial-artifact-staging/is6_spatial_artifact.py','is6-spatial-artifact-20261101a','output/is6-spatial-artifact-staging/is6_spatial_artifact.py')
        # Follow the same import chain as the selected server, in this separate process.
        sys.path.insert(0,str(PRODUCT/'app'))
        scene=importlib.import_module('is6_product_scene')
        artifact=scene.artifact;body=artifact.body;spatial=body.spatial
        assert Path(artifact.__file__).resolve()==ROOT/'output/is6-spatial-artifact-staging/is6_spatial_artifact.py'
        assert Path(body.__file__).resolve()==ROOT/'output/is6-body-binding-staging/is6_body_source.py'
        assert Path(spatial.__file__).resolve()==ROOT/'output/is6-spatial-staging-b/is6_spatial.py'
        assert spatial.generation()==receipts['is6-spatial-20261101c']['generation']
        assert body.generation()==receipts['is6-body-source-20261101a']['generation']
        assert artifact.generation()==receipts['is6-spatial-artifact-20261101a']['generation']
        proof['actual_spatial_import_chain']=[str(Path(m.__file__).resolve().relative_to(ROOT)) for m in [scene,scene.protocol,scene.protocol.base,artifact,body,spatial]]
        core_source=next(n for n in receipts['c214-orbits-numerics-20261114a']['source_sha256'] if n.endswith('/timelike_orbits.py'))
        bind((PRODUCT/'app/timelike_orbits.py').relative_to(ROOT).as_posix(),'c214-orbits-numerics-20261114a',core_source)
        old=ROOT/'output/original-flow-hotfix-product0.29.0/app/timelike_force_adapter.py'
        new=PRODUCT/'app/timelike_force_adapter.py'
        addition="    from orbit_maps import build_maps\n    result['timelike']['diagnostic_maps'] = build_maps(baseline, probes,\n        context=dict(orbit_effect_applied=orbit_on, clock_effect_applied=clock_on))\n    check()\n"
        assert new.read_text().count(addition)==1 and new.read_text().replace(addition,'')==old.read_text()
        proof['clock_adapter_extension']=dict(parent_sha256=sha(old),selected_sha256=sha(new),
            exact_only_addition=addition,old_fields_http_check=receipts['c214-orbit-maps-http-20261126a']['checks'][1])
        science=receipts['is6-spatial-20261101c']
        assert science['maxima']['clock_fractional_shift']<=science['limits_before_execution']['small_clock_relative']
        assert science['maxima']['proper_length_quadrature']<=science['limits_before_execution']['length_relative']
        assert science['maxima']['Kretschmann_tensor']<=science['limits_before_execution']['curvature_relative']
        proof['reused_spatial_results']={k:science[k] for k in ['comparisons','maxima','limits_before_execution','reference']}
        proof['coverage']=[
            dict(requirement='Newton/GR same coordinate initial state, precession and moving proper clocks',
                 evidence=['c214-orbits-numerics-20261114a','c214-orbits-service-20261114a','native-working-orbits-20261121b'],
                 boundary='Exact exterior Schwarzschild test orbit in adopted weak-field domain; no backreaction or multiple-source relativistic dynamics.'),
            dict(requirement='Static observer frequency shift, spatial metric, radial proper lengths and flat limit',
                 evidence=['is6-spatial-20261101c','is6-body-source-20261101a','is6-spatial-artifact-20261101a','is6-product-native-20261102f','native-spatial-roundtrip-20261121b'],
                 boundary='Supported static emitter/receiver on source-relative rings; no moving-observer spectroscopic transport, and a planet in orbit is not a static observer.'),
            dict(requirement='Editable source/lens/observer and quantitative weak point lens',
                 evidence=['c214-point-lens-offline-20261121b','c214-point-lens-http-20261121a','native-point-lens-20261121a'],
                 boundary='Static Euclidean thin-lens geometry in declared weak-deflection domain, not a full relativistic image.'),
            dict(requirement='Spatial quantities, common-time physical difference and signed numerical residual maps',
                 evidence=['c214-orbit-maps-offline-20261126a','c214-orbit-maps-http-20261126a','native-working-maps-20261126c','orbit-maps-delivery-20261126a'],
                 boundary='Residuals belong to solution nodes/grid; no volumetric residual field or proper distance inferred from drawn coordinates.')]
        proof['remaining']=[
            'Reconcile the general velocity/potential observer requirement against these explicitly static frequency and moving proper-time domains; do not claim arbitrary moving-observer received frequencies.',
            'The selected0.30.1 map has functional/visual evidence only. Old0.28.2 orbit profiles and residenceF are not performance evidence for its new map drawing.',
            'Final unified visualization remains C2-16/17. IS6 and K5A are not closed by this C2-14 evidence audit.']
        proof['script_sha256']=sha(Path(__file__));proof['manifest_sha256']=sha(PRODUCT/'build-manifest.json')
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','remaining','failure']},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
