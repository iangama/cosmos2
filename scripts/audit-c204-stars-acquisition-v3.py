"""Independently reconcile bounded TAP identity bands, full replies and the assembled100k CSV."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math
import traceback
import urllib.parse
import xml.etree.ElementTree as ET

import c204_stars_recipe_v4 as recipe

ROOT=recipe.ROOT


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    out=ROOT/f'evidence/c204-stars-acquisition-audit-{args.label}.json';assert not out.exists()
    answer=dict(accepted=False,completed=False)
    try:
        receipt_path=ROOT/f'evidence/c204-stars-acquisition-{args.label}.json';report=json.loads(receipt_path.read_text())
        assert report['completed'] and not report.get('failure') and report['rows']==report['selected']==100000
        assert report['generation']=='recovered-paged-identities-full-rows/0.3.0'
        assert all(recipe.sha(ROOT/name)==digest for name,digest in report['source_sha256'].items())
        folder=ROOT/f'output/c204-stars-acquisition-{args.label}'
        plan_path=ROOT/report['request'];assert recipe.sha(plan_path)==report['request_sha256']
        plan=json.loads(plan_path.read_text());assert plan['canonical_selection']==recipe.QUERY and plan['columns']==recipe.COLUMNS
        assert plan['bands']==recipe.BANDS and plan['batch_size']==1000 and plan['selection_page']==1000 and plan['maximum_selection_pages']==130 and plan['limits']==recipe.LIMITS
        schema_path=ROOT/'evidence/c204-stars-schema-20261127a.json';schema=json.loads(schema_path.read_text())
        assert schema['accepted'] and schema['completed'] and set(schema['columns'])==set(recipe.COLUMNS)
        assert all(recipe.sha(ROOT/name)==digest for name,digest in schema['source_sha256'].items())
        parent_path=ROOT/plan['parent_receipt'];assert recipe.sha(parent_path)==plan['parent_sha256']
        parent=json.loads(parent_path.read_text());assert parent['completed'] is False and parent['rows']==0
        assert report['inherited_requests']==len(parent['selectors']) and report['parent_failed_request']==dict(receipt=plan['parent_receipt'],index=parent['requests'][-1]['index'])
        assert len(parent['requests'])==report['inherited_requests']+1 and parent['requests'][-1]['raw_bytes']==0
        requests=report['requests'];raw_bytes=0
        for index,row in enumerate(requests):
            assert row['index']==index and row['http']['status']==200
            request_file=(ROOT/row['request_file']).resolve();raw=(ROOT/row['raw']).resolve()
            assert request_file.is_relative_to((folder/'requests').resolve()) and raw.is_relative_to((folder/'requests').resolve())
            assert recipe.sha(request_file)==row['request_sha256'] and recipe.sha(raw)==row['raw_sha256'] and raw.stat().st_size==row['raw_bytes']
            sent=json.loads(request_file.read_text());assert sent['parameters']==row['parameters'] and sent['index']==index
            assert hashlib.sha256(urllib.parse.urlencode(row['parameters']).encode()).hexdigest()==row['body_sha256']==sent['body_sha256']
            if index<report['inherited_requests']:
                old=parent['requests'][index]
                assert row['inherited_from']==dict(receipt=plan['parent_receipt'],request_index=index)
                assert row['raw_sha256']==old['raw_sha256'] and row['request_sha256']==old['request_sha256'] and row['parameters']==old['parameters']
                assert recipe.sha(ROOT/old['raw'])==row['raw_sha256'] and recipe.sha(ROOT/old['request_file'])==row['request_sha256']
            raw_bytes+=raw.stat().st_size
        assert raw_bytes==report['bytes']<=recipe.LIMITS['response_bytes']
        selected=[];seen=set();used=[];upper=None;previous=None;cursor=None;band_index=0
        assert 1<=len(report['selectors'])<=130
        for page_index,step in enumerate(report['selectors']):
            lower=recipe.BANDS[band_index];remaining=100000-len(selected);limit=min(1000,remaining);request=requests[step['request_index']];used.append(request['index'])
            assert step['lower']==lower and step['upper']==upper and step['remaining']==remaining and step['limit']==limit and step['cursor']==cursor and request['kind']=='selection'
            assert request['parameters']==dict(REQUEST='doQuery',LANG='ADQL',FORMAT='votable/td',MAXREC=str(limit+1),QUERY=recipe.selection_query(lower,upper,remaining,cursor))
            document=ET.fromstring((ROOT/request['raw']).read_bytes())
            resources=[node for node in document.iter() if node.tag.rsplit('}',1)[-1]=='RESOURCE' and node.get('type')=='results'];assert len(resources)==1
            statuses=[node.get('value') for node in resources[0].iter() if node.tag.rsplit('}',1)[-1]=='INFO' and node.get('name','').upper()=='QUERY_STATUS']
            assert statuses and all(value=='OK' for value in statuses),'Overflow/error or missing result status.'
            tables=[node for node in resources[0].iter() if node.tag.rsplit('}',1)[-1]=='TABLE'];assert len(tables)==1
            fields=[node for node in tables[0] if node.tag.rsplit('}',1)[-1]=='FIELD']
            assert [node.get('name') for node in fields]==['source_id','parallax'] and fields[0].get('datatype')=='long' and fields[1].get('unit')=='mas'
            data=[node for node in tables[0].iter() if node.tag.rsplit('}',1)[-1]=='TABLEDATA'];assert len(data)==1
            count=0
            for tr in data[0]:
                assert tr.tag.rsplit('}',1)[-1]=='TR' and len(tr)==2
                source,parallax=tr[0].text,float(tr[1].text)
                assert type(source) is str and source.isdecimal() and str(int(source))==source and 0<int(source)<2**63 and source not in seen
                assert math.isfinite(parallax) and lower<parallax and (upper is None or parallax<=upper)
                key=(-parallax,int(source));assert previous is None or previous<=key
                selected.append(dict(source_id=source,parallax=parallax));seen.add(source);previous=key;count+=1
            assert count==step['rows'] and count<=limit
            if count<limit:
                band_index+=1;upper=lower;cursor=None
            else:cursor=selected[-1]
            if page_index<len(report['selectors'])-1:assert len(selected)<100000 and band_index<len(recipe.BANDS),'Selection continued after the target or range ended.'
        assert len(selected)==len(seen)==100000
        selection_path=ROOT/report['selection_file'];assert recipe.sha(selection_path)==report['selection_sha256']
        assert json.loads(selection_path.read_text())==selected
        assembled=ROOT/report['file'];assert recipe.sha(assembled)==report['sha256']
        with assembled.open(encoding='utf-8-sig',newline='') as stream:
            assembled_rows=csv.DictReader(stream,strict=True);assert assembled_rows.fieldnames==recipe.COLUMNS
            count=0
            assert len(report['batches'])==100
            for batch_index,step in enumerate(report['batches']):
                first=batch_index*1000;group=selected[first:first+1000];ids=[value['source_id'] for value in group]
                assert step['first_ordinal']==first and step['rows']==len(group)
                request=requests[step['request_index']];used.append(request['index']);assert request['kind']=='full'
                assert request['parameters']==dict(REQUEST='doQuery',LANG='ADQL',FORMAT='CSV',MAXREC=str(len(group)+1),QUERY=recipe.full_query(ids))
                with (ROOT/request['raw']).open(encoding='utf-8-sig',newline='') as raw_stream:
                    reader=csv.DictReader(raw_stream,strict=True);assert reader.fieldnames==recipe.COLUMNS
                    rows=list(reader);assert len(rows)==len(group)
                by_id={row['source_id']:row for row in rows};assert len(by_id)==len(group) and set(by_id)==set(ids)
                for source in group:
                    row=by_id[source['source_id']];assert set(row)==set(recipe.COLUMNS) and all(type(value) is str for value in row.values())
                    assert row==next(assembled_rows),'An assembled field differs from its archived full response.'
                    assert math.isclose(float(row['parallax']),source['parallax'],rel_tol=5e-15,abs_tol=0)
                    assert float(row['parallax'])>5 and float(row['parallax_over_error'])>=50 and 0<float(row['ruwe'])<1.4 and row['astrometric_params_solved'] in {'31','95'} and row['phot_g_mean_mag']!=''
                    count+=1
            assert next(assembled_rows,None) is None and count==100000
        assert used==list(range(len(requests))),'A request was omitted, reordered or reinterpreted.'
        answer.update(accepted=True,completed=True,rows=count,selection_pages=len(report['selectors']),bands=band_index+1,batches=len(report['batches']),raw_response_bytes=raw_bytes,
            assembled_bytes=assembled.stat().st_size,assembled_sha256=recipe.sha(assembled),canonical_selection=recipe.QUERY,
            source_sha256=recipe.sources() | {p.relative_to(ROOT).as_posix():recipe.sha(p) for p in [Path(__file__),receipt_path,plan_path,schema_path,parent_path]},
            scope='Independent reconciliation of every identity band, TAP status/overflow, exact-ID full response and every assembled CSV field. Same100k canonical selection/33fields. No native/index/high-precision distance or performance acceptance.')
    except Exception:answer['failure']=traceback.format_exc()
    out.write_text(json.dumps(answer,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({key:answer.get(key) for key in ['accepted','completed','rows','selection_pages','bands','batches','raw_response_bytes','assembled_bytes','failure']}),flush=True)
    return 0 if answer['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
