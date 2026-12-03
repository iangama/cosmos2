"""New real HTTP routes/guards with admitted fake transport; refuse every real engine connection."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import ast
import copy
import hashlib
import json
import logging
import os
import re
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/c204-stars-selection-service-staging-v2'
OUT=ROOT/'evidence/c204-stars-selection-service-20261203a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not OUT.exists()
    preparation=STAGE/'preparation.json';prepared=json.loads(preparation.read_text())
    assert prepared['accepted'] and all(sha(STAGE/n)==s for n,s in prepared['files_sha256'].items())
    protected={n:sha(ROOT/n) for n in ['config/local-working-product.json','output/session.json','output/original-flow-hotfix-product0.32.6/gravity-sessions/latest.json']}
    original_connect=socket.socket.connect;attempts=[]
    def guarded_connect(connection,address):
        if isinstance(address,tuple) and address[1]==4682:
            attempts.append(address);raise AssertionError('Real renderer forbidden in isolated HTTP test')
        return original_connect(connection,address)
    socket.socket.connect=guarded_connect
    proof=dict(accepted=False,completed=False,checks=[],refusals=[],protected_sha256=protected,native_user_flow_accepted=False,
        scope='Real loopback HTTP for new selection routes plus mutual guards, using admitted fake native fixture and exact v3 backend. All real engine4682 connections forbidden. No native scene, camera precision, UI or owner product acceptance.')
    def save():OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    server=selection=None
    try:
        with tempfile.TemporaryDirectory(prefix='cosmos2-selection-http-') as temporary:
            os.environ['COSMOS2_STORAGE']=str(Path(temporary)/'physics')
            sys.path.insert(0,str(STAGE/'app'))
            service=SourceFileLoader('gaia_selection_http_candidate',str(STAGE/'app/server.py')).load_module()
            module=sys.modules['star_selection']
            fixture=ROOT/'scripts/verify-c204-stars-selection-v1.py';tree=ast.parse(fixture.read_text())
            definitions=ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in ['Browser','Layer','Native']],type_ignores=[])
            env=dict(STAGE=STAGE,module=module,threading=threading,copy=copy,re=re,json=json)
            exec(compile(definitions,str(fixture),'exec'),env)
            transport=env['Native']();layer=env['Layer']()
            with sqlite3.connect((STAGE/'data/stars-gaia-dr3/catalogue.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:
                record=json.loads(db.execute('SELECT payload FROM stars WHERE ordinal=0').fetchone()[0])
            source=record['id'];selection=module.Selection(transport,env['Browser']({source:record}),layer,journal=Path(temporary)/'selection.json',timeout=.3)
            class Component:
                active=False
                def status(self):return dict(active=self.active,busy=False,recovery_required=False,mode='atlas')
            service.STAR_SELECTION=selection;service.STAR_LAYER=layer
            service.LAB=Component();service.LAYERS=Component();service.SPATIAL=Component();service.SOLAR_ZONE=Component();service.PARTICLES=Component()
            server=ThreadingHTTPServer(('127.0.0.1',0),service.Handler);port=server.server_port
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));base=f'http://127.0.0.1:{port}'
            def call(path,body=None,status=200,headers=None):
                h={'Content-Type':'application/json'};h.update(headers or {})
                req=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=h)
                try:
                    with opener.open(req,timeout=8) as response:code=response.status;data=json.load(response)
                except urllib.error.HTTPError as error:code=error.code;data=json.load(error)
                assert code==status,(path,code,data)
                return data
            def settled():
                end=time.monotonic()+4
                while True:
                    state=call('/api/star-selection/state')
                    if not state['busy']:return state
                    assert time.monotonic()<end;time.sleep(.01)
            assert call('/api/star-selection/state')['phase']=='idle'
            call('/api/star-selection/state?extra=1',status=400)
            invalid=[{},dict(action='select',id=123),dict(action='select',id=source[9:]),dict(action='visit',distance_pc=.001)]
            for value in invalid:call('/api/star-selection/command',value,status=400);proof['refusals'].append(value)
            call('/api/star-selection/command',dict(action='select',id=source),status=403,headers={'Origin':'http://example.invalid'})
            assert not transport.calls
            proof['checks'].append('HTTP_query_body_text_ID_domain_and_origin_boundaries_before_native_mutation')
            service.SPATIAL.active=True
            call('/api/star-selection/command',dict(action='select',id=source),status=400)
            service.SPATIAL.active=False;assert not transport.calls
            entered,release=threading.Event(),threading.Event();transport.gate=(entered,release)
            call('/api/star-selection/command',dict(action='select',id=source));assert entered.wait(2)
            assert call('/api/star-selection/state')['busy']
            call('/api/star-layer/command',dict(action='restore'),status=400)
            call('/api/star-selection/command',dict(action='select',id=source),status=400)
            release.set();state=settled();assert state['phase']=='ready' and state['selected']['id']==source and type(state['selected']['id']) is str
            assert int(source[9:])>2**53
            proof['checks'].append('exclusive_other_instrument_busy_selection_and_layer_exit_guards_with_text_ID_preserved')
            before=transport.snapshot()
            call('/api/star-selection/command',dict(action='visit',distance_pc=.01));assert settled()['visiting']
            call('/api/atlas/epoch',dict(utc='2000-01-01T12:00:00'),status=400)
            call('/api/navigation/clock',dict(paused=False),status=400)
            call('/api/star-layer/command',dict(action='restore'),status=400)
            call('/api/star-selection/command',{'action':'return'});state=settled();assert not state['visiting'] and state['phase']=='ready'
            assert all(transport.snapshot()[k]==before[k] for k in ['navigation','et','paused','rate','follow'])
            call('/api/star-selection/command',dict(action='clear'));assert settled()['phase']=='idle' and not selection.journal.exists()
            proof['checks'].append('real_HTTP_visit_blocks_epoch_clock_layer_exit_then_return_and_clear_restore_fake_context')
            assert not attempts and all(sha(ROOT/n)==s for n,s in protected.items())
            proof.update(accepted=True,completed=True,source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),preparation,STAGE/'app/server.py',STAGE/'app/star_selection.py',fixture]})
    except Exception:
        import traceback
        proof['failure']=traceback.format_exc()
    finally:
        if server is not None:server.shutdown();server.server_close()
        socket.socket.connect=original_connect
        proof['forbidden_native_connections_attempted']=attempts
        save()
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','checks','failure','forbidden_native_connections_attempted']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
