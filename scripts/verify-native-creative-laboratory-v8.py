"""Owner-path laboratory journey: actual Windows controls and native renderer."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math
import time
import subprocess
from importlib.machinery import SourceFileLoader
import traceback
import urllib.request
from cef_page_v3 import Page
from laboratory_input import LaboratoryInput, atlas_clock, check_comparison

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=ROOT/'output/original-flow-hotfix-product0.33.3'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def get(route='/api/state'):
    return json.load(urllib.request.urlopen('http://127.0.0.1:4700'+route,timeout=20))


def material(p):
    return {k:copy.deepcopy(p.get(k)) for k in ('system_id','revision','time','paused','bodies','atlas_initial','interventions')}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--label',required=True)
    parser.add_argument('--resume-150',help='Previous receipt with successful 100% checks and a preserved starting point')
    args=parser.parse_args()
    assert args.label.isalnum()
    folder=ROOT/('output/native-creative-laboratory-'+args.label);out=ROOT/('evidence/native-creative-laboratory-'+args.label+'.json')
    assert not folder.exists() and not out.exists();folder.mkdir()
    proof=dict(accepted=False,completed=False,checks=[],captures=[],actions=[],javascript_errors=[],step='start',
               scope='New unified native laboratory through original shortcut and ordinary Windows mouse/keyboard100/150%. Local gravitational composition and frozen instruments only; no future scheduler, four-force universal coupling or new performance admission.')
    window=None
    owner=None
    def save():out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    try:
        entry_path=ROOT/'evidence/laboratory-clock-selection-20261212a.json'
        entry=json.loads(entry_path.read_bytes())
        assert entry['accepted'] and entry['completed'] and entry['candidate']=='0.33.3'
        assert entry['manifest_sha256']==sha(PRODUCT/'build-manifest.json')
        proof['candidate']=entry['candidate']
        proof['entries']=[]
        first_session=None
        for shortcut in ('Iniciar-Cosmos2.cmd','Abrir-Planetas.cmd','Abrir-Planetas-e-Luas.cmd'):
            assert sha(ROOT/shortcut)==entry['entries'][shortcut]
            subprocess.run(['cmd.exe','/d','/c',shortcut],cwd=ROOT,stdin=subprocess.DEVNULL,check=True,timeout=300)
            current=json.loads((ROOT/'output/session.json').read_bytes())
            if first_session is None:
                first_session=current
            assert current==first_session and current['localProductVersion']=='0.33.3'
            assert Path(current['serverScript'])==PRODUCT/'app/server.py'
            proof['entries'].append(dict(shortcut=shortcut,sha256=sha(ROOT/shortcut),app=current['app']))
        session=first_session
        preserved=ROOT/'evidence/creative-laboratory-session-preservation-20261203b.json';old=json.loads(preserved.read_text());assert old['accepted']
        proof['session']=session
        protected_names=['config/local-working-product.json','output/original-flow-hotfix-product0.32.6/gravity-sessions/latest.json',
                         'output/original-flow-hotfix-product0.33.3/navigation/favorites.json']
        saved_path=PRODUCT/'gravity-sessions/latest.json'
        saved=json.loads(saved_path.read_bytes())
        protected_names.extend(p.relative_to(ROOT).as_posix() for p in (saved_path,saved_path.parent/saved['binary']))
        protected={n:sha(ROOT/n) for n in protected_names if (ROOT/n).exists()};proof['protected_sha256']=protected
        manifest=json.loads((PRODUCT/'build-manifest.json').read_text());assert all(sha(PRODUCT/n)==h for n,h in manifest['files_sha256'].items())
        proof['sources_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in (Path(__file__),ROOT/'scripts/laboratory_input.py',PRODUCT/'build-manifest.json',entry_path,preserved)}
        with Page() as page:
            page.on('pageerror',lambda error:proof['javascript_errors'].append(error))
            window=LaboratoryInput(session['app'],page)
            def wait(expression,timeout=60000):page.wait_for_function(expression,timeout=timeout)
            def reveal_tab(selector):
                expression="""(()=>{const e=document.querySelector(SELECTOR);const p=e?.closest('[role="tabpanel"]');return p&&p.hidden?p.id:null;})()""".replace('SELECTOR',json.dumps(selector))
                panel=page.evaluate(expression)
                if panel and panel.startswith('workspace-'):
                    window.focus()
                    window.click('#workspace-tab-'+panel.removeprefix('workspace-'))
                    wait('!document.getElementById('+json.dumps(panel)+').hidden')
            def click(selector,condition=None):
                proof['step']=selector;proof['actions']=window.actions;save()
                reveal_tab(selector)
                element='document.querySelector('+json.dumps(selector)+')'
                wait(element+"?.getBoundingClientRect().width>0&&!"+element+".matches(':disabled')")
                window.focus();window.click(selector)
                if selector.startswith('#workspace-tab-'):
                    wait(element+".getAttribute('aria-selected')==='true'")
                if condition:wait(condition)
            def ready():wait('!pending&&!document.getElementById("workspace-save-baseline").disabled')
            def choose(selector,value):
                proof['step']='choose '+selector+' '+str(value);save();reveal_tab(selector);window.focus();window.select(selector,str(value))
            def fill(selector,value):
                proof['step']='fill '+selector;save();reveal_tab(selector)
                wait("!pending&&!document.querySelector("+json.dumps(selector)+").matches(':disabled')")
                window.focus();window.fill(selector,value)
            def capture(name):
                time.sleep(.6);path=folder/(name+'.png');row=window.capture(path);row.update(path=path.relative_to(ROOT).as_posix(),sha256=sha(path));proof['captures'].append(row);save()
            def check(name,**values):proof['checks'].append(dict(name=name,passed=True,**values));save();print(name,flush=True)
            wait('location.pathname==="/"&&appState&&!pending&&window.creativeLaboratory')
            wait("appState.mode==='atlas'&&atlasState?.epoch&&!atlasPending")
            proof['initial_zoom']=page.evaluate("document.getElementById('ui-scale').value")
            proof['initial_clock']=atlas_clock()
            assert proof['initial_clock']['paused'] and proof['initial_clock']['utc']==page.evaluate('atlasState.epoch.utc')
            click('#experiment','!pending&&appState.mode==="experiment"');ready()
            click('#workspace-tab-build')
            click('#load','!pending&&appState.physics?.system_id==='+json.dumps(old['saved_phase_metadata']['system_id']));ready()
            owner=material(get()['physics'])
            assert owner==old['physical_before']
            proof['owner_phase_before']=owner
            baseline_id=None
            scales=(1,1.5)
            if args.resume_150:
                assert args.resume_150.isalnum()
                previous=ROOT/'evidence'/('native-creative-laboratory-'+args.resume_150+'.json')
                prior=json.loads(previous.read_bytes())
                assert prior['session']==session and prior['owner_phase_before']==owner
                assert prior['protected_sha256']==protected and prior['initial_clock']==proof['initial_clock']
                controls={row['name']:row for row in prior['checks'] if row['passed']}
                assert 'same_panel_spatial_magnetic_visibility_restore_and_resume_100' in controls
                baseline_id=controls['saved_versions_compared_at_same_instant_100']['comparison']['first']
                stored=page.evaluate('JSON.parse(sessionStorage.getItem("cosmos2-creative-baseline"))')
                assert stored['id']==baseline_id
                proof['continued_from']={'path':previous.relative_to(ROOT).as_posix(),'sha256':sha(previous)}
                click('#workspace-tab-compare')
                click('#workspace-restore-baseline','!pending&&appState.physics.system_id==='+json.dumps(stored['system_id']))
                scales=(1.5,)
            else:
                click('#workspace-copy-solar', "!pending&&appState.mode==='experiment'&&appState.physics.atlas_initial?.source?.epoch?.utc.startsWith('2026-10-11')")
            ready()
            initial=material(get()['physics'])
            assert initial['system_id']!=owner['system_id'] and initial['paused']
            assert initial['atlas_initial']['source']['epoch']['utc']==proof['initial_clock']['utc']
            assert atlas_clock()==proof['initial_clock']
            check('restored_2026_baseline' if args.resume_150 else 'copy_2026_preserves_1995_as_named_branch',
                  copy_epoch=initial['atlas_initial']['source']['epoch']['utc'])
            catalog=get()['physics']['branches']
            assert len(catalog['branches'])+len(scales)+int(baseline_id is None)<=catalog['maximum_branches']
            for scale in scales:
                tag='100' if scale==1 else '150';choose('#ui-scale',scale)
                click('#workspace-collapse','getComputedStyle(document.getElementById("lab-panel")).display==="none"')
                click('#workspace-reopen','getComputedStyle(document.getElementById("lab-panel")).display!=="none"')
                check('recolher_e_reabrir_'+tag)
                click('#workspace-tab-compare')
                if baseline_id is None:
                    fill('#workspace-baseline-name','Ponto de partida do laboratório')
                    click('#workspace-save-baseline','!pending&&!document.getElementById("workspace-restore-baseline").disabled');ready()
                    baseline_id=page.evaluate('JSON.parse(sessionStorage.getItem("cosmos2-creative-baseline")).id')
                else:
                    click('#workspace-restore-baseline','!pending&&appState.physics.revision===0&&appState.physics.time===0');ready()
                assert material(get()['physics'])==initial
                click('#workspace-tab-build');click('#workspace-bodies')
                choose('#edit-operation','create')
                click('#prepare-body-edit','!pending&&!document.getElementById("edit-name").matches(":disabled")&&bodyEditSnapshot?.operation==="create"')
                fill('#edit-name','Visitante do laboratório');fill('#edit-mass-kg','1e20')
                click('#apply-body-edit','!pending&&appState.physics.bodies.length===5');ready()
                p=get()['physics'];visitor=next(b['id'] for b in p['bodies'] if b['name']=='Visitante do laboratório')
                earth=next(b['id'] for b in p['bodies'] if b.get('reference_id')=='sol:naif:399')
                moon=next(b['id'] for b in p['bodies'] if b.get('reference_id')=='sol:naif:301')
                sun=next(b['id'] for b in p['bodies'] if b.get('reference_id')=='sol:naif:10')
                click('#composer-prepare','!pending&&!document.getElementById("composer-fields").disabled');ready()
                if page.evaluate('document.getElementById("composer-list").children.length>0'):click('#composer-clear')
                choose('#composer-body',sun);choose('#composer-kind','mass_factor');fill('#composer-factor','1000000');click('#composer-add')
                before=material(get()['physics'])
                click('#composer-apply','!pending&&document.getElementById("workspace-error").textContent.includes("Massa fora")');ready()
                assert material(get()['physics'])==before;capture('invalid-combination-'+tag)
                click('#composer-clear')
                choose('#composer-body',earth);fill('#composer-factor','0.5');click('#composer-add')
                choose('#composer-body',visitor);choose('#composer-kind','velocity_delta');fill('#composer-dvx','10');click('#composer-add')
                choose('#composer-body',moon);choose('#composer-kind','mass_factor');fill('#composer-factor','0.8');click('#composer-add')
                click('#composer-apply','!pending&&document.getElementById("composer-result").textContent.includes("3 alterações aplicadas")');ready()
                combined=get()['physics'];group=combined['composition']['groups'][-1]
                assert combined['revision']==before['revision']+3 and combined['time']==before['time'] and combined['paused']
                assert len(group['operations'])==len(group['body_ids'])==3
                assert combined['population_contract']['all_active_masses_gravitate'] and combined['population_contract']['active_mass_count']==5
                for identifier,factor in [(earth,.5),(moon,.8)]:
                    a=next(b for b in before['bodies'] if b['id']==identifier);b=next(b for b in combined['bodies'] if b['id']==identifier)
                    assert math.isclose(b['mass'],a['mass']*factor,rel_tol=2e-15)
                check('create_body_atomic_error_and_three_real_interventions_'+tag,group=group,active_masses=5)
                capture('composed-'+tag)
                click('#workspace-tab-observe')
                if not page.evaluate('document.getElementById("gravity-fields").open'):click('#gravity-fields summary')
                phase=material(get()['physics'])
                click('#measure-fields','!pending&&Boolean(appState.fields_preview)');ready()
                field=get()['fields_preview'];assert len(field['source_ids'])==5 and set(field['source_ids'])=={b['id'] for b in combined['bodies']}
                click('#view-fields');capture('five-source-field-'+tag)
                click('#toggle-fields','!pending&&!appState.fields_visible');ready();assert material(get()['physics'])==phase
                click('#clear-fields','!pending');ready()
                if get().get('fields_preview') is not None:
                    notice=page.evaluate('document.getElementById("notice").textContent')
                    assert 'fetch' in notice.lower(),notice
                    proof.setdefault('recoveries',[]).append(dict(control='clear-fields',message=notice,method='Second ordinary Windows click on the same idempotent clear control'))
                    click('#clear-fields','!pending&&!appState.fields_preview');ready()
                assert not get().get('fields_preview') and material(get()['physics'])==phase
                check('shared_scene_field_uses_all_five_sources_and_visibility_preserves_physics_'+tag,source_ids=field['source_ids'])
                click('#workspace-tab-compare')
                if not page.evaluate('document.getElementById("simulation-branches").open'):click('#simulation-branches summary')
                fill('#branch-name','Combinação de massa e impulso '+tag+'%')
                count=len(get()['physics']['branches']['branches'])
                click('#branch-create','!pending&&appState.physics.branches.branches.length==='+str(count+1));ready()
                version_id=page.evaluate('appState.physics.branches.active_id')
                choose('#branch-first',baseline_id);choose('#branch-second',version_id)
                click('#branch-compare','!pending&&branchComparison?.second?.id==='+json.dumps(version_id));ready()
                comparison=page.evaluate('({same_physical_instant:branchComparison.same_physical_instant,first:branchComparison.first.id,second:branchComparison.second.id,differences:branchComparison.body_differences.length})')
                assert comparison['same_physical_instant'] and comparison['first']==baseline_id and comparison['second']==version_id
                displayed=page.evaluate("[...document.querySelectorAll('#branch-body-differences li')].map(row=>row.innerText)")
                assert len(displayed)==5 and sum('Δmassa' in row and 'kg' in row for row in displayed)==2
                assert any('Visitante do laboratório' in row and 'só na segunda' in row for row in displayed)
                visual=check_comparison(page)
                capture('comparacao-por-corpo-'+tag)
                window.click('#branch-body-differences li:last-child')
                capture('fim-da-comparacao-'+tag)
                check('saved_versions_compared_at_same_instant_'+tag,comparison=comparison,visible=displayed,automatic=visual)
                choose('#rate','0.1')
                click('#play','!pending&&!appState.physics.paused');time.sleep(.4)
                click('#play','!pending&&appState.physics.paused');ready();assert get()['physics']['time']>combined['time']
                click('#workspace-restore-baseline','!pending&&appState.physics.revision===0&&appState.physics.time===0');ready()
                assert material(get()['physics'])==initial
                check('evolution_pause_and_return_to_original_four_body_phase_'+tag)
                click('#workspace-tab-observe');click('#open-spatial')
                jupiter=next(b['id'] for b in initial['bodies'] if b.get('reference_id')=='sol:naif:599')
                choose('#spatial-body',jupiter)
                phase=material(get()['physics'])
                click('#spatial-create','!spatialInstrument.pending&&(spatialInstrument.snapshot.active||Boolean(spatialInstrument.error))',)
                assert get('/api/spatial/state')['active'],get('/api/spatial/state')
                assert page.evaluate('getComputedStyle(document.getElementById("lab-panel")).display!=="none"')
                capture('spatial-'+tag)
                click('#spatial-visible','!spatialInstrument.pending&&!spatialInstrument.snapshot.artifact.view.visible')
                assert material(get()['physics'])==phase
                click('#workspace-edit','!pending&&!document.body.classList.contains("spatial-active")&&!document.getElementById("composer-prepare").disabled');ready()
                assert material(get()['physics'])==phase
                click('#workspace-tab-observe');click('#open-layers');choose('#layers-body',jupiter)
                click('#layers-create','!layerInstrument.pending&&(layerInstrument.snapshot.active||Boolean(layerInstrument.error))')
                assert get('/api/layers/state')['active'],get('/api/layers/state')
                capture('layers-'+tag)
                click('#layers-magnetic-visible','!layerInstrument.pending&&!layerInstrument.snapshot.artifact.visible.magnetic')
                assert material(get()['physics'])==phase
                click('#workspace-resume','!pending&&!appState.physics.paused');time.sleep(.2)
                click('#play','!pending&&appState.physics.paused');ready()
                assert not get('/api/layers/state')['active']
                click('#workspace-tab-compare');click('#workspace-restore-baseline','!pending&&appState.physics.time===0&&appState.physics.revision===0');ready()
                assert material(get()['physics'])==initial
                check('same_panel_spatial_magnetic_visibility_restore_and_resume_'+tag)
                click('#workspace-tab-build')
            choose('#ui-scale',proof['initial_zoom'])
            click('#load','!pending&&appState.physics.system_id==='+json.dumps(owner['system_id']));ready()
            assert material(get()['physics'])==owner
            assert saved['system_id']==owner['system_id'] and saved['revision']==owner['revision']
            assert sha(PRODUCT/'gravity-sessions'/saved['binary'])==saved['sha256']
            click('#atlas','!pending&&appState.mode==="atlas"');capture('returned-atlas-100')
            proof['clock_before_recovery']=atlas_clock()
            assert proof['clock_before_recovery']==proof['initial_clock']
            wait('!atlasPending&&atlasState.epoch.utc==='+json.dumps(proof['initial_clock']['utc']))
            proof['owner_phase_after']=material(get()['physics']);assert proof['owner_phase_after']==owner
            proof['network_failures']=[r['params'] for r in page.events if r.get('method')=='Network.loadingFailed']
            assert not proof['javascript_errors']
            proof['actions']=window.actions
        assert all(sha(ROOT/n)==h for n,h in protected.items())
        assert all(sha(PRODUCT/n)==h for n,h in manifest['files_sha256'].items())
        proof.update(accepted=True,completed=True,step='complete')
    except Exception:
        proof['failure']=traceback.format_exc()
        if window:
            proof['actions']=window.actions
            try:
                path=folder/'failure.png';row=window.capture(path);row.update(path=path.relative_to(ROOT).as_posix(),sha256=sha(path));proof['captures'].append(row)
            except Exception:pass
        if owner is not None:
            proof['failed_step']=proof['step']
            try:
                helper=SourceFileLoader('reference_journey',str(ROOT/'scripts/verify-laboratory-reference-journey.py')).load_module()
                with Page() as page:
                    cleanup=dict(initial_zoom=proof['initial_zoom'],checks=[],step='restore')
                    journey=helper.Journey(page,session['app'],folder,cleanup)
                    journey.owner=owner
                    journey.window=LaboratoryInput(session['app'],page)
                    if page.evaluate('document.body.classList.contains("workspace-collapsed")'):
                        journey.click('#workspace-reopen')
                    guidance=SourceFileLoader('guidance',str(ROOT/'scripts/verify-native-laboratory-guidance.py')).load_module()
                    guidance.restore_atlas(journey,proof['initial_clock']['utc'])
                    assert journey.phase()==owner and atlas_clock()==proof['initial_clock']
                    proof['recovery']={'checks':cleanup['checks'],'actions':journey.window.actions}
            except Exception:
                proof['recovery_failure']=traceback.format_exc()
    save();print(json.dumps({k:proof.get(k) for k in ('accepted','completed','step','checks','failure')},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
