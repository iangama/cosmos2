"""Acquire one official stable prebuilt CEF demo for isolated repaint comparison."""
from pathlib import Path
import hashlib
import json
import os
import tarfile
import urllib.parse
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.tooling/cef-text-clients'
OUT=ROOT/'evidence/cef-client-acquisition-20261203a.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert not OUT.exists()
    url='https://cef-builds.spotifycdn.com/index.json'
    with urllib.request.urlopen(url,timeout=45) as response:raw=response.read(12*1024*1024)
    feed=json.loads(raw)
    versions=[v for v in feed['windows64']['versions'] if v.get('channel')=='stable' and any(f['type']=='client' for f in v['files'])]
    version=max(versions,key=lambda v:tuple(map(int,v['chromium_version'].split('.'))))
    item=next(f for f in version['files'] if f['type']=='client')
    assert 128<=int(version['chromium_version'].split('.')[0])<=200 and item['size']<256*1024*1024
    name=item['name'];assert name==Path(name).name and name.endswith('_windows64_client.tar.bz2')
    DEST.mkdir(parents=True,exist_ok=True);archive=DEST/name;partial=archive.with_suffix('.partial')
    download='https://cef-builds.spotifycdn.com/'+urllib.parse.quote(name)
    if not archive.exists():
        received=0
        with urllib.request.urlopen(download,timeout=60) as response,partial.open('wb') as stream:
            while True:
                block=response.read(1024*1024)
                if not block:break
                stream.write(block);received+=len(block);assert received<=item['size']
                if received%(32*1024*1024)==0:print('CEF demo downloaded '+str(received//(1024*1024))+' MiB',flush=True)
            stream.flush();os.fsync(stream.fileno())
        assert received==item['size'];partial.replace(archive)
    assert archive.stat().st_size==item['size']
    digest=hashlib.sha1()
    with archive.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    assert digest.hexdigest()==item['sha1'],'Official publisher checksum mismatch'
    target=DEST/('client-'+version['chromium_version']);assert not target.exists();target.mkdir()
    with tarfile.open(archive) as bundle:
        members=bundle.getmembers();assert sum(m.size for m in members)<1536*1024*1024
        for member in members:
            p=Path(member.name);assert not p.is_absolute() and '..' not in p.parts and (member.isfile() or member.isdir())
        bundle.extractall(target,filter='data')
    executables=list(target.rglob('cefclient.exe'));assert len(executables)==1
    executable=executables[0];assert (executable.parent/'libcef.dll').exists()
    proof=dict(accepted=True,completed=True,index_url=url,index_sha256=hashlib.sha256(raw).hexdigest(),publisher_version=version,
        download_url=download,publisher_sha1=item['sha1'],archive_sha256=sha(archive),bytes=item['size'],
        executable=executable.relative_to(ROOT).as_posix(),executable_sha256=sha(executable),
        libcef_sha256=sha(executable.parent/'libcef.dll'),script_sha256=sha(Path(__file__)),
        scope='Official prebuilt Windows64 stable CEF demo, publisher checksum verified, isolated .tooling directory. Comparison only; no OpenSpace source/build/runtime/product/dependency upgrade or new scientific acceptance.')
    OUT.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(accepted=True,version=version['cef_version'],bytes=item['size'],executable=proof['executable'])),flush=True)


if __name__=='__main__':main()
