"""Acquire the unchanged100k Gaia subset through bounded identity bands and full-row batches."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

import c204_stars_recipe_v4 as recipe
import shutil
import copy
import c204_stars_transport_v1 as transport

ROOT=recipe.ROOT
ADAPTER=ROOT/'output/c204-stars-staging-v1/app/star_catalogue.py'
adapter=SourceFileLoader('c204_fetch_adapter',str(ADAPTER)).load_module()
now=lambda:dt.datetime.now(dt.timezone.utc).isoformat()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    folder=ROOT/f'output/c204-stars-acquisition-{args.label}';out=ROOT/f'evidence/c204-stars-acquisition-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir();(folder/'requests').mkdir()
    fixture_path=ROOT/'evidence/c204-stars-transport-20261127a.json';fixture=json.loads(fixture_path.read_text())
    assert fixture['accepted'] and fixture['completed'] and all(recipe.sha(ROOT/n)==v for n,v in fixture['source_sha256'].items())
    paging_path=ROOT/'evidence/c204-stars-paging-20261127a.json';paging=json.loads(paging_path.read_text());assert paging['accepted'] and paging['completed'] and all(recipe.sha(ROOT/n)==v for n,v in paging['source_sha256'].items())
    previous=ROOT/'evidence/c204-stars-job-followup-20261127a.json'
    assert json.loads(previous.read_text())['phase']=='ABORTED','Do not duplicate an existing active query.'
    parent_path=ROOT/'evidence/c204-stars-acquisition-20261127d.json';parent=json.loads(parent_path.read_text());assert not parent['completed'] and parent['rows']==0 and parent['selected']==72917 and 'TimeoutError' in parent['failure']
    assert len(parent['requests'])==len(parent['selectors'])+1 and parent['requests'][-1]['raw_bytes']==0
    assert all(recipe.sha(ROOT/n)==v for n,v in parent['source_sha256'].items())
    sources=recipe.sources() | {p.relative_to(ROOT).as_posix():recipe.sha(p) for p in
        [Path(__file__),Path(transport.__file__),ADAPTER,fixture_path,paging_path,previous,parent_path,ROOT/'evidence/c204-stars-schema-20261127a.json']}
    plan=dict(generation='recovered-paged-identities-full-rows/0.3.0',endpoint=recipe.ENDPOINT,
        canonical_selection=recipe.QUERY,parent_receipt=parent_path.relative_to(ROOT).as_posix(),parent_sha256=recipe.sha(parent_path),bands=recipe.BANDS,batch_size=recipe.BATCH_SIZE,selection_page=recipe.SELECT_PAGE,maximum_selection_pages=130,columns=recipe.COLUMNS,
        limits=recipe.LIMITS,deadline_s=1200,request_timeout_s=60,source_sha256=sources,prepared_utc=now())
    request_path=folder/'request.json';request_path.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    result=dict(completed=False,accepted=False,started_utc=now(),generation=plan['generation'],bytes=0,
        request=request_path.relative_to(ROOT).as_posix(),request_sha256=recipe.sha(request_path),source_sha256=sources,
        requests=[],selectors=[],batches=[],selected=0,rows=0,
        scope='Raw assembly from archived TAP replies. Same canonical100k GaiaDR3 cuts/33full fields; no native/index/science/performance admission.')
    deadline=time.monotonic()+1200

    def persist():
        temporary=folder/'progress.tmp';temporary.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');temporary.replace(folder/'progress.json')

    def query(kind,query_text,maximum,format_name):
        index=len(result['requests']);stem=f'{index:03d}-{kind}'
        parameters=dict(REQUEST='doQuery',LANG='ADQL',FORMAT=format_name,MAXREC=str(maximum),QUERY=query_text)
        body=urllib.parse.urlencode(parameters).encode()
        row=dict(index=index,kind=kind,parameters=parameters,body_sha256=hashlib.sha256(body).hexdigest(),started_utc=now())
        result['requests'].append(row)
        path=folder/'requests'/(stem+'.request.json');path.write_text(json.dumps(row,indent=2)+'\n',encoding='utf8')
        row['request_file']=path.relative_to(ROOT).as_posix();row['request_sha256']=recipe.sha(path);persist()
        target=folder/'requests'/(stem+('.vot' if format_name=='votable/td' else '.csv'))
        timeout=min(60,deadline-time.monotonic());assert timeout>0,'Overall acquisition deadline.'
        request=urllib.request.Request(recipe.ENDPOINT,data=body,headers={'User-Agent':'Cosmos2-local-catalogue/0.2'})
        received=bytearray()
        try:
            with urllib.request.urlopen(request,timeout=timeout) as response:
                row['http']=dict(status=response.status,url=response.url,headers=dict(response.headers))
                assert response.status==200
                if format_name=='CSV':assert response.headers.get_content_type()=='text/csv'
                while True:
                    assert time.monotonic()<deadline,'Overall acquisition deadline during response.'
                    chunk=response.read(65536)
                    if not chunk:break
                    received.extend(chunk);result['bytes']+=len(chunk)
                    assert len(received)<=16*2**20 and result['bytes']<=recipe.LIMITS['response_bytes'],'Response byte budget exceeded.'
            assert time.monotonic()<deadline,'Overall acquisition deadline after response.'
        except urllib.error.HTTPError as error:
            row['http_error']=dict(status=error.code,text=error.read(16384).decode('utf8','replace'))
            raise
        finally:
            target.write_bytes(received);row.update(raw=target.relative_to(ROOT).as_posix(),raw_sha256=recipe.sha(target),raw_bytes=len(received),finished_utc=now());persist()
        return row,bytes(received)

    assembled=folder/'gaia-dr3.csv.part'
    try:
        persist();selected=[];seen=set();upper=None
        for step in parent['selectors']:
            old=parent['requests'][step['request_index']]
            assert old['http']['status']==200 and old['kind']=='selection'
            original_raw=ROOT/old['raw'];original_request=ROOT/old['request_file']
            assert recipe.sha(original_raw)==old['raw_sha256'] and recipe.sha(original_request)==old['request_sha256']
            assert old['parameters']['QUERY']==recipe.selection_query(step['lower'],step['upper'],step['remaining'],step['cursor'])
            values=transport.selection(original_raw.read_bytes(),step['lower'],step['upper'],step['limit'])
            assert len(values)==step['rows'] and not seen.intersection(value['source_id'] for value in values)
            if selected and values:assert (-selected[-1]['parallax'],int(selected[-1]['source_id']))<(-values[0]['parallax'],int(values[0]['source_id']))
            seen.update(value['source_id'] for value in values);selected.extend(values)
            raw_copy=folder/'requests'/original_raw.name;request_copy=folder/'requests'/original_request.name
            shutil.copy2(original_raw,raw_copy);shutil.copy2(original_request,request_copy)
            assert recipe.sha(raw_copy)==old['raw_sha256'] and recipe.sha(request_copy)==old['request_sha256']
            row=copy.deepcopy(old);row.update(raw=raw_copy.relative_to(ROOT).as_posix(),request_file=request_copy.relative_to(ROOT).as_posix(),inherited_from=dict(receipt=parent_path.relative_to(ROOT).as_posix(),request_index=old['index']))
            result['requests'].append(row);result['selectors'].append(copy.deepcopy(step));result['bytes']+=row['raw_bytes']
        assert len(selected)==72917 and parent['selectors'][-1]['lower']==15 and parent['selectors'][-1]['rows']<parent['selectors'][-1]['limit']
        result['selected']=len(selected);result['inherited_requests']=len(result['requests']);result['parent_failed_request']=dict(receipt=parent_path.relative_to(ROOT).as_posix(),index=parent['requests'][-1]['index'])
        upper=15;persist();print(json.dumps(dict(stage='recovered-verified-prefix',selected=len(selected),requests=len(result['requests']))),flush=True)
        for lower in [value for value in recipe.BANDS if value<15]:
            cursor=None
            while True:
                assert len(result['selectors'])<130,'Selection page budget exhausted.'
                remaining=recipe.LIMITS['rows']-len(selected);limit=min(remaining,recipe.SELECT_PAGE)
                row,raw=query('selection',recipe.selection_query(lower,upper,remaining,cursor),limit+1,'votable/td')
                values=transport.selection(raw,lower,upper,limit)
                assert not (seen & {value['source_id'] for value in values}),'Overlapping selection pages.'
                if selected and values:assert (-selected[-1]['parallax'],int(selected[-1]['source_id']))<(-values[0]['parallax'],int(values[0]['source_id']))
                seen.update(value['source_id'] for value in values);selected.extend(values)
                result['selectors'].append(dict(request_index=row['index'],lower=lower,upper=upper,remaining=remaining,limit=limit,cursor=cursor,rows=len(values)))
                result['selected']=len(selected);persist()
                if len(selected)%10000==0 or len(values)<limit:print(json.dumps(dict(stage='selection',lower=lower,selected=len(selected))),flush=True)
                if len(selected)==recipe.LIMITS['rows'] or len(values)<limit:break
                cursor=values[-1]
            if len(selected)==recipe.LIMITS['rows']:break
            upper=lower
        assert len(selected)==len(seen)==recipe.LIMITS['rows'],'Canonical selection has fewer than100k unique sources.'
        path=folder/'selected-identities.json';path.write_text(json.dumps(selected,separators=(',',':'))+'\n',encoding='utf8')
        result['selection_file']=path.relative_to(ROOT).as_posix();result['selection_sha256']=recipe.sha(path)
        with assembled.open('x',encoding='utf8',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=recipe.COLUMNS);writer.writeheader()
            for begin in range(0,len(selected),recipe.BATCH_SIZE):
                group=selected[begin:begin+recipe.BATCH_SIZE];identifiers=[value['source_id'] for value in group]
                row,raw=query('full',recipe.full_query(identifiers),len(group)+1,'CSV')
                values=transport.full_rows(raw,recipe.COLUMNS,identifiers)
                for value in group:
                    raw_row=values[value['source_id']]
                    adapter.parse_record(raw_row)
                    assert math.isclose(float(raw_row['parallax']),value['parallax'],rel_tol=5e-15,abs_tol=0),'Lite/full parallax differs.'
                    writer.writerow(raw_row)
                stream.flush();result['rows']+=len(group)
                result['batches'].append(dict(request_index=row['index'],first_ordinal=begin,rows=len(group)));persist()
                if result['rows']%10000==0:print(json.dumps(dict(stage='full-rows',rows=result['rows'])),flush=True)
        assert all(recipe.sha(ROOT/n)==v for n,v in sources.items()),'Acquisition sources changed.'
        destination=folder/'gaia-dr3.csv';assembled.replace(destination)
        result.update(completed=True,file=destination.relative_to(ROOT).as_posix(),sha256=recipe.sha(destination))
    except Exception:
        result['failure']=traceback.format_exc()
        if assembled.exists():result['partial']=dict(path=assembled.relative_to(ROOT).as_posix(),bytes=assembled.stat().st_size,sha256=recipe.sha(assembled))
    result['finished_utc']=now();persist();out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({key:result.get(key) for key in ['completed','selected','rows','bytes','sha256','failure']}),flush=True)
    return 0 if result['completed'] else 1


if __name__=='__main__':raise SystemExit(main())
