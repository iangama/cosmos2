"""Local 0.36.1 archive. Copy only explicitly selected sources and evidence. Never push."""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
import os
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT.parent / 'cosmos2-github-snapshot-20261103'
PREVIOUS = 'fbf56cc80c46079ad3fd44b2716aa55a3319cf67'
PRIVATE_INDEX = 'data/stars-gaia-dr3/catalogue.sqlite3'
VERSIONS = ['0.33.1','0.33.2','0.33.3','0.34.0','0.34.1','0.35.0','0.36.0','0.36.1']
PRODUCT = 'output/original-flow-hotfix-product0.36.1'
INVENTORY = 'snapshot-inventory.json'

def require(cond, detail):
    if not cond:
        raise ValueError(detail)

def digest(path):
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def git(*args):
    return subprocess.check_output(['git', *args], cwd=TARGET)

def read(path):
    return json.loads(path.read_bytes())

def selection():
    names = set()
    def add(p):
        rel = p.relative_to(ROOT)
        require('..' not in rel.parts and p.is_file() and not p.is_symlink(), p)
        require(not any(x in ('user','__pycache__','gravity-sessions','navigation','.git','.tooling')
                        or x.startswith('.runtime') or x.endswith('-preservation') for x in rel.parts), p)
        require(p.suffix.lower() in ('.py','.js','.cjs','.txt','.md','.json','.png','.jpg','.css','.asset',
                '.csv','.html','.cmd','.in'), p)
        names.add(rel.as_posix())
    for n in ('README.md','README-20261126.md','SNAPSHOT-GITHUB.md','SNAPSHOT-GITHUB-20261126.md',
              'LABORATORIO-CRIATIVO.md','Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd',
              'config/local-working-product.json','portfolio/gerar.py','portfolio/pagina.html.in',
              'portfolio/Cosmos2.html','scripts/sync-github-source-snapshot-v59.py',
              'evidence/github-source-local-20261203c.json','scripts/laboratory_input.py'):
        add(ROOT/n)
    for pat in ('scripts/*laboratory*.py','scripts/*laboratory*.cjs','scripts/*working-cosmos2-v19.py',
                'scripts/*working-cosmos2-v20.py','evidence/*laboratory*202612*.json',
                'output/creative-laboratory-*-staging/preparation.json'):
        for p in ROOT.glob(pat):
            add(p)
    for folder in ROOT.glob('scripts/creative-laboratory*'):
        if folder.is_dir():
            for f in folder.rglob('*'):
                if f.is_file() and '__pycache__' not in f.parts:
                    add(f)
    # Only test output in named folders. Do not follow paths from JSON into the live session.
    for pat in ('native-creative-laboratory-202612*','native-laboratory-*-202612*',
                'creative-laboratory-ui-202612*','laboratory-reference-journey-202612*',
                'creative-laboratory-review-202612*','laboratory-archived-comparison-202612*'):
        for f in ROOT.glob('output/'+pat+'/*.png'):
            add(f)
    require(read(ROOT/'config/local-working-product.json')['product']==PRODUCT, 'Unexpected product')
    parent = ROOT/'output/original-flow-hotfix-product0.33.0'
    for version in VERSIONS:
        product=ROOT/('output/original-flow-hotfix-product'+version)
        manifest=product/'build-manifest.json'
        m=read(manifest)
        require(m['candidate']==version and ROOT/m['parent_product']==parent,manifest)
        require(digest(parent/'build-manifest.json')==m['parent_manifest_sha256'],parent)
        add(manifest)
        for name in m['files_sha256']:
            require(name.startswith(('app/','data/')),name)
            if name!=PRIVATE_INDEX:
                add(product/name)
        parent=product
    for n,d in m['admissions_sha256'].items():
        require(n.startswith('evidence/') and digest(ROOT/n)==d,n)
        add(ROOT/n)
    require(len(m['files_sha256'])==300 and len(m['admissions_sha256'])==34, 'Wrong manifest')
    return sorted(names)

