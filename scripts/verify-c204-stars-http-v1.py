"""Test only the new Gaia routes in a separate real HTTP server, including recovery and restart."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/c204-stars-service-staging-v1'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder=ROOT/f'output/c204-stars-http-{args.label}';out=ROOT/f'evidence/c204-stars-http-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    prepared=json.loads((STAGE/'preparation.json').read_text())
    assert prepared['accepted'] and all(sha(STAGE/name)==value for name,value in prepared['files_sha256'].items())
    sources={(STAGE/name).relative_to(ROOT).as_posix():value for name,value in prepared['files_sha256'].items()}
    sources.update({p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),STAGE/'preparation.json']})
    protected={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'output/session.json',ROOT/'config/local-working-product.json']}
    proof=dict(accepted=False,completed=False,checks=[],refusals=[],server_exits=[],
        source_sha256=sources,protected_sha256=protected,
        scope='Only new Gaia routes on isolated actual loopback HTTP, restart and package recovery. No native journey, renderer profile or milestone acceptance.')
    process=None;port=None
    database=STAGE/'data/stars-gaia-dr3/catalogue.sqlite3';hidden=database.with_suffix('.held')
    manifest=STAGE/'data/stars-gaia-dr3/index.json';original_manifest=manifest.read_bytes()

    def call(path,status=200,body=None):
        req=urllib.request.Request(f'http://127.0.0.1:{port}'+path,
            data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        try:
            with OPENER.open(req,timeout=10) as response:code=response.status;data=json.load(response)
        except urllib.error.HTTPError as error:code=error.code;data=json.load(error)
        assert code==status,(path,code,data)
        if status>=400:assert data['ok'] is False
        return data

    def start(label):
        nonlocal process,port
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        env=os.environ.copy();env.update(COSMOS2_ROOT=str(ROOT),COSMOS2_STORAGE=str(folder/'private-storage'))
        with (folder/(label+'.log')).open('xb') as log:
            process=subprocess.Popen([sys.executable,'-u','-Xutf8',str(STAGE/'app/server.py'),'--port',str(port)],
                cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
        end=time.monotonic()+40
        while True:
            assert process.poll() is None,'Candidate exited before readiness.'
            try:call('/health');return
            except OSError:
                assert time.monotonic()<end
                time.sleep(.05)

    def close(label):
        nonlocal process
        call('/api/shutdown',body={});code=process.wait(timeout=20)
        proof['server_exits'].append(dict(label=label,code=code));assert code==0;process=None

    def ready(expected='ready'):
        end=time.monotonic()+30
        while True:
            state=call('/api/stars/state')
            if state['phase']!='loading':assert state['phase']==expected,state;return state
            assert time.monotonic()<end;time.sleep(.02)

    try:
        start('first')
        state=call('/api/stars/state');assert state['phase']=='loading'
        started=time.perf_counter();call('/health');proof['health_during_validation_seconds']=time.perf_counter()-started
        assert ready()['records']==100000
        proof['checks'].append('lazy_loading_without_blocking_other_routes')
        first=call('/api/stars/search');second=call('/api/stars/search?offset=20&limit=20')
        last=call('/api/stars/search?offset=99980&limit=20')
        assert first['total']==100000 and first['limit']==20 and len(last['rows'])==20
        assert not({r['id'] for r in first['rows']}&{r['id'] for r in second['rows']})
        row=first['rows'][0];sid=row['source_id'];assert type(sid) is str and int(sid)>2**53
        record=call('/api/stars/source?'+urllib.parse.urlencode(dict(id=row['id'])))
        assert record['record']['source_values']['source_id']==sid
        assert record['epoch']==dict(julian_year=2016.0,scale='TCB') and record['frame']=='ICRS'
        for query in [sid,row['id'],row['designation']]:
            result=call('/api/stars/search?'+urllib.parse.urlencode(dict(q=query)))
            assert result['total']==1 and result['rows']==[row]
        for query in ['%', '_',"' OR 1=1 --",'not-in-this-catalogue']:
            assert call('/api/stars/search?'+urllib.parse.urlencode(dict(q=query)))['total']==0
        (folder/'example-source.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        proof['checks']+=['pagination_and_complete_text_ids','catalogue_epoch_units_and_nulls','escaped_prefix_and_empty_results']
        invalid=['/api/stars/state?reload=0','/api/stars/state?reload=1&reload=1',
            '/api/stars/search?offset=-1','/api/stars/search?offset=1.5','/api/stars/search?offset=100000',
            '/api/stars/search?limit=101','/api/stars/search?limit=0','/api/stars/search?limit=01',
            '/api/stars/search?q=a&q=b','/api/stars/search?unexpected=x','/api/stars/search?'+urllib.parse.urlencode(dict(q='a'*81)),
            '/api/stars/source','/api/stars/source?id=01','/api/stars/source?id=9223372036854775808']
        for path in invalid:proof['refusals'].append(dict(path=path,error=call(path,400)['error']))
        call('/api/stars/source?id=9223372036854775807',404);call('/api/stars/unknown',404)
        proof['checks'].append('invalid_requests_400_and_missing_sources_404')
        def read(index):
            page=call('/api/stars/search?offset='+str(index*20));assert len(page['rows'])==20
            source=call('/api/stars/source?'+urllib.parse.urlencode(dict(id=page['rows'][0]['id'])))
            assert source['record']['id']==page['rows'][0]['id'];return True
        with ThreadPoolExecutor(max_workers=8) as pool:assert all(pool.map(read,range(24)))
        proof['checks'].append('48_reads_across8_http_workers')
        database.rename(hidden)
        call('/api/stars/search',503);call('/api/stars/state?reload=1');ready('error')
        hidden.rename(database);call('/api/stars/state?reload=1');ready()
        assert call('/api/stars/source?id='+sid)==record
        modified=json.loads(original_manifest);modified['epoch']['scale']='UTC'
        manifest.write_text(json.dumps(modified),encoding='utf8')
        call('/api/stars/search',503);call('/api/stars/state?reload=1');ready('error')
        manifest.write_bytes(original_manifest);call('/api/stars/state?reload=1');ready()
        proof['checks'].append('removed_database_and_incompatible_manifest_recovery')
        close('first');start('restart');call('/api/stars/state');ready()
        assert call('/api/stars/source?id='+sid)==record
        close('restart');proof['checks'].append('restart_preserves_exact_source')
        assert all(sha(ROOT/name)==value for name,value in (sources|protected).items())
        proof.update(accepted=True,completed=True,rows=100000)
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if hidden.exists() and not database.exists():hidden.rename(database)
        if manifest.read_bytes()!=original_manifest:manifest.write_bytes(original_manifest)
        if process and process.poll() is None:
            try:close('cleanup')
            except Exception:proof['cleanup_failure']=traceback.format_exc();process.terminate();process.wait(timeout=10)
        out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in proof.items() if k!='source_sha256'},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
