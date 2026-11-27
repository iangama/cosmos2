"""Resume the already recorded Gaia TAP job with GET only; never create a duplicate."""
from pathlib import Path
import argparse
import datetime as dt
import json
import time
import traceback
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import c204_stars_recipe_v1 as recipe

ROOT = recipe.ROOT
ENDPOINT = 'https://gaia.ari.uni-heidelberg.de/tap/async'
now = lambda: dt.datetime.now(dt.timezone.utc).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    parser.add_argument('--previous-label', required=True)
    args = parser.parse_args()
    assert args.label and len(args.label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    assert args.previous_label and len(args.previous_label)<=20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.previous_label)
    previous_folder = ROOT/f'output/c204-stars-acquisition-{args.previous_label}'
    previous_receipt = ROOT/f'evidence/c204-stars-acquisition-{args.previous_label}.json'
    assert previous_receipt.exists(), 'Wait for the existing bounded executor to finish; do not compete with it.'
    previous = json.loads(previous_receipt.read_text())
    assert previous['completed'] is False, 'Use the completed acquisition instead of downloading it again.'
    previous_plan = json.loads((previous_folder/'request.json').read_text())
    assert previous_plan['parameters'] == recipe.PARAMETERS | dict(PHASE='RUN',EXECUTIONDURATION='600')
    assert all(recipe.sha(ROOT/name)==digest for name,digest in previous_plan['source_sha256'].items())
    folder = ROOT/f'output/c204-stars-acquisition-{args.label}' 
    out = ROOT/f'evidence/c204-stars-acquisition-{args.label}.json'
    assert not folder.exists() and not out.exists()
    folder.mkdir()
    sources = recipe.sources() | {p.relative_to(ROOT).as_posix(): recipe.sha(p) for p in
        [Path(__file__),ROOT/'C2-04-ESTRELAS-AQUISICAO-B-20261127.md',previous_receipt,previous_folder/'request.json',previous_folder/'job-created.xml']}
    parameters = recipe.PARAMETERS | dict(PHASE='RUN', EXECUTIONDURATION='600')
    plan = dict(endpoint=ENDPOINT, parameters=parameters, limits=recipe.LIMITS,
        source_sha256=sources, prepared_utc=now(), operation='resume-existing-job-GET-only', previous=previous_receipt.relative_to(ROOT).as_posix(), server_duration_s=600, local_wait_s=660, transfer_s=300)
    plan_path = folder/'request.json'
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    result = dict(completed=False, accepted=False, started_utc=now(), bytes=0, phases=[],
        request=plan_path.relative_to(ROOT).as_posix(), request_sha256=recipe.sha(plan_path), source_sha256=sources,
        scope='Raw asynchronous acquisition only, not catalog/science/UI admission; unchanged100k GaiaDR3 selection, no product/session mutation.')

    def persist():
        temporary = folder/'progress.tmp'
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
        temporary.replace(folder/'progress.json')

    def small(url, until=None):
        timeout=45 if until is None else min(45,max(.001,until-time.monotonic()))
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = response.read(2*2**20+1)
            assert len(body) <= 2*2**20, 'Unexpected TAP control response size.'
            return body

    path = folder/'gaia-dr3.csv.part'
    try:
        persist()
        job = previous['job_url']
        assert job.startswith(ENDPOINT+'/'), 'Unexpected existing job origin.'
        (folder/'job-created.xml').write_bytes((previous_folder/'job-created.xml').read_bytes())
        result['job_url'] = job
        result['previous_receipt'] = previous_receipt.relative_to(ROOT).as_posix()
        persist()
        print(json.dumps(dict(stage='async-resumed-existing-job', job_url=job)), flush=True)
        deadline = time.monotonic()+660
        while True:
            assert time.monotonic() < deadline, 'Async job observation deadline; preserve the existing job URL.'
            phase = small(job+'/phase',deadline).decode().strip()
            assert time.monotonic() < deadline, 'Async job observation deadline after phase response.'
            result['phases'].append(dict(utc=now(), phase=phase))
            persist()
            if phase == 'COMPLETED':
                break
            if phase in {'ERROR','ABORTED','UNKNOWN'}:
                (folder/'job-error.txt').write_bytes(small(job+'/error'))
                raise ValueError('Async TAP phase '+phase)
            assert phase in {'PENDING','QUEUED','EXECUTING','HELD','SUSPENDED'}, 'Unknown TAP phase '+phase
            time.sleep(min(5,max(0,deadline-time.monotonic())))
        body = small(job)
        (folder/'job-completed.xml').write_bytes(body)
        document = ET.fromstring(body)
        links = [e.get('{http://www.w3.org/1999/xlink}href') for e in document.iter()
                 if e.tag.rsplit('}',1)[-1]=='result' and e.get('id')=='result']
        assert len(links)==1 and links[0], 'One completed TAP result required.'
        url = urllib.parse.urljoin(job+'/', links[0])
        assert url.startswith(ENDPOINT+'/'), 'Unexpected result origin.'
        result['result_url'] = url
        persist()
        began = time.monotonic()
        with urllib.request.urlopen(url, timeout=60) as response, path.open('xb') as stream:
            result['http'] = dict(status=response.status, url=response.url, headers=dict(response.headers))
            assert response.status == 200 and response.headers.get_content_type() == 'text/csv'
            while True:
                assert time.monotonic()-began < 300, 'Transfer wall deadline.'
                chunk = response.read(256*1024)
                if not chunk:
                    break
                result['bytes'] += len(chunk)
                assert result['bytes'] <= recipe.LIMITS['response_bytes'], 'Raw catalog byte budget exceeded.'
                stream.write(chunk)
        assert time.monotonic()-began < 300, 'Transfer deadline after final read.'
        assert path.stat().st_size == result['bytes'] > 0
        assert all(recipe.sha(ROOT/name) == digest for name,digest in sources.items())
        destination = folder/'gaia-dr3.csv'
        path.replace(destination)
        result.update(completed=True, file=destination.relative_to(ROOT).as_posix(), sha256=recipe.sha(destination))
    except Exception:
        result['failure'] = traceback.format_exc()
        if path.exists():
            result['partial'] = dict(path=path.relative_to(ROOT).as_posix(), bytes=path.stat().st_size, sha256=recipe.sha(path))
    result['finished_utc'] = now()
    persist()
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({key:result.get(key) for key in ['completed','accepted','bytes','sha256','failure']}), flush=True)
    return 0 if result['completed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
