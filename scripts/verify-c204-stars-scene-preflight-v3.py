"""Read-only native Root/node visibility preflight for the proposed field; never load the new asset."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import hashlib
import json
import math
import shutil
import time
import traceback
import urllib.request
from websockets.sync.client import connect

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
live=SourceFileLoader('gaia_readonly_native_context',str(ROOT/'scripts/preserve-working-maps-session-v2.py')).load_module()


def get():return json.load(urllib.request.urlopen('http://127.0.0.1:4700/api/state',timeout=20))


def native():
    script='''local result={nodes={}};
      for _,name in ipairs({"Root","SolarSystemBarycenter","Sun","Earth","CatalogStars","MilkyWaySky","MilkyWayVolume","CosmosGaiaDR3Fixed2016"}) do
        local exists=openspace.hasSceneGraphNode(name);local row={exists=exists};
        if exists then
          local ok,value=pcall(openspace.worldPosition,name);if ok then row.position=value end;
          if name=="CatalogStars" or name=="MilkyWaySky" then
            local got,enabled=pcall(openspace.propertyValue,"Scene."..name..".Renderable.Enabled");if got then row.enabled=enabled end;
          end;
        end;
        result.nodes[name]=row;
      end;
      return result'''
    with connect('ws://127.0.0.1:4682',open_timeout=3,close_timeout=.2,ping_interval=None) as ws:
        ws.send(json.dumps(dict(type='apiHandshake',apiVersion=dict(major=1,minor=0,patch=0))))
        ws.send(json.dumps(dict(topic=1,type='luascript',payload=dict(script=script,**{'return':True}))))
        end=time.monotonic()+15
        while time.monotonic()<end:
            data=json.loads(ws.recv(timeout=max(.1,end-time.monotonic())))
            if data.get('topic')==1:return data['payload']['1']
        raise TimeoutError('Read-only native preflight timeout')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder=ROOT/f'output/c204-stars-scene-preflight-{args.label}';out=ROOT/f'evidence/c204-stars-scene-preflight-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    report=dict(accepted=False,completed=False,new_asset_loaded=False,scope='Read-only existing native Root/node positions and existing-star visibility only; no camera/clock/phase/control changes or new Gaia asset loading.')
    try:
        gates=[ROOT/'evidence/c204-stars-scene-audit-20261127a.json',ROOT/'evidence/c204-stars-cpp-parser-20261127a.json']
        for p in gates:
            gate=json.loads(p.read_text());assert gate['accepted'] and gate['completed']
            assert all(sha(ROOT/name)==seal for name,seal in gate['source_sha256'].items())
        sources={p.relative_to(ROOT).as_posix():sha(p) for p in gates+[Path(__file__)]}
        before_session=(ROOT/'output/session.json').read_bytes();choice=json.loads((ROOT/'config/local-working-product.json').read_text())
        assert choice['candidate']=='0.31.1'
        before_phase=live.material(get()['physics']);before_context=live.context()
        nodes=native()['nodes']
        for name in ['Root','Sun','Earth','CatalogStars','MilkyWaySky','MilkyWayVolume']:assert nodes[name]['exists'],name
        assert not nodes['CosmosGaiaDR3Fixed2016']['exists']
        assert len(nodes['Root']['position'])==3 and math.hypot(*nodes['Root']['position'])==0
        for name in ['Sun','Earth']:assert len(nodes[name]['position'])==3 and all(math.isfinite(v) for v in nodes[name]['position'])
        assert type(nodes['CatalogStars']['enabled']) is bool and type(nodes['MilkyWaySky']['enabled']) is bool
        after_nodes=native()['nodes'];assert after_nodes==nodes
        assert live.material(get()['physics'])==before_phase and (ROOT/'output/session.json').read_bytes()==before_session
        after_context=live.context();assert all(before_context[k]==after_context[k] for k in ['et','utc','paused','rate'])
        for key,value in before_context['navigation'].items():
            assert all(abs(a-b)<=1e-12 for a,b in zip(value,after_context['navigation'][key],strict=True)) if key=='Up' else value==after_context['navigation'][key],key
        source_copies=[]
        for p in [ROOT/'user/data/assets/cosmos2/galaxy.asset',ROOT/'.runtime-is4-stream/modules/base/shaders/pointcloud/pointcloud_vs.glsl',ROOT/'.runtime-is4-stream/modules/base/shaders/pointcloud/pointcloud_gs.glsl']:
            destination=folder/p.name;shutil.copy2(p,destination);assert sha(p)==sha(destination)
            source_copies.append(dict(source=p.relative_to(ROOT).as_posix(),copy=destination.relative_to(ROOT).as_posix(),sha256=sha(destination)))
        assert all(sha(ROOT/name)==seal for name,seal in sources.items())
        report['binding_correction']='Runtime profile loads CatalogStars/MilkyWaySky from user/data/assets/cosmos2/galaxy.asset; upstream generic Stars/SunStar assumption in prior refused preflight was wrong. No renderer change.'
        report['prior_refusal_sha256']={name:sha(ROOT/name) for name in ['evidence/c204-stars-scene-preflight-20261127a.json','evidence/c204-stars-scene-preflight-20261127b.json']}
        report['source_path_correction']='USER_ASSETS resolves to user/data/assets; v2 path-copy failure retained. Read-only node/context guards had passed before that missing-copy path.'
        report.update(accepted=True,completed=True,nodes=nodes,source_sha256=sources,native_source_copies=source_copies,
            native_context_before=before_context,native_context_after=after_context,owner_phase=before_phase,
            implications=['Root origin confirmed0; existing star layers identified for explicit future preservation/visibility handling',
                'New Gaia node absent; geometry/parser admission has not loaded a field or delivered stellar selection'])
    except Exception:report['failure']=traceback.format_exc()
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k in ['accepted','completed','new_asset_loaded','nodes','failure']},ensure_ascii=False),flush=True)
    return 0 if report['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
