"""Build the already downloaded CEF127 official sample in a separate diagnostic directory."""
from pathlib import Path
import hashlib
import json
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
SDK=ROOT/'build/openspace/modules/webbrowser/ext/cef/cef_binary_127.3.5+g114ea2a+chromium-127.0.6533.120_windows64'
BUILD=ROOT/'output/cef-text-probe-build-v1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out=ROOT/'evidence/cef-text-probe-build-20261203c.json';assert not out.exists() and BUILD.exists()
    cmake=ROOT/'.tooling/python/Scripts/cmake.exe';commands=[]
    mt=sorted(Path('C:/Program Files (x86)/Windows Kits/10/bin').glob('*/x64/mt.exe'))[-1]
    artifact=BUILD/'tests/cefclient/Release/cefclient.exe'
    manifest=SDK/'tests/cefclient/win'
    argv=[str(mt),'-nologo','-manifest',str(manifest/'cefclient.exe.manifest'),str(manifest/'compatibility.manifest'),'-outputresource:'+str(artifact)+';#1']
    for attempt in range(1,6):
        result=subprocess.run(argv,capture_output=True,text=True)
        if result.returncode==0:break
        if attempt==5:raise RuntimeError(result.stdout+result.stderr)
        time.sleep(.5)
    commands.append(dict(name='retry_sample_manifest',argv=argv,attempts=attempt,returncode=result.returncode))
    for name,argv in [
        ('configure',[str(cmake),'-S',str(SDK),'-B',str(BUILD),'-G','Visual Studio 17 2022','-A','x64','-DCMAKE_POLICY_VERSION_MINIMUM=3.5','-DCMAKE_CXX_STANDARD=17','-DCMAKE_CXX_STANDARD_REQUIRED=ON']),
        ('build',[str(cmake),'--build',str(BUILD),'--config','Release','--target','cefclient','--parallel','6'])]:
        log=BUILD/(name+'-manifest-retry.log');start=time.monotonic()
        with log.open('wb') as stream:process=subprocess.run(argv,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT)
        row=dict(name=name,argv=argv,returncode=process.returncode,elapsed_seconds=time.monotonic()-start,log=log.relative_to(ROOT).as_posix(),sha256=sha(log));commands.append(row)
        if process.returncode:
            out.write_text(json.dumps(dict(accepted=False,completed=True,commands=commands,scope='Standalone official CEF sample only. No runtime, selection, owner session or scientific files modified.'),indent=2)+'\n',encoding='utf8')
            print(log.read_text(errors='replace')[-5000:],flush=True);return process.returncode
        print(name+' completed',flush=True)
    executable=BUILD/'tests/cefclient/Release/cefclient.exe';assert executable.is_file()
    proof=dict(accepted=True,completed=True,commands=commands,executable=executable.relative_to(ROOT).as_posix(),executable_sha256=sha(executable),
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),SDK/'include/cef_version.h',SDK/'CMakeLists.txt']},
        scope='Official CEF127 cefclient sample compiled from previously downloaded SDK, isolated output directory. Diagnostic only, no OpenSpace build/runtime/data/launcher edits, no new network download or native product acceptance.')
    out.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8');print(json.dumps(dict(accepted=True,executable=proof['executable'])),flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
