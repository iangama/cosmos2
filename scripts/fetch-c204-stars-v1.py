"""Fetch the sealed100k GaiaDR3 subset into its own namespace; preserve failures."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import time
import traceback
import urllib.parse
import urllib.request

import c204_stars_recipe_v1 as recipe

ROOT = recipe.ROOT
now = lambda: dt.datetime.now(dt.timezone.utc).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label and len(args.label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    folder = ROOT/f'output/c204-stars-acquisition-{args.label}'
    out = ROOT/f'evidence/c204-stars-acquisition-{args.label}.json'
    assert not folder.exists() and not out.exists()
    folder.mkdir()
    sources = recipe.sources() | {Path(__file__).relative_to(ROOT).as_posix(): recipe.sha(Path(__file__))}
    plan = dict(endpoint=recipe.ENDPOINT, parameters=recipe.PARAMETERS, limits=recipe.LIMITS,
                source_sha256=sources, prepared_utc=now())
    plan_path = folder/'request.json'
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    result = dict(completed=False, accepted=False, started_utc=now(), bytes=0,
        request=plan_path.relative_to(ROOT).as_posix(), request_sha256=recipe.sha(plan_path), source_sha256=sources,
        scope='Raw acquisition only, not catalog/science/UI admission. Frozen GaiaDR3 subset via institutional ARI TAP; no current product/session mutation.')
    path = folder/'gaia-dr3.csv.part'
    began = time.monotonic()
    try:
        data = urllib.parse.urlencode(recipe.PARAMETERS).encode()
        request = urllib.request.Request(recipe.ENDPOINT, data=data, headers={'User-Agent':'Cosmos2-local-catalogue/0.1'})
        with urllib.request.urlopen(request, timeout=180) as response, path.open('xb') as stream:
            result['http'] = dict(status=response.status, url=response.url, headers=dict(response.headers))
            assert response.status == 200 and response.headers.get_content_type() == 'text/csv'
            while True:
                assert time.monotonic()-began < 300, 'Acquisition wall deadline.'
                chunk = response.read(256*1024)
                if not chunk:
                    break
                result['bytes'] += len(chunk)
                assert result['bytes'] <= recipe.LIMITS['response_bytes'], 'Raw catalog byte budget exceeded.'
                stream.write(chunk)
        assert path.stat().st_size == result['bytes'] > 0
        assert all(recipe.sha(ROOT/name) == digest for name, digest in sources.items())
        destination = folder/'gaia-dr3.csv'
        path.replace(destination)
        result.update(completed=True, file=destination.relative_to(ROOT).as_posix(), sha256=recipe.sha(destination))
    except Exception:
        result['failure'] = traceback.format_exc()
        if path.exists():
            result['partial'] = dict(path=path.relative_to(ROOT).as_posix(), bytes=path.stat().st_size, sha256=recipe.sha(path))
    result['finished_utc'] = now()
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({key: result.get(key) for key in ['completed','accepted','bytes','sha256','failure']}), flush=True)
    return 0 if result['completed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
