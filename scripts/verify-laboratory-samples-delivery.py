"""Recheck the locally selected laboratory version and its Windows receipts."""
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parents[1])
import json,hashlib
read=lambda p:json.loads(Path(p).read_bytes())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=read('config/local-working-product.json')
p=Path(v['product'])
m=read(p/'build-manifest.json')
r=read('evidence/native-laboratory-samples-20261212a.json')
s=read('evidence/laboratory-samples-selection-20261212a.json')
assert sha(p/'build-manifest.json')==s['manifest_sha256']
assert all(sha(p/n)==h for n,h in m['files_sha256'].items())
assert all(sha(n)==h for n,h in m['admissions_sha256'].items())
assert all(sha(n)==h for n,h in r['sources_sha256'].items())
assert all(sha(n)==h for n,h in s['entries'].items())
assert all(sha(p/n)==h for n,h in s['copied'].items() if n.startswith(('gravity-sessions/','user/force-studies/')))
assert all(sha(p/n)==h for n,h in r['study_files'].items())
assert all(sha(row['path'])==row['sha256'] for row in r['captures'])
assert v['candidate']=='0.36.1' and r['accepted'] and r['completed']
assert len(r['checks'])==7 and len(r['entries'])==3 and r['owner_phase_after']['paused']
previous=read('evidence/native-laboratory-studies-20261212a.json')
assert previous['accepted'] and previous['completed'] and len(previous['checks'])==14
assert r['clock']==previous['clock'] and r['owner_phase_after']==previous['owner_phase_after']
assert all(sha(row['path'])==row['sha256'] for row in previous['captures'])
assert all(sha(p/n)==h for n,h in previous['study_files'].items())
assert not r['javascript_errors'] and not previous['javascript_errors']
paths=['evidence/native-laboratory-samples-20261212a.json',
       'evidence/native-laboratory-studies-20261212a.json',
       'evidence/laboratory-samples-selection-20261212a.json',
       (p/'build-manifest.json').as_posix(), 'scripts/verify-laboratory-samples-delivery.py']
proof=dict(accepted=True,completed=True,candidate=v['candidate'],sources_sha256={n:sha(n) for n in paths},
           files=len(m['files_sha256']),admissions=len(m['admissions_sha256']),
           prior_gravity_and_study_files=r['protected_files'],shortcuts=list(s['entries']),
           native_checks={version:[row['name'] for row in record['checks']]
                          for version,record in [('0.36.0',previous),('0.36.1',r)]},
           captures=len(previous['captures'])+len(r['captures']),
           scope='Modelos independentes, gráficos, persistência e procedência da amostra de GM. Sem acoplamento à cena em evolução.')
dest=Path('evidence/laboratory-samples-delivery-20261212a.json')
if dest.exists():
    assert read(dest)==proof
else:
    with dest.open('x',encoding='utf8') as f:
        json.dump(proof,f,indent=2,ensure_ascii=False)
        f.write('\n')
print(dest,proof['candidate'],proof['files'],proof['captures'])
