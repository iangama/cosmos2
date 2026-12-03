"""Read Chromium's own GPU/raster status without navigation or page mutation."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import time
import urllib.request

import psutil
from websockets.sync.client import connect

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert re.fullmatch('[a-z0-9-]{1,20}',args.label)
    out=ROOT/f'evidence/cef-renderer-observation-{args.label}.json';assert not out.exists()
    session=json.loads((ROOT/'output/session.json').read_text())
    process=psutil.Process(session['app']);assert process.is_running() and process.exe().lower().endswith('openspace.exe')
    version=json.load(urllib.request.urlopen('http://127.0.0.1:8088/json/version',timeout=5))
    with connect(version.pop('webSocketDebuggerUrl'),open_timeout=5,close_timeout=.2,max_size=1024*1024,ping_interval=None) as ws:
        ws.send(json.dumps(dict(id=1,method='SystemInfo.getInfo')))
        end=time.monotonic()+15
        while time.monotonic()<end:
            answer=json.loads(ws.recv(timeout=max(.1,end-time.monotonic())))
            if answer.get('id')==1:break
        else:raise TimeoutError('Chromium GPU observation')
    assert 'error' not in answer
    info=answer['result'];gpu=info['gpu']
    proof=dict(accepted=True,completed=True,session=session,process=dict(pid=process.pid,created=process.create_time(),exe=process.exe()),
        version=version,chromium=info,features=gpu['featureStatus'],renderer=gpu['auxAttributes'].get('glRenderer'),
        source_sha256={Path(__file__).relative_to(ROOT).as_posix():sha(Path(__file__))},
        scope='Read-only SystemInfo.getInfo on Chromium browser target. This measures browser compositor/raster flags separately from OpenSpace CEF shared-texture transfer. No visual or performance acceptance.')
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof[k] for k in ['accepted','features','renderer']},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
