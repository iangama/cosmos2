"""Verify only the angular-size patch and its rollback; previous lifecycle methods unchanged."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import hashlib
import json
import logging
import re
import tempfile
import traceback

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'output/c204-stars-layer-staging-v2'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=SourceFileLoader('gaia_size_fake_native',str(ROOT/'scripts/verify-c204-stars-layer-v1.py')).load_module()
module=SourceFileLoader('gaia_size_candidate',str(TARGET/'app/star_layer.py')).load_module()


class Native(base.Native):
    def __init__(self,originals,fail=False):
        super().__init__(originals);self.fail_size=fail;self.sizes=None
    def _lua(self,code):
        if '.Sizing.EnableMaxSizeControl' in code:
            assert code.index('.Sizing.EnableMaxSizeControl')<code.index('.Renderable.Enabled",true)')
            assert 'Sizing.MaxSize",0.06)' in code and 'Sizing.ScaleExponent",18)' in code
            self.sizes=dict(cap=True,maximum_degrees=.06,exponent=18)
            if self.fail_size:raise ValueError('Fake native sizing property refusal')
        return super()._lua(code)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert re.fullmatch('[a-z0-9-]{1,20}',args.label)
    out=ROOT/f'evidence/c204-stars-layer-size-{args.label}.json';assert not out.exists()
    prep=json.loads((TARGET/'preparation.json').read_text())
    sources={(TARGET/n).relative_to(ROOT).as_posix():s for n,s in prep['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),TARGET/'preparation.json',ROOT/'scripts/verify-c204-stars-layer-v1.py']})
    proof=dict(accepted=False,completed=False,checks=[],source_sha256=sources,native_renderer_measured=False,
        scope='Only angular sizing patch: byte-exact unchanged lifecycle methods, sizing-before-enable and sizing-refusal rollback with fake transport. Native visual correction pending.')
    try:
        assert all(sha(ROOT/n)==s for n,s in sources.items())
        before=(ROOT/'output/original-flow-hotfix-product0.32.0/app/star_layer.py').read_text()
        after=(TARGET/'app/star_layer.py').read_text()
        added='''        # Fixed angular display cap; no stellar radius or photometric encoding.
        code = 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Sizing.EnableMaxSizeControl",true);'
        code += 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Sizing.MaxSize",0.06);'
        code += 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Sizing.ScaleExponent",18);'
        code += 'openspace.setPropertyValueSingle("Scene.' + NODE + '.Renderable.Enabled",true);'
'''
        old='        code = \'openspace.setPropertyValueSingle("Scene.\' + NODE + \'.Renderable.Enabled",true);\'\n'
        assert after.count(added)==1 and after.replace(added,old)==before
        proof['checks'].append('all_other_source_bytes_and_lifecycle_methods_exactly_equal_to_functionally_accepted0320')
        with tempfile.TemporaryDirectory(prefix='cosmos2-gaia-size-') as tmp:
            for fail in [False,True]:
                original=dict(CatalogStars=True,MilkyWaySky=False);native=Native(original,fail)
                layer=module.Layer(native,folder=TARGET/'data/stars-gaia-scene',journal=Path(tmp)/('failure.json' if fail else 'success.json'),timeout=.2)
                layer.command(dict(action='load'));state=base.settled(layer)
                if fail:
                    assert state['phase']=='error' and not state['active'] and not native.exists and native.originals==original
                else:
                    assert state['phase']=='ready' and native.sizes==dict(cap=True,maximum_degrees=.06,exponent=18)
                    layer.command(dict(action='restore'));assert base.settled(layer)['phase']=='idle' and native.originals==original
                assert not layer.journal.exists()
        proof['checks']+=['new_sizing_configuration_applied_before_enable','new_sizing_refusal_restores_exact_previous_sky']
        assert all(sha(ROOT/n)==s for n,s in sources.items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','checks','failure']}),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    raise SystemExit(main())
