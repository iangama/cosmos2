"""Exercise draft, creation, normal editing, recovery and both archive filters via Windows."""
import argparse
from importlib.machinery import SourceFileLoader
import json
from pathlib import Path
import subprocess
import traceback

from cef_page_v3 import Page
from laboratory_input import atlas_clock

ROOT = Path(__file__).resolve().parents[1]
events = SourceFileLoader('native_events', str(ROOT/'scripts/verify-native-laboratory-events.py')).load_module()
read, sha, live = events.read, events.sha, events.live
SELECTION = ROOT/'evidence/laboratory-empty-selection-20261212a.json'
ARCHIVE = ROOT/'evidence/native-laboratory-overview-20261212b.json'


class DraftInput(events.LaboratoryInput):
    def click(self, selector):
        if not selector.startswith('#empty-'):
            return super().click(selector)
        # The modal is in the browser's top layer, outside the panel's clipping rectangle.
        row = self.page.evaluate("""(()=>{
          const el=document.querySelector(SELECTOR),box=el.getBoundingClientRect();
          const dialog=el.closest('dialog'), body=document.body;
          const legacy=Math.abs(body.getBoundingClientRect().width/parseFloat(getComputedStyle(body).width)-1)<.02;
          const z=legacy?(parseFloat(getComputedStyle(body).zoom)||1):1;
          const x=(box.left+box.right)*z/2,y=(box.top+box.bottom)*z/2;
          return {x,y,vw:innerWidth,vh:innerHeight,hit:dialog.open&&el.contains(document.elementFromPoint(x,y)),
            disabled:el.matches(':disabled'),box:box.toJSON(),zoom:z};
        })()""".replace('SELECTOR',json.dumps(selector)))
        assert row['hit'] and not row['disabled'], (selector,row)
        _,_,width,height = self.bounds()
        self.click_at(row['x']*width/row['vw'],row['y']*height/row['vh'],selector)


