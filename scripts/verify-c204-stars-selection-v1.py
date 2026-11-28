"""New selection/local-return lifecycle only, fake native transport; no scene acceptance."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import copy
import hashlib
import json
import logging
import math
import re
import sqlite3
import sys
import tempfile
import threading
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/c204-stars-selection-staging-v1'
sys.path.insert(0,str(STAGE/'app'))
module=SourceFileLoader('gaia_selection_candidate',str(STAGE/'app/star_selection.py')).load_module()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


class Browser:
    def __init__(self,records):self.records=records
    def get(self,source):return dict(record=copy.deepcopy(self.records[source])) if source in self.records else None


class Layer:
    def __init__(self):self.folder=STAGE/'data/stars-gaia-scene';self.active=False;self.busy=False;self.commands=[]
    def status(self):return dict(active=self.active,busy=self.busy,phase='ready' if self.active else 'idle',recovery_required=False)
    def command(self,request):self.commands.append(request);assert request==dict(action='load');self.active=True


class Native:
    def __init__(self,paused=True):
        self.lock=threading.Lock();self.calls=[];self.exists=False;self.position=None;self.text=None
        self.navigation=dict(Anchor='Earth',ReferenceFrame='Root',Position=[1e7,-1e6,1e7],Up=[0,0,1],Yaw=.2,Pitch=.1)
        self.et=42.;self.utc='2000-01-01T12:00:00';self.paused=paused;self.rate=0 if paused else 86400.;self.follow=True;self.flying=False
        self.disconnected=False;self.fail_visit=False;self.bad_position=False;self.gate=None
    def snapshot(self):return copy.deepcopy(dict(navigation=self.navigation,et=self.et,utc=self.utc,paused=self.paused,rate=self.rate,follow=self.follow,flying=self.flying,exists=self.exists,position=self.position,text=self.text))
    def _lua(self,code):
        self.calls.append(code)
        assert not any(token in code for token in ['setBody','mass=','velocity=','MilkyWaySky','CatalogStars','favorites'])
        if self.disconnected:raise ConnectionError('Fake renderer disconnected')
        if self.gate is not None:
            entered,release=self.gate;entered.set();assert release.wait(4);self.gate=None
        if 'local n=openspace.navigation.getNavigationState' in code:
            value=self.snapshot()
            if self.bad_position and value['position']:value['position'][0]+=1e15
            return value
        def quoted(pattern):
            match=re.search(pattern,code)
            return json.JSONDecoder().raw_decode(code[match.end():])[0] if match else None
        def array(raw):return [float(v) for v in raw.split(',')]
        if 'openspace.addSceneGraphNode(' in code:
            self.exists=True;self.position=array(re.search(r'Position=\{([^}]+)\}',code)[1]);self.text=quoted(r'Text=')
        match=re.search(r'\.Translation.Position",\{([^}]+)\}',code)
        if match:self.position=array(match[1])
        text=quoted(r'\.Renderable.Text",')
        if text is not None:self.text=text
        if 'openspace.removeSceneGraphNode(' in code:self.exists=False;self.position=None;self.text=None
        match=re.search(r'openspace.navigation.setNavigationState\((\{.*?\})\);',code)
        if match:
            raw=match[1];nav={}
            for key in ['Anchor','ReferenceFrame','Aim']:
                found=re.search(key+r'=("(?:\\.|[^"\\])*")',raw)
                if found:nav[key]=json.loads(found[1])
            for key in ['Position','Up']:nav[key]=array(re.search(key+r'=\{([^}]+)\}',raw)[1])
            for key in ['Yaw','Pitch']:
                found=re.search(key+r'=([0-9eE+.-]+)',raw)
                if found:nav[key]=float(found[1])
            self.navigation=nav
        for name,attribute in [('setTime','et'),('setDeltaTime','rate')]:
            match=re.search(r'openspace.time\.'+name+r'\(([0-9eE+.-]+)\)',code)
            if match:setattr(self,attribute,float(match[1]))
        match=re.search(r'openspace.time.setPause\((true|false)\)',code)
        if match:self.paused=match[1]=='true'
        match=re.search(r'FollowAnchorNodeRotation",(true|false)',code)
        if match:self.follow=match[1]=='true'
        if self.fail_visit and self.navigation['Anchor']==module.NODE:
            self.fail_visit=False;raise ConnectionError('Fake acknowledgement lost after camera mutation')
        return dict(queued=True)


def settled(selection):
    end=time.monotonic()+5
    while selection.status()['busy']:
        assert time.monotonic()<end,selection.status();time.sleep(.005)
    return selection.status()


def main():
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);args=p.parse_args();assert re.fullmatch('[a-z0-9-]{1,20}',args.label)
    out=ROOT/f'evidence/c204-stars-selection-{args.label}.json';assert not out.exists()
    prep=json.loads((STAGE/'preparation.json').read_text())
    sources={(STAGE/n).relative_to(ROOT).as_posix():s for n,s in prep['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),STAGE/'preparation.json']})
    proof=dict(accepted=False,completed=False,checks=[],refusals=0,source_sha256=sources,native_renderer_measured=False,
        scope='Only new selection identity/local-anchor/camera-return state machine with real accepted payload fixtures and fake native transport. No coordinate re-audit, HTTP/UI availability, actual native anchor/label or owner journey acceptance.')
    try:
        assert all(sha(ROOT/n)==s for n,s in sources.items())
        connection=sqlite3.connect((STAGE/'data/stars-gaia-dr3/catalogue.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
        records={}
        for ordinal in [0,49999,99999]:
            value=json.loads(connection.execute('SELECT payload FROM stars WHERE ordinal=?',(ordinal,)).fetchone()[0]);records[value['id']]=value
        connection.close();browser=Browser(records);first=next(iter(records));manifest=json.loads((STAGE/'data/stars-gaia-scene/scene.json').read_text())
        with tempfile.TemporaryDirectory(prefix='cosmos2-gaia-selection-') as tmp:
            def create(name,native,layer=None):return module.Selection(native,browser,layer or Layer(),journal=Path(tmp)/(name+'.json'),timeout=.12)
            for number,(source,record) in enumerate(records.items()):
                native=Native();before=native.snapshot();layer=Layer();selection=create('source'+str(number),native,layer)
                assert not native.calls and selection.status()['phase']=='idle'
                selection.command(dict(action='select',id=source));state=settled(selection);assert state['phase']=='ready',state
                expected=module.render_position(record,manifest['rotation'])
                assert state['selected']['id']==source and type(state['selected']['id']) is str and int(source[9:])>2**53
                assert state['selected']['position_m']==native.position==expected and native.text=='+ '+record['source_values']['designation']
                assert all(native.snapshot()[k]==before[k] for k in ['navigation','et','paused','rate','follow']) and layer.commands==[dict(action='load')]
                for distance in [1,.1,.01]:
                    selection.command(dict(action='visit',distance_pc=distance));state=settled(selection);assert state['phase']=='ready' and state['visiting'],state
                    assert native.navigation['Anchor']==module.NODE and native.navigation['Position']==[0,-distance*module.PARSEC_M,0] and native.paused
                    assert selection._read()['view']['navigation']==before['navigation']
                selection.command(dict(action='return'));state=settled(selection);assert state['phase']=='ready' and not state['visiting']
                assert all(native.snapshot()[k]==before[k] for k in ['navigation','et','paused','rate','follow'])
                selection.command(dict(action='clear'));assert settled(selection)['phase']=='idle' and not native.exists and not selection.journal.exists()
            proof['checks'].append('three_real_text_ID_fixtures_authoritative_float64_positions_local_1_01_001pc_frames_exact_camera_clock_follow_return')
            native=Native();selection=create('invalid',native)
            for request in [{},{'action':'bad'},{'action':'select','id':123},{'action':'select','id':first[9:]},
                {'action':'select','id':'gaia:dr3:0'},{'action':'select','id':'gaia:dr3:1;os.execute()'},
                {'action':'visit','distance_pc':True},{'action':'visit','distance_pc':.001},
                {'action':'visit','distance_pc':1},{'action':'return'},{'action':'select','id':first,'extra':1}]:
                try:selection.command(request)
                except ValueError:proof['refusals']+=1
                else:raise AssertionError(request)
            assert not native.calls
            selection.command(dict(action='select',id='gaia:dr3:1'));assert settled(selection)['phase']=='error' and not native.calls
            proof['checks'].append('numeric_noncanonical_unknown_and_out_of_domain_commands_refused_before_native_mutation')
            native=Native(False);before=native.snapshot();selection=create('partial-camera',native)
            selection.command(dict(action='select',id=first));assert settled(selection)['phase']=='ready'
            native.fail_visit=True;selection.command(dict(action='visit',distance_pc=.01));state=settled(selection)
            assert state['phase']=='error' and state['recovery_required'] and native.navigation['Anchor']==module.NODE
            restarted=create('partial-camera',native);assert restarted.status()['recovery_required']
            restarted.command(dict(action='clear'));assert settled(restarted)['phase']=='idle' and not native.exists
            assert all(native.snapshot()[k]==before[k] for k in ['navigation','et','paused','rate','follow'])
            proof['checks'].append('lost_ack_after_camera_mutation_keeps_journal_and_restart_clear_restores_unpaused_clock_and_camera')
            native=Native();selection=create('disconnected-return',native);selection.command(dict(action='select',id=first));settled(selection)
            selection.command(dict(action='visit',distance_pc=.1));assert settled(selection)['visiting']
            try:selection.command(dict(action='select',id=first))
            except ValueError:proof['refusals']+=1
            else:raise AssertionError('Selection changed while camera depends on its anchor')
            native.disconnected=True;selection.command(dict(action='return'));state=settled(selection);assert state['recovery_required']
            native.disconnected=False;selection.command(dict(action='clear'));assert settled(selection)['phase']=='idle' and not native.exists
            proof['checks'].append('changing_anchor_during_visit_refused_and_disconnected_return_remains_recoverable')
            native=Native();selection=create('concurrent',native);entered=threading.Event();release=threading.Event();native.gate=(entered,release)
            selection.command(dict(action='select',id=first));assert entered.wait(1)
            try:selection.command(dict(action='clear'))
            except ValueError:proof['refusals']+=1
            else:raise AssertionError('Concurrent mutation accepted')
            release.set();assert settled(selection)['phase']=='ready';selection.close();assert not native.exists
            proof['checks'].append('concurrent_mutation_refusal_and_owned_marker_shutdown_cleanup')
            native=Native();native.exists=True;native.position=[1,2,3];native.text='unowned';selection=create('unowned',native)
            selection.command(dict(action='select',id=first));assert settled(selection)['phase']=='error' and native.exists
            selection.command(dict(action='clear'));assert settled(selection)['phase']=='error' and native.exists
            proof['checks'].append('unowned_native_selection_not_adopted_or_removed')
        assert all(sha(ROOT/n)==s for n,s in sources.items())
        proof.update(accepted=True,completed=True)
    except Exception:proof['failure']=traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','checks','refusals','failure']}),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    raise SystemExit(main())