def verify_git(names, records, commit=None):
    groups=defaultdict(list)
    rows=git('ls-tree','-r','-z',commit) if commit else git('ls-files','--stage','-z')
    for row in rows.rstrip(b'\0').split(b'\0'):
        meta,k=row.split(b'\t',1)
        n=k.decode()
        if n in names:
            groups[meta.split()[2 if commit else 1]].append(n)
    require(sum(map(len,groups.values()))==len(names),'Missing files in git')
    with subprocess.Popen(['git','cat-file','--batch'],cwd=TARGET,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for oid,paths in groups.items():
            proc.stdin.write(oid+b'\n')
            proc.stdin.flush()
            header=proc.stdout.readline().split()
            require(header[:2]==[oid,b'blob'],oid)
            buf=proc.stdout.read(int(header[2]))
            require(proc.stdout.read(1)==b'\n',oid)
            h=sha256(buf).hexdigest()
            for n in paths:
                require(h==records[n]['sha256'] and len(buf)==records[n]['bytes'],n)
        proc.stdin.close()
        require(proc.wait()==0, 'git cat-file')
    return len(groups)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step',choices=('prepare','commit'))
    args=parser.parse_args()
    os.chdir(ROOT)
    require(git('rev-parse','HEAD').strip().decode()==PREVIOUS,'Different Git base')
    require(git('config','core.hooksPath').strip()==b'.githooks','Missing Git hooks')
    for mode in ['--pending','--history']:
        subprocess.run(['python3','scripts/verify-github-authorship.py',mode],cwd=TARGET,check=True)
    inv=TARGET/INVENTORY
    prev=git('show',PREVIOUS+':'+INVENTORY)
    require(sha256(prev).hexdigest()==read(ROOT/'evidence/github-source-local-20261203c.json')['inventory_sha256'],inv)
    data=json.loads(prev)
    old={r['path']:r for r in data['files']}
    plan=ROOT/'output/portfolio-0361-v59.json'
    receipt=ROOT/'evidence/github-source-local-20261213a.json'
    require(not receipt.exists(),receipt)
    if args.step=='prepare':
        require(not git('diff','--cached','--name-only'), 'Index has pending changes')
        require(inv.read_bytes()==prev, 'Edited inventory')
        names=selection()
        print('Selected',len(names),flush=True)
        manifests={}
        for v in VERSIONS:
            base='output/original-flow-hotfix-product'+v+'/'
            d=read(ROOT/(base+'build-manifest.json'))
            manifests.update({base+n:h for n,h in d['files_sha256'].items() if n!=PRIVATE_INDEX})
        def prepare(n):
            src,tgt=ROOT/n,TARGET/n
            raw=src.read_bytes()
            h=sha256(raw).hexdigest()
            if n in manifests:
                require(h==manifests[n],n)
            if n.endswith('.json'):
                json.loads(raw)
            if n.endswith('.png'):
                require(raw.endswith(b'IEND\xaeB\x60\x82'),n)
            if n.endswith(('.json','.py','.js','.cjs','.cmd','.md')):
                require(not re.search(rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|gh[pousr]_[0-9A-Za-z]{32,}|github_pat_[0-9A-Za-z_]{50,}',raw),n)
            if n in old:
                require(tgt.is_file() and digest(tgt)==old[n]['sha256'], 'Edited file: '+n)
            elif tgt.exists():
                require(tgt.is_file() and digest(tgt)==h,'Unexpected local file: '+n)
            return dict(path=n,bytes=len(raw),sha256=h)
        with ThreadPoolExecutor(8) as pool:
            prepared=list(pool.map(prepare,names))
        changed={r['path']:r for r in prepared if r!=old.get(r['path'])}
        def copy(n):
            src,tgt=ROOT/n,TARGET/n
            tgt.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src,tgt)
            require(digest(tgt)==changed[n]['sha256'],n)
        print('Copying',len(changed),flush=True)
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(copy,changed))
        for r in prepared:
            old[r['path']]=r
        data['files']=[old[n] for n in sorted(old)]
        inv.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        paths=list(changed)+[INVENTORY]
        pathfile=ROOT/'output/portfolio-0361-v59-paths.nul'
        pathfile.write_bytes(b'\0'.join(n.encode() for n in paths)+b'\0')
        plan.write_text(json.dumps(dict(paths=paths,selected=len(names),files=len(old),inventory=digest(inv))))
        git('--literal-pathspecs','add','-f','--pathspec-from-file='+str(pathfile),'--pathspec-file-nul')
    info=read(plan)
    names=set(info['paths'])
    require(set(git('diff','--cached','--name-only','-z').decode().rstrip('\0').split('\0'))==names,'Unexpected staged paths')
    require(digest(inv)==info['inventory'],inv)
    records={r['path']:r for r in read(inv)['files']}
    records[INVENTORY]=dict(sha256=info['inventory'],bytes=inv.stat().st_size)
    count=verify_git(names,records)
    print('Verified',len(names),'paths,',count,'unique git objects',flush=True)
    if args.step=='commit':
        require(all(digest(ROOT/n)==records[n]['sha256'] for n in names if n!=INVENTORY),'Source was changed during review')
        git('-c','gc.auto=0','commit','--quiet','-m','Preserva o laboratório 0.36.1 e a demonstração orbital offline do Cosmos 2')
        subprocess.run(['python3','scripts/verify-github-authorship.py','--history'],cwd=TARGET,check=True)
        head=git('rev-parse','HEAD').strip().decode()
        require(git('rev-parse','HEAD^').strip().decode()==PREVIOUS,head)
        require(verify_git(names,records,head)==count,head)
        result=dict(accepted=True,completed=True,revision='v59',candidate='0.36.1',commit=head,
                    previous=PREVIOUS,files=info['files'],selected=info['selected'],changed=len(names)-1,
                    verified_staged_blobs=count,inventory_sha256=info['inventory'],script_sha256=digest(Path(__file__)),
                    published=False,scope='Local Git backup with portfolio. No live saves, Gaia SQLite DB, executables or push.')
        receipt.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
        print(result)
if __name__=='__main__':
    main()
