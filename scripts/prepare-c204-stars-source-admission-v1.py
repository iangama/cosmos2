"""Reconcile service schema and server-echoed query before admitting any index."""
from pathlib import Path
import argparse
import csv
import json
import traceback
import xml.etree.ElementTree as ET

import c204_stars_recipe_v1 as recipe

ROOT = recipe.ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    parser.add_argument('--acquisition-label', required=True)
    args = parser.parse_args()
    for label in [args.label,args.acquisition_label]:
        assert label and len(label)<=20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in label)
    out = ROOT/f'evidence/c204-stars-source-admission-{args.label}.json'
    assert not out.exists()
    result = dict(accepted=False,completed=False)
    try:
        schema_path = ROOT/'evidence/c204-stars-schema-20261127a.json'
        schema = json.loads(schema_path.read_text())
        assert schema['accepted'] and schema['completed']
        assert all(recipe.sha(ROOT/name)==digest for name,digest in schema['source_sha256'].items())
        csv_path = ROOT/'output/c204-stars-schema-20261127a/schema.csv'
        assert recipe.sha(csv_path)==schema['raw_sha256']
        with csv_path.open(encoding='utf-8-sig',newline='') as stream:
            columns = {row['column_name']:row for row in csv.DictReader(stream,strict=True)}
        assert columns==schema['columns'] and set(columns)==set(recipe.COLUMNS)
        folder = ROOT/f'output/c204-stars-acquisition-{args.acquisition_label}'
        request_path = folder/'request.json'
        request = json.loads(request_path.read_text())
        assert all(recipe.sha(ROOT/name)==digest for name,digest in request['source_sha256'].items())
        assert request['parameters']==recipe.PARAMETERS | dict(PHASE='RUN',EXECUTIONDURATION='600')
        xml_path = folder/'job-created.xml'
        document = ET.fromstring(xml_path.read_bytes())
        parameters = {element.get('id').upper():element.text for element in document.iter()
                      if element.tag.rsplit('}',1)[-1]=='parameter'}
        assert all(parameters[key]==value for key,value in recipe.PARAMETERS.items())
        assert next(e.text for e in document.iter() if e.tag.rsplit('}',1)[-1]=='executionDuration')=='600'
        job_url = json.loads((folder/'progress.json').read_text())['job_url']
        assert job_url.startswith('https://gaia.ari.uni-heidelberg.de/tap/async/')
        files = [Path(__file__),schema_path,csv_path,request_path,xml_path]
        result.update(accepted=True,completed=True,columns_count=len(columns),job_url=job_url,server_parameters=parameters,
            source_sha256=recipe.sources() | {path.relative_to(ROOT).as_posix():recipe.sha(path) for path in files},
            correction='Original schema receipt scope says32columns in prose; its actual criterion/data contain33 and are preserved. This receipt records the measured33.',
            scope='Metadata/query admission only: service units and64bit IDs, exact33columns, server echo of the unchanged GaiaDR3 selection and600s job budget. No completed data/index/native journey admission.')
    except Exception:
        result['failure']=traceback.format_exc()
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({key:result.get(key) for key in ['accepted','completed','columns_count','failure']}),flush=True)
    return 0 if result['accepted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
