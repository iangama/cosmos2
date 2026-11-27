"""Exercise real100k lazy-browser reads, concurrent requests and recoverable package failures."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sqlite3
import sys
import threading
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/'output/c204-stars-staging-v1/app'
sys.path.insert(0,str(APP))
from star_browser import Browser,Unavailable

sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def wait(browser,expected):
    end=time.monotonic()+30
    while time.monotonic()<end:
        state=browser.state()
        if state['phase']!='loading':
            assert state['phase']==expected,state
            return state
        time.sleep(.02)
    raise AssertionError('Browser validation did not finish in30s.')


def reject(callback,error=ValueError):
    try:callback()
    except error:return
    raise AssertionError('Invalid or unavailable operation was accepted.')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    out=ROOT/f'evidence/c204-stars-browser-{args.label}.json'
    folder=ROOT/f'output/c204-stars-browser-{args.label}'
    assert not out.exists() and not folder.exists();folder.mkdir()
    report=dict(accepted=False,completed=False,cases=[])
    try:
        source=ROOT/'output/c204-stars-index-20261127a'
        admission_path=ROOT/'evidence/c204-stars-audit-20261127a.json'
        admission=json.loads(admission_path.read_text())
        assert admission['accepted'] and admission['completed'] and admission['rows']==100000
        manifest_path=source/'index.json';database=source/'catalogue.sqlite3'
        original_manifest=manifest_path.read_bytes();before=sha(database)
        manifest=json.loads(original_manifest)
        assert before==manifest['database_sha256']
        report['source_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in
            [Path(__file__),APP/'star_browser.py',APP/'star_catalogue.py',manifest_path,admission_path]}
        browser=Browser(source)
        started=time.perf_counter();state=browser.state();latency=time.perf_counter()-started
        assert state['phase']=='loading' and latency<.25
        reject(lambda:browser.get('1'),Unavailable)
        assert wait(browser,'ready')['records']==100000
        report['initial_response_seconds']=latency;report['cases'].append('nonblocking_initial_load')
        first=browser.page();second=browser.page(offset=20);last=browser.page(offset=99980)
        assert first['total']==100000 and len(first['rows'])==len(second['rows'])==len(last['rows'])==20
        assert not ({x['id'] for x in first['rows']}&{x['id'] for x in second['rows']})
        distances=[row['distance_pc'] for row in first['rows']+second['rows']+last['rows']]
        assert distances==sorted(distances)
        row=first['rows'][0];sid=row['source_id'];record=browser.get(row['id'])
        assert type(sid) is str and int(sid)>2**53 and record['record']['source_values']['source_id']==sid
        assert browser.get(sid)==record and browser.get(str(2**63-1)) is None
        assert record['epoch']==dict(julian_year=2016.0,scale='TCB') and record['frame']=='ICRS'
        for query in [sid,'gaia:dr3:'+sid,row['designation']]:
            page=browser.page(query);assert page['total']==1 and page['rows'][0]==row
        for query in ['%', '_', '\\', "' OR 1=1 --",'no-such-designation']:
            assert browser.page(query)['total']==0
        assert browser.page('  ')['total']==100000
        report['cases']+=['full_pagination_order','text_id_above_2pow53','exact_and_designation_prefixes','escaped_empty_and_missing_queries','epoch_and_frame']
        invalid=[lambda:browser.page('a'*81),lambda:browser.page(None),lambda:browser.page(offset=-1),
            lambda:browser.page(offset=True),lambda:browser.page(offset=100000),lambda:browser.page(limit=0),
            lambda:browser.page(limit=101),lambda:browser.get(9007199254740993),lambda:browser.get('01')]
        for call in invalid:reject(call)
        report['invalid_requests_refused']=len(invalid)
        connection=browser._connection()
        try:reject(lambda:connection.execute('DELETE FROM stars'),sqlite3.OperationalError)
        finally:connection.close()
        report['cases'].append('readonly_database')
        gate=threading.Barrier(8)
        def concurrent(index):
            gate.wait(timeout=5);durations=[]
            for number in range(4):
                start=time.perf_counter();page=browser.page(offset=index*80+number*20)
                assert len(page['rows'])==20 and page['total']==100000
                selected=page['rows'][0];assert browser.get(selected['id'])['record']['id']==selected['id']
                durations.append(time.perf_counter()-start)
            return durations
        with ThreadPoolExecutor(max_workers=8) as pool:
            durations=[n for batch in pool.map(concurrent,range(8)) for n in batch]
        report.update(concurrent_threads=8,concurrent_reads=len(durations)*2,max_page_plus_get_seconds=max(durations))
        report['cases'].append('request_thread_sqlite_affinity')
        recovery=Browser(folder/'package');assert recovery.state()['phase']=='loading'
        wait(recovery,'error');reject(lambda:recovery.page(),Unavailable)
        recovery.folder.mkdir();shutil.copy2(database,recovery.folder/database.name)
        local_manifest=recovery.folder/'index.json';local_manifest.write_bytes(original_manifest)
        assert recovery.state(reload=True)['phase']=='loading';wait(recovery,'ready')
        assert recovery.get(sid)==record
        report['cases'].append('missing_package_restore_and_reload')
        modified=json.loads(original_manifest);modified['epoch']['scale']='UTC'
        local_manifest.write_text(json.dumps(modified),encoding='utf8')
        reject(lambda:recovery.page(),Unavailable)
        assert recovery.state()['phase']=='error'
        recovery.state(reload=True);wait(recovery,'error')
        local_manifest.write_bytes(original_manifest);recovery.state(reload=True);wait(recovery,'ready')
        assert recovery.get(sid)==record
        report['cases'].append('changed_and_incompatible_manifest_recovery')
        local_database=recovery.folder/database.name;hidden=local_database.with_suffix('.held')
        local_database.rename(hidden)
        reject(lambda:recovery.get(sid),Unavailable)
        recovery.state(reload=True);wait(recovery,'error')
        hidden.rename(local_database);recovery.state(reload=True);wait(recovery,'ready')
        assert recovery.get(sid)==record
        report['cases'].append('removed_database_recovery')
        assert sha(database)==before and manifest_path.read_bytes()==original_manifest
        assert sha(local_database)==before
        assert all(sha(ROOT/name)==seal for name,seal in report['source_sha256'].items())
        report.update(accepted=True,completed=True,rows=100000,database_sha256=before,
            scope='Isolated real100k backend only: lazy/read-only concurrent lookup, exact text IDs and recoverable missing/changed packages. No HTTP, native UI journey or milestone acceptance.')
    except Exception:report['failure']=traceback.format_exc()
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,ensure_ascii=False),flush=True)
    return 0 if report['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
