"""Standalone CEF repaint with genuine mouse and Windows screenshots, no CDP connection."""
from pathlib import Path
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import subprocess
import time

import psutil
from ordinary_native_input_v9 import NativeInput,user

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'output/cef-text-ordinary-mouse-20261203a'
RECEIPT=ROOT/'evidence/cef-text-ordinary-mouse-20261203a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


class ProbeInput(NativeInput):
    def focus(self):
        if user.GetForegroundWindow()!=self.hwnd:super().focus()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['open','click','capture','close'])
    parser.add_argument('--client-receipt',default='evidence/cef-text-probe-build-20261203d.json');parser.add_argument('--flag',choices=['disable-partial-raster','disable-skia-runtime-opts','disable-lcd-text']);parser.add_argument('--run',required=True);parser.add_argument('--variant',choices=['original','nodes','opaque','noshaping'],default='original');parser.add_argument('--label');parser.add_argument('--x',type=int);parser.add_argument('--y',type=int);args=parser.parse_args()
    global FOLDER,RECEIPT
    assert args.run and len(args.run)<=20 and all(c.isalnum() or c=='-' for c in args.run)
    FOLDER=ROOT/('output/cef-text-ordinary-mouse-'+args.run);RECEIPT=ROOT/('evidence/cef-text-ordinary-mouse-'+args.run+'.json')
    if args.action=='open':
        assert not FOLDER.exists() and not RECEIPT.exists();FOLDER.mkdir()
        original=ROOT/'output/cef-text-probe-source-v1/probe.html';html=original.read_text()
        events='''document.getElementById('gaia-layer-visible').onchange=e=>probe(1.5,e.target.checked?'visible-again':'hidden');
document.getElementById('gaia-layer-restore').onclick=()=>probe(1.5,'restored');
document.getElementById('gaia-layer-load').onclick=()=>probe(1.5,'visible');
'''
        if args.variant=='nodes':
            events+="""const bareProbe=window.probe;
+window.probe=function(...args){const result=bareProbe(...args),summary=document.querySelector('#gaia-layer-panel summary');
+let name=document.getElementById('probe-summary-name');
+if(!name){const old=[...summary.childNodes].find(n=>n.nodeType===3);name=document.createElement('span');name.id='probe-summary-name';name.textContent=old.textContent;old.replaceWith(name);}
+for(const id of ['gaia-layer-status','gaia-layer-badge','probe-summary-name']){const e=document.getElementById(id),fresh=document.createElement('span');fresh.textContent=e.textContent;e.replaceChildren(fresh);}
+return result;};
+""".replace('\n+','\n')
        elif args.variant in ['opaque','noshaping']:
            css='body{background:#02090e!important}' if args.variant=='opaque' else '#gaia-layer-panel,#gaia-layer-panel *{font-kerning:none;font-variant-ligatures:none;text-rendering:geometricPrecision}'
            events+='const paintStyle=document.createElement("style");paintStyle.textContent='+json.dumps(css)+';document.head.append(paintStyle);\n'
        html=html.replace("probe(1.5,'visible');",events+"probe(1.5,'visible');")
        source=FOLDER/'probe.html';source.write_text(html,encoding='utf8')
        client_receipt=(ROOT/args.client_receipt).resolve();assert client_receipt.is_relative_to(ROOT/'evidence')
        build=json.loads(client_receipt.read_text());assert build['accepted']
        executable=ROOT/build['executable'];assert sha(executable)==build['executable_sha256']
        protected={n:sha(ROOT/n) for n in ['config/local-working-product.json','output/session.json','output/original-flow-hotfix-product0.31.1/gravity-sessions/latest.json','output/original-flow-hotfix-product0.31.1/navigation/favorites.json']}
        argv=[str(executable),'--url='+source.as_uri(),'--off-screen-rendering-enabled','--transparent-painting-enabled',
            '--no-sandbox','--off-screen-frame-rate=60','--cache-path='+str(FOLDER/'cache'),'--disable-background-networking','--proxy-server=http://127.0.0.1:9']
        if args.flag:argv.append('--'+args.flag)
        assert all('debugging' not in s for s in argv)
        with (FOLDER/'sample.log').open('wb') as stream:
            process=subprocess.Popen(argv,cwd=executable.parent,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,
                creationflags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP)
        proof=dict(accepted=False,completed=False,visual_accepted=False,pid=process.pid,created=psutil.Process(process.pid).create_time(),
            executable=str(executable),argv=argv,variant=args.variant,actions=[],captures=[],protected_sha256=protected,
            source_sha256={original.relative_to(ROOT).as_posix():sha(original),source.relative_to(ROOT).as_posix():sha(source),Path(__file__).relative_to(ROOT).as_posix():sha(Path(__file__))},
            scope='Official standalone CEF127, original CSS and frozen fake layer states with normal HTML onclick listeners. Windows input/screenshots only; no CDP connection, JS injection, scientific backend or owner product acceptance.')
        RECEIPT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        end=time.monotonic()+30
        while True:
            try:window=ProbeInput(process.pid);break
            except AssertionError:
                assert time.monotonic()<end;time.sleep(.1)
        user.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
        user.SetWindowPos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
        rect=wintypes.RECT();assert user.GetWindowRect(window.hwnd,ctypes.byref(rect));_,_,cw,ch=window.bounds()
        assert user.SetWindowPos(window.hwnd,None,60,50,rect.right-rect.left+1440-cw,rect.bottom-rect.top+924-ch,0x10)
        time.sleep(2);args.label='initial-visible'
    else:
        proof=json.loads(RECEIPT.read_text());process=psutil.Process(proof['pid'])
        assert process.create_time()==proof['created'] and process.exe()==proof['executable']
        assert all(sha(ROOT/n)==s for n,s in proof['protected_sha256'].items())
        window=ProbeInput(process.pid)
        if args.action=='click':
            assert args.x is not None and args.y is not None and args.label
            window.click_at(args.x,args.y,label=args.label);time.sleep(1.2)
        elif args.action=='close':
            window.key(115,alt=True);proof['sample_exit']=process.wait(timeout=30)
            assert proof['sample_exit']==0;proof.update(accepted=True,completed=True)
    proof['actions']+=window.actions
    if args.action!='close':
        assert args.label and all(c.isalnum() or c=='-' for c in args.label)
        target=FOLDER/(args.label+'.png');assert not target.exists()
        row=window.capture(target);row.update(path=target.relative_to(ROOT).as_posix(),sha256=sha(target));proof['captures'].append(row)
    proof['owner_bytes_preserved']=all(sha(ROOT/n)==s for n,s in proof['protected_sha256'].items());assert proof['owner_bytes_preserved']
    RECEIPT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(action=args.action,pid=proof['pid'],accepted=proof['accepted'],completed=proof['completed'],capture=proof['captures'][-1]['path'] if proof['captures'] else None)),flush=True)


if __name__=='__main__':main()
