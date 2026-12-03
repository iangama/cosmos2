"""Isolated official CEF127 OSR document; scripted states are diagnostics, not owner acceptance."""
from pathlib import Path
import argparse
import base64
import ctypes
from ctypes import wintypes
import hashlib
import json
import re
import subprocess
import time
import traceback
import urllib.request

from websockets.sync.client import connect
from cef_page_v2 import Page
from PIL import ImageGrab
from ordinary_native_input_v9 import NativeInput, user

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


class DiagnosticWindow(NativeInput):
    def focus(self):pass


class DiagnosticPage(Page):
    def __init__(self,url):
        end=time.monotonic()+45
        while True:
            try:
                targets=json.load(urllib.request.urlopen('http://127.0.0.1:8089/json/list',timeout=2))
                target=next(t for t in targets if t['url']==url)
                assert ':8089/' in target['webSocketDebuggerUrl']
                self.ws=connect(target['webSocketDebuggerUrl'],open_timeout=3,close_timeout=.2,max_size=32*1024*1024,ping_interval=None)
                self.serial,self.events,self.handlers=0,[],{}
                self.call('Runtime.enable');self.call('Network.enable')
                self.wait_for_function('typeof probe==="function"',timeout=10000)
                break
            except (OSError,StopIteration,TimeoutError):
                assert time.monotonic()<end,'Isolated CEF document startup timed out';time.sleep(.2)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);parser.add_argument('--alloy',action='store_true');args=parser.parse_args()
    assert re.fullmatch('[a-z0-9-]{1,20}',args.label)
    out=ROOT/f'evidence/cef-text-probe-{args.label}.json';folder=ROOT/f'output/cef-text-probe-{args.label}'
    assert not out.exists() and not folder.exists();folder.mkdir()
    build_path=ROOT/'evidence/cef-text-probe-build-20261203d.json';build=json.loads(build_path.read_text());assert build['accepted']
    executable=ROOT/build['executable'];assert sha(executable)==build['executable_sha256']
    source=ROOT/'output/cef-text-probe-source-v2/probe.html'
    preparation=ROOT/'output/cef-text-probe-source-v2/preparation.json';prepared=json.loads(preparation.read_text())
    assert sha(source)==prepared['generated_sha256']
    guarded=[ROOT/'config/local-working-product.json',ROOT/'output/session.json',ROOT/'output/original-flow-hotfix-product0.31.1/gravity-sessions/latest.json',ROOT/'output/original-flow-hotfix-product0.31.1/navigation/favorites.json']
    protected={p.relative_to(ROOT).as_posix():sha(p) for p in guarded}
    proof=dict(accepted=False,completed=False,visual_accepted=False,captures=[],states=[],protected_sha256=protected,
        scope='Only isolated official CEF127 sample OSR painting of frozen0322 HTML/CSS. Scripted states/font variants, no scientific backend or owner input path. No product acceptance.')
    process=None;page=None;native=None
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        argv=[str(executable),'--url='+source.as_uri(),'--off-screen-rendering-enabled','--transparent-painting-enabled',
            '--window-size=1440,900','--remote-debugging-port=8089','--no-sandbox','--no-activate',
            '--cache-path='+str(folder/'cache'),'--disable-background-networking','--proxy-server=http://127.0.0.1:9']
        if args.alloy:argv.append('--disable-chrome-runtime')
        proof['argv']=argv;save()
        with (folder/'sample.log').open('wb') as stream:
            process=subprocess.Popen(argv,cwd=executable.parent,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT)
        proof['pid']=process.pid;save()
        page=DiagnosticPage(source.as_uri())
        native=DiagnosticWindow(process.pid)
        user.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
        user.SetWindowPos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
        rectangle=wintypes.RECT();assert user.GetWindowRect(native.hwnd,ctypes.byref(rectangle))
        current_size=page.evaluate('[innerWidth,innerHeight,devicePixelRatio]');proof['initial_metrics']=current_size
        assert user.SetWindowPos(native.hwnd,None,60,50,rectangle.right-rectangle.left+round((1440-current_size[0])*current_size[2]),rectangle.bottom-rectangle.top+round((900-current_size[1])*current_size[2]),0x10)
        time.sleep(.7)
        proof['viewport']=page.evaluate('[innerWidth,innerHeight,devicePixelRatio]');save()
        assert proof['viewport'][0]>=1100 and proof['viewport'][1]>=700,proof['viewport']
        # The no-activate diagnostic window is resized without focus or owner input.
        for variant in ['transform']:
            for state in ['visible','hidden','visible-again','restored']:
                reading=page.evaluate('probe(1.5,'+json.dumps(state)+','+json.dumps(variant)+')')
                time.sleep(1)
                left,top,width,height=native.bounds()
                native_path=folder/(variant+'-'+state+'-native-before.png');ImageGrab.grab(bbox=(left,top,left+width,top+height),all_screens=True).save(native_path)
                proof['captures'].append(dict(path=native_path.relative_to(ROOT).as_posix(),sha256=sha(native_path),method='Unedited actual diagnostic client-area Windows capture; window raised without activation'))
                result=page.call('Page.captureScreenshot',dict(format='png',fromSurface=True,captureBeyondViewport=False))
                path=folder/(variant+'-'+state+'.png');path.write_bytes(base64.b64decode(result['data'],validate=True))
                proof['states'].append(reading);proof['captures'].append(dict(path=path.relative_to(ROOT).as_posix(),sha256=sha(path),method='Unedited isolated CEF CDP bitmap'))
                native_path=folder/(variant+'-'+state+'-native-after.png');ImageGrab.grab(bbox=(left,top,left+width,top+height),all_screens=True).save(native_path)
                proof['captures'].append(dict(path=native_path.relative_to(ROOT).as_posix(),sha256=sha(native_path),method='Unedited actual diagnostic client-area Windows capture after CEF capture'));save()
        assert all(sha(ROOT/n)==s for n,s in protected.items())
        proof.update(accepted=True,completed=True,source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),build_path,preparation,source]})
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if page is not None:
            try:page.call('Browser.close')
            except Exception:proof['close_response']='Browser target disconnected or close unsupported; waiting for owned diagnostic process.'
            try:page.ws.close()
            except Exception:pass
        if native is not None:
            user.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
            user.PostMessageW(native.hwnd,0x10,0,0)
        if process is not None:
            try:proof['sample_exit']=process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.terminate();proof['sample_exit']=process.wait(timeout=10);proof['owned_sample_terminated']=True
        proof['owner_bytes_preserved']=all(sha(ROOT/n)==s for n,s in protected.items())
        assert proof['owner_bytes_preserved']
        save()
    print(json.dumps({k:proof.get(k) for k in ['accepted','completed','visual_accepted','sample_exit','failure']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