def exercise(journey, scale):
    page,window = journey.page,journey.window
    journey.select('#ui-scale',scale)
    journey.tab('build')
    catalog = live()['branches']
    assert catalog['maximum_branches']==128 and not catalog.get('error')
    ids = {r['id'] for r in catalog['branches']}
    dialog = "document.getElementById('empty-scene').open"
    journey.click('#workspace-empty', dialog)
    assert page.evaluate("document.activeElement.id==='empty-name'&&document.getElementById('empty-description').innerText.includes('0 corpos')")
    journey.capture('rascunho-'+scale)
    if scale=='1':
        window.key(27)
    else:
        journey.click('#empty-cancel')
    journey.wait('!'+dialog)
    assert journey.phase()==journey.owner and live()['branches']==catalog
    journey.click('#workspace-empty',dialog)
    journey.fill('#empty-name','Estrela A')
    journey.fill('#empty-mass','0')
    journey.click('#empty-create',"!document.getElementById('empty-error').hidden")
    assert 'kg' in page.evaluate("document.getElementById('empty-error').innerText")
    assert journey.phase()==journey.owner and live()['branches']==catalog
    journey.capture('massa-invalida-'+scale)
    journey.check('cancelamento_e_massa_invalida_'+scale,branches=len(ids))
    journey.fill('#empty-mass','1e24')
    journey.click('#empty-create','!pending&&!'+dialog+'&&appState.physics.bodies.length===1')
    p = live()
    assert p['paused'] and p['revision']==0 and p['time']==0 and p['system_id']!=journey.owner['system_id']
    body=p['bodies'][0]
    assert body['name']=='Estrela A' and abs(body['mass']*p['physical_scale']['mass_unit_kg']/1e24-1)<1e-12
    assert body['position']==body['velocity']==[0,0,0] and not p.get('atlas_initial')
    baseline = page.evaluate("JSON.parse(sessionStorage.getItem('cosmos2-creative-baseline'))")
    assert {r['id'] for r in p['branches']['branches']}==ids|{baseline['id']} and baseline['id'] not in ids
    assert baseline['system_id']==journey.owner['system_id']
    assert page.evaluate("document.getElementById('body-editor').open&&document.getElementById('workspace-state').innerText.startsWith('1 corpo ·')")
    journey.capture('primeiro-'+scale)
    journey.select('#rate','0.1')
    journey.click('#play','!pending&&!appState.physics.paused&&appState.physics.time>0')
    journey.click('#play','!pending&&appState.physics.paused')
    after=live()
    assert after['time']>0 and after['bodies'][0]['position']==after['bodies'][0]['velocity']==[0,0,0]
    journey.check('primeiro_corpo_repouso_'+scale,baseline=baseline,time=after['time'])
    journey.select('#edit-operation','create')
    journey.click('#prepare-body-edit',"""!pending&&bodyEditSnapshot?.operation==='create'&&
        !document.getElementById('edit-name').matches(':disabled')""")
    journey.fill('#edit-name','Vizinho B')
    journey.click('#apply-body-edit','!pending&&appState.physics.bodies.length===2&&appState.physics.revision===1')
    second=live()
    assert [body['name'] for body in second['bodies']]==['Estrela A','Vizinho B']
    journey.capture('segundo-'+scale)
    journey.tab('compare')
    journey.click('#workspace-restore-baseline','!pending&&appState.physics.system_id==='+json.dumps(journey.owner['system_id']))
    assert journey.phase()==journey.owner and not live()['composition']['events']
    journey.check('segundo_corpo_e_restauracao_'+scale)
    if not page.evaluate("document.getElementById('simulation-branches').open"):
        journey.click('#simulation-branches summary')
    journey.fill('#branch-first-filter','nenhumresultadopossivel')
    journey.wait("document.getElementById('branch-load').disabled&&document.getElementById('branch-compare').disabled")
    assert 'Limpe' in page.evaluate("document.getElementById('branch-first-count').innerText")
    journey.capture('sem-ramos-'+scale)
    journey.fill('#branch-first-filter',baseline['id'][-6:])
    journey.select('#branch-first',baseline['id'])
    other = next(r for r in catalog['branches'] if r['id']!=baseline['id'] and r['system_id']==baseline['system_id'])
    journey.fill('#branch-second-filter',other['id'][-6:])
    journey.select('#branch-second',other['id'])
    assert page.evaluate("document.getElementById('branch-first').value")==baseline['id']
    journey.wait("!document.getElementById('branch-compare').disabled")
    journey.capture('busca-'+scale)
    token = page.evaluate("appState.physics.edit_token")
    journey.click('#branch-load','!pending&&appState.physics.edit_token!=='+json.dumps(token))
    assert journey.phase()==journey.owner and live()['branches']['active_id']==baseline['id']
    for name in ('first','second'):
        field='#branch-'+name+'-filter'
        journey.click(field)
        window.key(65,ctrl=True)
        window.key(8)
        journey.wait('document.querySelector('+json.dumps(field)+").value===''")
    journey.check('buscas_independentes_e_reabertura_'+scale,first=baseline['id'],second=other['id'])
    journey.load_saved()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label',required=True)
    label = parser.parse_args().label
    assert label.isalnum()
    folder = ROOT/'output'/('native-laboratory-empty-'+label)
    out = ROOT/'evidence'/(folder.name+'.json')
    assert not out.exists()
    folder.mkdir()
    proof = dict(accepted=False,completed=False,entries=[],checks=[],captures=[],javascript_errors=[])
    try:
        selection, archive = read(SELECTION), read(ARCHIVE)
        assert selection['accepted'] and selection['candidate']=='0.35.0' and archive['accepted']
        product = ROOT/read(ROOT/'config/local-working-product.json')['product']
        assert sha(product/'build-manifest.json')==selection['manifest_sha256']
        proof['sources_sha256'] = {p.relative_to(ROOT).as_posix():sha(p) for p in
            (SELECTION,ARCHIVE,Path(__file__),ROOT/'scripts/laboratory_input.py',Path(events.__file__))}
        protected = {n:h for n,h in selection['copied'].items() if n.startswith('gravity-sessions/')}
        assert all(sha(product/n)==h for n,h in protected.items())
        for shortcut, value in selection['entries'].items():
            assert sha(ROOT/shortcut)==value
            subprocess.run(['cmd.exe','/d','/c',shortcut],cwd=ROOT,stdin=subprocess.DEVNULL,check=True,timeout=300)
            session = read(ROOT/'output/session.json')
            assert session['localProductVersion']=='0.35.0' and Path(session['serverScript'])==product/'app/server.py'
            proof['entries'].append(dict(shortcut=shortcut,app=session['app']))
        assert len({s['app'] for s in proof['entries']})==1
        with Page() as page:
            page.on('pageerror',lambda e:proof['javascript_errors'].append(e))
            journey = events.EventJourney(page,session['app'],folder,proof)
            journey.window = DraftInput(session['app'],page)
            proof['actions'] = journey.window.actions
            journey.wait("appState?.mode==='atlas'&&atlasState?.epoch&&!pending&&!atlasPending")
            proof['initial_zoom'] = page.evaluate("document.getElementById('ui-scale').value")
            proof['clock'] = atlas_clock()
            assert proof['clock']==archive['clock']
            journey.owner = archive['owner_phase_after']
            try:
                journey.click('#experiment',"!pending&&appState.mode==='experiment'")
                journey.load_saved()
                for scale in ('1','1.5'):
                    exercise(journey,scale)
            except Exception:
                proof['failure'] = traceback.format_exc()
                proof['failed_step'] = proof.get('step')
                journey.capture('interrupcao')
                raise
            finally:
                if page.evaluate("document.getElementById('empty-scene').open"):
                    journey.click('#empty-cancel')
                journey.return_to_owner()
                proof['owner_phase_after'] = journey.phase()
                journey.record()
        assert all(sha(product/n)==h for n,h in protected.items())
        assert not proof['javascript_errors']
        proof.update(accepted=True,completed=True,step='complete',protected_files=len(protected))
    except Exception:
        proof['exception'] = traceback.format_exc()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:proof.get(k) for k in ('accepted','failed_step','exception')},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
