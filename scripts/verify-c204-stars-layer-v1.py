"""Focused new layer lifecycle/failure checks; fake native transport is not renderer evidence."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import copy
import hashlib
import itertools
import json
import re
import shutil
import tempfile
import threading
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/c204-stars-layer-staging-v1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
module=SourceFileLoader('gaia_layer_under_test',str(STAGE/'app/star_layer.py')).load_module()


class Native:
    def __init__(self, originals):
        self.lock=threading.Lock()
        self.originals=copy.deepcopy(originals)
        self.exists=False;self.visible=False;self.count=100000
        self.calls=[];self.disconnected=False;self.fail_enable=False;self.gate=None
        self.volume=True
    def _lua(self, code):
        self.calls.append(code)
        assert not any(token in code for token in ['openspace.navigation.','openspace.time.','MilkyWayVolume','LabRoot','mass','velocity'])
        if self.disconnected:raise ConnectionError('Fake transport disconnected')
        if self.gate is not None:
            entered,release=self.gate;entered.set();assert release.wait(4);self.gate=None
        if 'local r=' in code:
            return dict(originals=copy.deepcopy(self.originals),exists=self.exists,visible=self.visible,count=self.count if self.exists else None)
        if 'openspace.asset.add(' in code:self.exists=True;self.visible=False
        if 'openspace.asset.remove(' in code:self.exists=False;self.visible=False
        for name,enabled in re.findall(r'openspace.setPropertyValueSingle\("Scene\.([^".]+)\.Renderable.Enabled",(true|false)\)',code):
            value=enabled=='true'
            if name==module.NODE:
                self.visible=value
                if self.fail_enable:
                    self.fail_enable=False
                    raise ConnectionError('Fake partial apply after enabling new layer')
            else:self.originals[name]=value
        return dict(queued=True)


def settled(layer):
    end=time.monotonic()+5
    while layer.status()['busy']:
        assert time.monotonic()<end,layer.status()
        time.sleep(.005)
    return layer.status()


def main():
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);args=p.parse_args()
    assert re.fullmatch('[a-z0-9-]{1,20}',args.label)
    out=ROOT/f'evidence/c204-stars-layer-{args.label}.json';assert not out.exists()
    prepared=json.loads((STAGE/'preparation.json').read_text())
    sources={(STAGE/n).relative_to(ROOT).as_posix():s for n,s in prepared['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),STAGE/'preparation.json',ROOT/'C2-04-ESTRELAS-CAMADA-CONTRATO-20261128.md']})
    protected={n:sha(ROOT/n) for n in ['output/session.json','config/local-working-product.json','Iniciar-Cosmos2.cmd']}
    proof=dict(accepted=False,completed=False,checks=[],refusals=0,source_sha256=sources,protected_sha256=protected,native_renderer_measured=False,
        scope='Only new Gaia layer state machine, integrity, concurrency, partial failure and durable restoration with fake native transport. Not actual native parsing/GPU or owner journey.')
    try:
        assert all(sha(ROOT/n)==s for n,s in sources.items())
        with tempfile.TemporaryDirectory(prefix='cosmos2-gaia-layer-') as tmp:
            folder=Path(tmp);data=folder/'data';shutil.copytree(STAGE/'data/stars-gaia-scene',data)
            def create(native,name):return module.Layer(native,folder=data,journal=folder/(name+'.json'),timeout=.12)
            for number,values in enumerate(itertools.product([False,True],repeat=2)):
                original=dict(zip(module.ORIGINALS,values,strict=True));native=Native(original);layer=create(native,'pair'+str(number))
                assert layer.status()['phase']=='idle' and not native.calls
                started=time.perf_counter();layer.command(dict(action='load'));duration=time.perf_counter()-started
                state=settled(layer);assert state['phase']=='ready' and state['count']==100000 and state['visible'],state
                assert duration<.1 and native.originals==dict.fromkeys(module.ORIGINALS,False) and native.volume
                assert layer._read_journal()==original
                for visible in [False,True]:
                    layer.command(dict(action='visibility',visible=visible));state=settled(layer)
                    assert state['phase']=='ready' and state['visible']==visible and native.visible==visible
                layer.command(dict(action='restore'));assert settled(layer)['phase']=='idle'
                assert native.originals==original and not native.exists and not layer.journal.exists()
                layer.close()
            proof['checks'].append('all_four_original_visibility_pairs_exactly_restored_with_toggle_and_no_camera_clock_physics_script')
            native=Native(dict.fromkeys(module.ORIGINALS,True));layer=create(native,'invalid')
            for request in [{},{'action':'unknown'},{'action':'load','extra':1},{'action':'restore','visible':True},
                            {'action':'visibility'},{'action':'visibility','visible':1},{'action':'visibility','visible':'true'},
                            {'action':'visibility','visible':None},{'action':'visibility','visible':True}]:
                try:layer.command(request)
                except ValueError:proof['refusals']+=1
                else:raise AssertionError(request)
            assert not native.calls and layer.status()['phase']=='idle'
            assert layer.command(dict(action='restore'))['phase']=='idle'
            proof['checks'].append('invalid_and_inactive_commands_refused_without_native_mutation')
            for name in ['scene.json','stars.csv','gaia-fixed.asset']:
                path=data/name;raw=path.read_bytes()
                for corruption in ['absent','changed']:
                    native=Native(dict.fromkeys(module.ORIGINALS,True));layer=create(native,name+corruption)
                    if corruption=='absent':path.unlink()
                    else:path.write_bytes(raw+b'\n')
                    try:
                        layer.command(dict(action='load'));assert settled(layer)['phase']=='error'
                        assert not native.calls and not layer.journal.exists()
                    finally:path.write_bytes(raw)
                    proof['refusals']+=1
            proof['checks'].append('each_missing_or_changed_package_file_refused_before_native_access')
            for label,count,fail in [('truncated-native',99999,False),('partial-apply',100000,True)]:
                original=dict(CatalogStars=False,MilkyWaySky=True);native=Native(original);native.count=count;native.fail_enable=fail
                layer=create(native,label);layer.command(dict(action='load'));state=settled(layer)
                assert state['phase']=='error' and not state['recovery_required'] and not state['active'],state
                assert native.originals==original and not native.exists and not layer.journal.exists()
            proof['checks'].append('incomplete_native_count_and_partial_mutation_automatically_restore_previous_sky')
            native=Native(dict(CatalogStars=True,MilkyWaySky=False));layer=create(native,'restart')
            layer.command(dict(action='load'));assert settled(layer)['phase']=='ready'
            native.disconnected=True;layer.command(dict(action='restore'));state=settled(layer)
            assert state['phase']=='error' and state['recovery_required'] and layer.journal.exists()
            restarted=create(native,'restart');assert restarted.status()['recovery_required'] and restarted.status()['active']
            try:restarted.command(dict(action='load'))
            except ValueError:proof['refusals']+=1
            else:raise AssertionError('A restart must not overwrite the saved sky.')
            native.disconnected=False;restarted.command(dict(action='restore'));assert settled(restarted)['phase']=='idle'
            assert native.originals==dict(CatalogStars=True,MilkyWaySky=False) and not native.exists
            proof['checks'].append('disconnected_restore_keeps_durable_journal_and_explicit_restart_recovery')
            native=Native(dict.fromkeys(module.ORIGINALS,True));layer=create(native,'blocked');entered=threading.Event();release=threading.Event();native.gate=(entered,release)
            layer.command(dict(action='load'));assert entered.wait(1) and layer.status()['busy']
            for action in ['load','restore']:
                try:layer.command(dict(action=action))
                except ValueError:proof['refusals']+=1
                else:raise AssertionError('Concurrent command accepted')
            release.set();assert settled(layer)['phase']=='ready';layer.close();assert not native.exists
            proof['checks'].append('background_loading_status_and_concurrent_command_refusal_with_shutdown_cleanup')
            native=Native(dict.fromkeys(module.ORIGINALS,True));native.exists=True;layer=create(native,'foreign-node')
            layer.command(dict(action='load'));assert settled(layer)['phase']=='error'
            assert native.exists and all(native.originals.values()) and not layer.journal.exists()
            proof['checks'].append('unowned_existing_node_not_adopted_or_removed')
            native=Native(dict.fromkeys(module.ORIGINALS,True));layer=create(native,'bad-journal')
            layer.journal.write_text(json.dumps(dict(schema=1,node=module.NODE,originals=dict.fromkeys(module.ORIGINALS,True),asset='untrusted.asset')))
            restarted=create(native,'bad-journal');restarted.command(dict(action='restore'));state=settled(restarted)
            assert state['recovery_required'] and not native.calls
            proof['checks'].append('incompatible_recovery_journal_refused_before_native_mutation')
        assert all(sha(ROOT/n)==s for n,s in (sources|protected).items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','checks','refusals','failure']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
