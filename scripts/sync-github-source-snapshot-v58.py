"""Incrementally preserve the new isolated map work and its refusals; local only; GaiaDR3 consultation candidate and real owner-path evidence revisionF."""
from pathlib import Path
from collections import defaultdict
import argparse
import hashlib
import json
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT.parent/'cosmos2-github-snapshot-20261103'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    receipt=ROOT/('evidence/github-source-local-'+args.label+'.json')
    assert not receipt.exists()
    inventory_path=TARGET/'snapshot-inventory.json';inventory=json.loads(inventory_path.read_text())
    old={r['path']:r for r in inventory['files']}
    patterns=['LEIA-PRIMEIRO.md','AGENTS.md','C2-14-MAPAS*.md','scripts/*orbit-map*',
      'scripts/prepare-c214-orbit-maps*','scripts/sync-github-source-snapshot-v38.py',
      'evidence/c214-orbit-maps*.json','evidence/github-republish-final-20261126a.json',
      'output/c214-orbit-maps-staging-v1/*.py',
      'output/c214-orbit-maps-service-staging-v1/app/**/*','output/c214-orbit-maps-service-staging-v1/data/**/*',
      'output/c214-orbit-maps-service-staging-v1/preparation.json',
      'output/c214-orbit-maps-ui-staging-v4/app/**/*','output/c214-orbit-maps-ui-staging-v4/data/**/*',
      'output/c214-orbit-maps-ui-staging-v4/preparation.json',
      'output/c214-orbit-maps-ui-staging-v[23]/app/ui/*','output/c214-orbit-maps-ui-staging-v[23]/preparation.json',
      'output/c214-orbit-maps-offline-20261126a/*.json','output/c214-orbit-maps-http-20261126a/*.json',
      'output/c214-orbit-maps-ui-20261126*/*.json','output/c214-orbit-maps-ui-20261126*/*.png',
      'output/handoff-archive/antes-20261126-mapas-cpu-http-ui.txt',
      'PASSAGEM-MAPAS-20261126.txt','scripts/prepare-working-product-v11.py',
      'scripts/*working-cosmos2-v5.py','scripts/verify-working-maps-readiness-v1.py',
      'evidence/working-maps-readiness-20261126a.json','evidence/github-source-local-20261126a.json',
      'output/working-maps-readiness-20261126a/*.json',
      'output/original-flow-hotfix-product0.30.0/app/**/*','output/original-flow-hotfix-product0.30.0/data/**/*',
      'output/original-flow-hotfix-product0.30.0/build-manifest.json']
    patterns += ['C2-14-RECONCILIACAO-20261126.md','scripts/*c214*maps*profile*.py','scripts/c214_maps_profile_contract_v1.py','scripts/collect_c214_maps_residency_v1.py','scripts/preserve-working-maps-session-v*.py','scripts/switch-working-product-030*.py',
      'scripts/rollback-working-product-030*.py','scripts/verify-working-maps-entry-v*.py',
      'scripts/verify-native-working-maps-v*.py','scripts/verify-working-maps-readiness-v2.py',
      'scripts/prepare-working-product-v12.py','scripts/*working-cosmos2-v6.py',
      'scripts/audit-c214-evidence-reconciliation-v1.py','scripts/record-native-maps-delivery-v1.py',
      'Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd','config/local-working-product.json',
      'evidence/maps-session-preservation-20261126*.json','evidence/working-product-switch-20261126*.json',
      'evidence/working-maps-entry-20261126*.json','evidence/native-working-maps*.json',
      'evidence/orbit-maps-delivery-20261126*.json','evidence/c214-evidence-reconciliation-20261126*.json',
      'evidence/working-maps-readiness-20261126b.json','evidence/github-source-local-20261126b.json',
      'output/native-working-maps-20261126*/*.png','output/native-working-maps-20261126*/*.json',
      'output/working-maps-entry-20261126*/*.png','output/working-maps-readiness-20261126b/*.json',
      'output/original-flow-hotfix-product0.30.1/app/**/*','output/original-flow-hotfix-product0.30.1/data/**/*',
      'output/original-flow-hotfix-product0.30.1/build-manifest.json']
    patterns += ['scripts/owned_process_history_maps_v1.py','scripts/verify-maps-observer-interval-v1.py',
      'scripts/sync-github-source-snapshot-v38.py','scripts/collect_c214_maps_residency_v2.py',
      'evidence/c214-maps-profile*.json','evidence/maps-observer-interval-20261126a.json',
      'evidence/github-source-local-20261126c.json',
      'output/c214-maps-profile-20261126a/*.json','output/c214-maps-profile-20261126a/*.jsonl',
      'output/c214-maps-profile-20261126a/http-objects/*.json']
    patterns += ['scripts/sync-github-source-snapshot-v39.py','scripts/resume-working-maps-session-v1.py',
      'scripts/recover-c214-maps-owner-v1.py','scripts/owned_process_history_maps_v2.py',
      'scripts/native_clock_pair_v1.py','scripts/native_clock_pair_v1/*','scripts/build-native-clock-pair-v1.ps1',
      'scripts/verify-maps-native-clock-pair-v1.py','scripts/c214_profile_history_v4.py',
      'scripts/collect_c214_maps_residency_v3.py','evidence/maps-native-clock-pair-20261127*.json',
      'evidence/maps-session-resume-20261127*.json','evidence/c214-maps-owner-recovery-20261127*.json',
      'evidence/github-source-local-20261126d.json','output/native-clock-pair-v1/build-receipt.json',
      'output/c214-maps-profile-20261127*/*.json','output/c214-maps-profile-20261127*/*.jsonl',
      'output/c214-maps-profile-20261127*/http-objects/*.json',
      'output/c214-maps-owner-recovery-20261127*/*.png','PASSAGEM-MAPAS-20261127.txt']
    patterns += ['scripts/sync-github-source-snapshot-v40.py','evidence/github-source-local-refusal-20261127a.json']
    patterns += ['scripts/sync-github-source-snapshot-v41.py','scripts/verify-maps-observer-contention-v1.py',
      'evidence/maps-observer-contention-20261127*.json','output/maps-observer-contention-20261127*/*.jsonl',
      'C2-04-ESTRELAS*.md','scripts/*c204*stars*.py','output/c204-stars-staging-v1/app/**/*',
      'evidence/c204-stars-boundaries-*.json','evidence/c204-stars-schema-*.json',
      'evidence/c204-stars-source-admission-*.json','evidence/c204-stars-acquisition-20261127a.json',
      'output/c204-stars-boundaries-20261127*/**/*.json','output/c204-stars-boundaries-20261127*/*.csv',
      'output/c204-stars-schema-20261127*/*.json','output/c204-stars-schema-20261127*/*.csv',
      'output/c204-stars-acquisition-20261127b/request.json','output/c204-stars-acquisition-20261127b/job-created.xml',
      'evidence/github-source-local-20261127b.json']
    patterns += ['scripts/sync-github-source-snapshot-v42.py','evidence/c204-stars-acquisition-20261127b.json',
      'evidence/c204-stars-queue-check-20261127a.json','output/c204-stars-acquisition-20261127b/progress.json',
      'evidence/github-source-local-20261127c.json']
    patterns += ['scripts/sync-github-source-snapshot-v43.py','scripts/sync-github-source-snapshot-v44.py',
      'scripts/c214_maps_frame_admission_v1.py','scripts/verify-maps-native-frame-contract-v1.py',
      'evidence/maps-native-frame-contract-*.json','evidence/c214-maps-profile-review-*.json',
      'evidence/maps-session-resume-20261127b.json','evidence/c204-stars-transport-*.json','evidence/c204-stars-paging-*.json',
      'evidence/c204-stars-acquisition-20261127c.json','evidence/c204-stars-job-followup-*.json',
      'output/c204-stars-job-followup-20261127a/*','output/c204-stars-acquisition-20261127c/request.json',
      'output/c204-stars-acquisition-20261127c/progress.json','output/c204-stars-acquisition-20261127c/requests/*',
      'output/c204-stars-acquisition-20261127d/request.json',
      'evidence/github-source-local-20261127d.json','evidence/github-source-local-20261127e.json']
    patterns += ['scripts/sync-github-source-snapshot-v45.py',
      'evidence/github-source-local-20261127f.json',
      'evidence/c204-stars-acquisition-20261127d.json',
      'evidence/c204-stars-acquisition-20261127e.json',
      'evidence/c204-stars-acquisition-audit-20261127e.json',
      'evidence/c204-stars-index-20261127a.json',
      'evidence/c204-stars-index-audit-20261127a.json',
      'output/c204-stars-acquisition-20261127d/*.json',
      'output/c204-stars-acquisition-20261127d/requests/*',
      'output/c204-stars-acquisition-20261127e/*.json',
      'output/c204-stars-acquisition-20261127e/*.csv',
      'output/c204-stars-acquisition-20261127e/requests/*',
      'output/c204-stars-index-20261127a/index.json']
    patterns += ['scripts/sync-github-source-snapshot-v46.py','evidence/github-source-local-20261127g.json',
      'evidence/c204-stars-audit-20261127a.json','evidence/c204-stars-browser-*.json',
      'evidence/c204-stars-http-*.json','evidence/c204-stars-ui-*.json',
      'output/c204-stars-http-source-v1/*','output/c204-stars-ui-source-v1/*',
      'output/c204-stars-service-staging-v1/app/**/*','output/c204-stars-service-staging-v1/data/**/*',
      'output/c204-stars-service-staging-v1/preparation.json',
      'output/c204-stars-ui-staging-v1/app/**/*','output/c204-stars-ui-staging-v1/data/**/*',
      'output/c204-stars-ui-staging-v1/preparation.json',
      'output/c204-stars-http-20261127a/*.json','output/c204-stars-http-20261127a/*.log',
      'output/c204-stars-ui-20261127a/*.png','output/c204-stars-ui-20261127a/*.log',
      'scripts/prepare-working-product-v13.py','scripts/*working-cosmos2-v[789].py',
      'scripts/preserve-working-stars-session-v*.py','scripts/switch-working-product-0310*.py',
      'scripts/repair-working-stars-entry-v*.py','scripts/rollback-working-product-0310.py',
      'scripts/verify-working-stars-entry-v*.py','scripts/verify-native-working-stars-v*.py',
      'evidence/stars-session-preservation-*.json','evidence/working-product-switch-stars-*.json',
      'evidence/working-stars-entry-*.json','evidence/native-working-stars-*.json',
      'output/working-stars-entry-20261127*/*.png','output/native-working-stars-20261127*/*.png',
      'output/native-working-stars-20261127*/*.json',
      'output/original-flow-hotfix-product0.31.0/app/**/*',
      'output/original-flow-hotfix-product0.31.0/data/**/*',
      'output/original-flow-hotfix-product0.31.0/build-manifest.json']
    patterns += ['scripts/content-package-coverage-v1.js','scripts/prepare-working-product-v14.py',
      'scripts/*working-product-0311*.py','evidence/c204-stars-content-ui-*.json',
      'evidence/c204-stars-delivery-*.json','scripts/record-native-stars-delivery-v*.py',
      'output/c204-stars-content-packages-20261127a.json',
      'output/c204-stars-content-ui-20261127*/*.png','output/c204-stars-content-ui-20261127*/*.log',
      'output/c204-stars-ui-staging-v2/app/**/*','output/c204-stars-ui-staging-v2/data/**/*',
      'output/c204-stars-ui-staging-v2/preparation.json',
      'output/original-flow-hotfix-product0.31.1/app/**/*',
      'output/original-flow-hotfix-product0.31.1/data/**/*',
      'output/original-flow-hotfix-product0.31.1/build-manifest.json']
    patterns += ['output/handoff-archive/antes-20261127-consulta-gaia.txt']
    patterns += ['scripts/sync-github-source-snapshot-v47.py','evidence/github-source-local-20261127h.json',
      'scripts/c204_stars_parser_v1/*','scripts/build-c204-stars-parser-v1.ps1',
      'evidence/c204-stars-scene-*.json','evidence/c204-stars-cpp-parser-*.json',
      'output/c204-stars-scene-source-v1/*','output/c204-stars-scene-20261127a/**/*',
      'output/c204-stars-scene-audit-20261127a/*','output/c204-stars-cpp-parser-20261127a/*',
      'output/c204-stars-parser-build-v1/build-receipt.json',
      'output/c204-stars-scene-preflight-20261127*/*','output/c204-stars-scene-node-discovery-20261127a.json']
    patterns += ['scripts/sync-github-source-snapshot-v48.py','scripts/sync-github-source-snapshot-v49.py','evidence/github-source-local-20261128a.json','evidence/github-source-local-20261127i.json',
      'C2-04-ESTRELAS*.md','PASSAGEM-GAIA-20261128.txt','scripts/*stars*.py','scripts/prepare-working-product-v1[5678].py',
      'scripts/*working-cosmos2-v1[0123].py','scripts/rollback-working-product-0320.py',
      'evidence/*stars*20261128*.json','output/c204-stars-layer-source-v1/*',
      'output/c204-stars-layer-staging-v[1234]/app/**/*','output/c204-stars-layer-staging-v[1234]/data/**/*',
      'output/c204-stars-layer-staging-v[1234]/preparation.json','output/c204-stars-layer-http-ui-20261128*/*.png',
      'output/original-flow-hotfix-product0.32.[0123]/app/**/*','output/original-flow-hotfix-product0.32.[0123]/data/**/*',
      'output/original-flow-hotfix-product0.32.[0123]/build-manifest.json',
      'output/working-stars-layer-entry-20261128*/*.png','output/working-stars-browser-entry-20261128*/*.png',
      'output/native-working-stars-layer*20261128*/*.png','output/native-stars-layer-paint*20261128*/*.png',
      'output/c204-stars-selection-source-v[12]/*','output/c204-stars-selection-staging-v1/app/**/*',
      'output/c204-stars-selection-staging-v1/data/**/*','output/c204-stars-selection-staging-v1/preparation.json',
      'output/working-stars-baseline-restored-20261128*/*.png','output/stars-browser-paint-investigation-20261128a/*','output/handoff-archive/antes-20261128-camada-gaia.txt']
    patterns += ['scripts/sync-github-source-snapshot-v50.py','evidence/github-source-local-20261128b.json','scripts/diagnose-native-browser-pixels-v1.py','scripts/diagnose-gaia-browser-pixels-v[12].py','evidence/browser-pixels-20261128*.json','evidence/gaia-browser-pixels-20261128*.json','output/browser-pixels-20261128*/*.png','output/gaia-browser-pixels-20261128*/*.png']
    patterns += ['scripts/sync-github-source-snapshot-v51.py','scripts/sync-github-source-snapshot-v52.py','scripts/sync-github-source-snapshot-v53.py','scripts/*working-cosmos2-v1[456].py','scripts/observe-cef-renderer-v1.py','scripts/prepare-working-product-v19.py','scripts/prepare-working-product-v20.py','evidence/cef-renderer-observation-20261203*.json',
      'scripts/ordinary_native_input_v10.py','scripts/ordinary_option_input_v4.py',
      'evidence/*stars*20261203*.json','evidence/github-source-local-20261128c.json',
      'output/original-flow-hotfix-product0.32.[45]/app/**/*','output/original-flow-hotfix-product0.32.[45]/data/**/*','output/original-flow-hotfix-product0.32.[45]/build-manifest.json','output/native-stars-local-scale-20261203*/*.png','output/native-stars-rasterization-20261203*/*.png','output/native-stars-software-20261203*/*.png','output/working-stars-layer-entry-20261203*/*.png',
      'output/working-stars-baseline-restored-20261203*/*.png','C2-04-ESTRELAS-CAMADA-RESULTADO-20261203.md',
      'output/handoff-archive/antes-20261203-retomada-css.txt']
    patterns += ['scripts/sync-github-source-snapshot-v54.py','scripts/*cef-text-probe*.py',
      'output/cef-text-probe-source-v1/*','evidence/cef-text-probe*.json','output/cef-text-probe-20261203*/*.png',
      'output/cef-text-probe-build-v1/*configure*.log','output/cef-text-probe-build-v1/build*.log']
    patterns += ['PASSAGEM-PINTURA-20261203.txt','scripts/sync-github-source-snapshot-v55.py','output/cef-text-probe-source-v2/*']
    patterns += ['scripts/sync-github-source-snapshot-v56.py','scripts/cef-text-ordinary-mouse-v*.py',
      'scripts/acquire-cef-text-client-v1.py','evidence/cef-text-ordinary-mouse*.json','evidence/cef-client-acquisition-*.json',
      'output/cef-text-ordinary-mouse-20261203*/*.png','output/cef-text-ordinary-mouse-20261203*/probe.html',
      'evidence/cef-text-probe-review-*.json','output/handoff-archive/antes-20261203-reducao-cef-completa.txt',
      'evidence/quota-cosmos2-checkpoint-20261203a.json','evidence/github-source-local-20261203a.json']
    patterns += ['scripts/sync-github-source-snapshot-v57.py','scripts/verify-native-text-review-v1.py',
      'scripts/read-native-screenshot-text-v*.ps1','evidence/native-text-review-audit-*.json','evidence/screenshot-ocr*.json',
      'scripts/prepare-working-product-v21.py','scripts/*working-cosmos2-v17.py',
      'output/original-flow-hotfix-product0.32.6/app/**/*','output/original-flow-hotfix-product0.32.6/data/**/*',
      'output/original-flow-hotfix-product0.32.6/build-manifest.json',
      'output/native-stars-layer-text-20261203*/*.png','output/native-stars-layer-text-20261203*/*ocr.json']
    patterns += ['LABORATORIO-CRIATIVO.md','CAMADAS-QUATRO-FORCAS.md','PASSAGEM-LABORATORIO-20261203.txt',
      'scripts/*creative*.py','scripts/*creative*.cjs','scripts/creative-laboratory*/*',
      'scripts/sync-github-source-snapshot-v58.py','scripts/*working-cosmos2-v18.py',
      'scripts/ordinary_native_input_v11.py','scripts/cef_page_v3.py',
      'evidence/*creative*20261203*.json','evidence/github-source-local-20261203b.json',
      'output/creative-laboratory-staging-v*/app/**/*','output/creative-laboratory-staging-v*/data/**/*',
      'output/creative-laboratory-staging-v*/preparation.json',
      'output/creative-laboratory-ui-staging-v*/app/**/*','output/creative-laboratory-ui-staging-v*/data/**/*',
      'output/creative-laboratory-ui-staging-v*/preparation.json','output/creative-laboratory-ui-20261203*/*.png',
      'output/original-flow-hotfix-product0.33.*/app/**/*','output/original-flow-hotfix-product0.33.*/data/**/*',
      'output/original-flow-hotfix-product0.33.*/build-manifest.json',
      'output/native-creative-laboratory-20261203*/*.png','output/creative-laboratory-entry-20261203*/*.png',
      'output/creative-laboratory-preparation-20261203*/*.png','output/creative-laboratory-preparation-20261203*/*observation.json',
      'output/handoff-archive/antes-20261203-laboratorio-unificado.txt',
      'output/c204-stars-selection-source-v3/*',
      'output/c204-stars-selection-service-staging-v*/app/**/*','output/c204-stars-selection-service-staging-v*/data/**/*',
      'output/c204-stars-selection-service-staging-v*/preparation.json',
      'evidence/c204-stars-selection-service-20261203a.json','evidence/c204-stars-selection-return-20261203a.json']
    selected=set()
    for pattern in patterns:
        for p in ROOT.glob(pattern):
            relative=p.relative_to(ROOT)
            if relative.as_posix().startswith('output/native-creative-laboratory-20261203c/') or relative.as_posix()=='evidence/native-creative-laboratory-20261203c.json':continue # Running journey; preserve its completed receipt in the next increment.
            if not p.is_file() or any(part in {'user','__pycache__','.git','.tooling','.upstream'} or
                                      part.startswith('.runtime') for part in relative.parts):continue
            if p.name=='catalogue.sqlite3':continue # Reproducible150MB local index; CSV/provenance retained.
            assert relative.suffix.lower() not in {'.zip','.pem','.key','.exe','.dll','.pyc'}
            if p.suffix=='.json':json.loads(p.read_text(encoding='utf-8-sig'))
            if p.suffix=='.png':assert p.read_bytes().endswith(b'IEND\xaeB`\x82')
            selected.add(relative.as_posix())
    changed=[]
    for name in sorted(selected):
        source,target=ROOT/name,TARGET/name
        if target.exists():
            assert name in old and sha(target)==old[name]['sha256'],'Preserve backup edits: '+name
        seal=sha(source)
        if not target.exists() or sha(target)!=seal:
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target);changed.append(name)
        assert sha(source)==sha(target)==seal
        old[name]=dict(path=name,bytes=target.stat().st_size,sha256=seal)
    inventory['files']=[old[n] for n in sorted(old)]
    inventory_path.write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    paths=changed+['snapshot-inventory.json']
    pathfile=ROOT/'output'/('map-backup-'+args.label+'-paths.nul')
    pathfile.write_bytes(b'\0'.join(n.encode() for n in paths)+b'\0')
    subprocess.run(['git','add','--force','--pathspec-from-file='+str(pathfile),'--pathspec-file-nul'],cwd=TARGET,check=True)
    wanted=set(paths);objects=defaultdict(list)
    for item in subprocess.check_output(['git','ls-files','--stage','-z'],cwd=TARGET).rstrip(b'\0').split(b'\0'):
        metadata,name=item.split(b'\t',1);name=name.decode()
        if name in wanted:objects[metadata.decode().split()[1]].append(name)
    assert sum(map(len,objects.values()))==len(paths)
    verified=0
    with subprocess.Popen(['git','cat-file','--batch'],cwd=TARGET,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as reader:
        for oid,names in objects.items():
            reader.stdin.write(oid.encode()+b'\n');reader.stdin.flush()
            header=reader.stdout.readline().decode().split();assert header[0]==oid and header[1]=='blob'
            blob=reader.stdout.read(int(header[2]));assert reader.stdout.read(1)==b'\n'
            for name in names:assert hashlib.sha256(blob).hexdigest()==sha(TARGET/name),name
            verified+=len(blob)
        reader.stdin.close();assert reader.wait()==0
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Inicia laboratorio criativo integrado e preserva composicao atomica e curadoria nativa'],cwd=TARGET,check=True)
    subprocess.run(['python3',str(TARGET/'scripts/verify-github-authorship.py'),'--history'],cwd=TARGET,check=True)
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=TARGET,text=True).strip()
    result=dict(accepted=True,completed=True,revision='v58',files=len(old),selected=len(selected),changed=len(changed),
      verified_staged_blobs=len(objects),verified_raw_bytes=verified,commit=head,inventory_sha256=sha(inventory_path),
      script_sha256=sha(Path(__file__)),published=False,
      scope='Incremental local backup only; new selected blobs rehashed, prior inventory preserved. Accepted and refused map evidence retained. No runtime, private sessions, ZIP or push.')
    receipt.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result),flush=True)


if __name__=='__main__':main()
