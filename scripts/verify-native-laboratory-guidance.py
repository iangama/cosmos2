"""Use the selected laboratory to compare archives, recover from 1995 and return."""
import argparse
import json
from pathlib import Path
import subprocess
import traceback
from importlib.machinery import SourceFileLoader

from cef_page_v3 import Page
from laboratory_input import LaboratoryInput, atlas_clock, check_comparison


ROOT = Path(__file__).resolve().parents[1]
reference = SourceFileLoader('reference_journey', str(ROOT/'scripts/verify-laboratory-reference-journey.py')).load_module()
read, sha = reference.read, reference.digest


def restore_atlas(journey, epoch):
    page = journey.page
    journey.restore()
    journey.wait('atlasState?.epoch&&!atlasPending')
    current = atlas_clock()['utc']
    journey.wait('atlasState.epoch.utc==='+json.dumps(current))
    if current == epoch:
        return
    panel = '#time-panel summary'
    changed_panel = not page.evaluate("document.querySelector('#time-panel summary').getBoundingClientRect().width>0")
    if changed_panel:
        journey.click('#panel-toggle')
    opened = page.evaluate("document.getElementById('time-panel').open")
    if not opened:
        journey.click(panel)
    value = epoch[:19]
    journey.window.fill('#atlas-epoch', value)
    assert page.evaluate("document.getElementById('atlas-epoch').value") == value
    journey.click('#apply-atlas-epoch','!atlasPending&&atlasState.epoch.utc==='+json.dumps(epoch))
    assert atlas_clock()['utc']==epoch
    if not opened:
        journey.click(panel)
    if changed_panel:
        journey.click('#panel-toggle')
    journey.check('epoca_do_Atlas_restaurada', utc=epoch)


def scale_journey(journey, scale, archived):
    page = journey.page
    journey.select('#ui-scale',scale)
    journey.tab('compare')
    if not page.evaluate("document.getElementById('simulation-branches').open"):
        journey.click('#simulation-branches summary')
    for side in ('first','second'):
        journey.select('#branch-'+side, archived[side])
    journey.click('#branch-compare',"!pending&&branchComparison?.second.id==="+json.dumps(archived['second']))
    rows = page.evaluate("[...document.querySelectorAll('#branch-body-differences li')].map(e=>e.innerText)")
    assert len(rows)==5 and sum('Δmassa' in r and 'kg' in r for r in rows)==2
    assert any('Visitante do laboratório' in r and 'só na segunda' in r for r in rows)
    assert any('Terra' in r and 'Δmassa' in r for r in rows) and any('Lua' in r and 'Δmassa' in r for r in rows)
    visual = check_comparison(page)
    journey.capture('diferencas-inicio-'+scale)
    journey.window.click('#branch-body-differences li:last-child')
    journey.capture('diferencas-'+scale)
    journey.check('diferencas_visiveis_'+scale, rows=rows, automatic=visual)
    journey.tab('observe')
    if page.evaluate("document.getElementById('layers-panel').hidden"):
        journey.open_instrument('layers')
    body_ids = {b.get('reference_id'):b['id'] for b in journey.owner['bodies']}
    blocked = []
    for code,model,limit in [('399','IGRF14','18/01/2027'),('599','JRM33','01/01/2030')]:
        journey.select('#layers-body',body_ids['sol:naif:'+code])
        journey.wait("document.getElementById('layers-epoch').innerText.includes("+json.dumps(model)+")&&document.getElementById('layers-create').disabled&&!document.getElementById('layers-compatible-copy').disabled")
        msg = page.evaluate("document.getElementById('layers-epoch').innerText")
        assert '01/01/1995' in msg and limit in msg and 'fora' in msg
        blocked.append(msg)
    assert journey.phase()==journey.owner
    journey.capture('epoca-1995-'+scale)
    journey.check('orientacao_antes_de_abrir_'+scale, messages=blocked)
    before = atlas_clock()
    assert before == journey.proof['initial_clock']
    journey.click('#layers-compatible-copy',"""!pending&&appState.mode==='experiment'&&
        appState.physics.atlas_initial?.source.epoch.utc.startsWith('2026-10-11')&&
        !document.getElementById('layers-create').disabled&&
        document.getElementById('layers-epoch').innerText.includes('JRM33')""")
    copied = journey.phase()
    after = atlas_clock()
    copied_epoch = copied['atlas_initial']['source']['epoch']['utc']
    journey.proof.setdefault('clock_samples', []).append(dict(scale=scale, before=before, copy=copied_epoch, after=after))
    assert before == after and before['paused'] and copied_epoch != before['utc']
    saved = page.evaluate("JSON.parse(sessionStorage.getItem('cosmos2-creative-baseline'))")
    assert saved['system_id']==journey.owner['system_id'] and copied['system_id']!=saved['system_id'] and copied['paused']
    msg = page.evaluate("document.getElementById('layers-epoch').innerText")
    assert '11/10/2026' in msg and 'Época compatível' in msg
    journey.click('#layers-create','!layerInstrument.pending&&layerInstrument.snapshot.active')
    reading = page.evaluate('layerInstrument.snapshot.artifact.magnetic')
    assert reading['body_reference_id']=='sol:naif:599' and reading['field_norm_T']>0
    journey.capture('jupiter-2026-'+scale)
    journey.click('#layers-magnetic-visible','!layerInstrument.pending&&!layerInstrument.snapshot.artifact.visible.magnetic')
    assert journey.phase()==copied
    journey.click('#workspace-edit',"!pending&&!layerInstrument.snapshot.active&&!document.getElementById('composer-prepare').disabled")
    journey.tab('compare')
    journey.click('#workspace-restore-baseline','!pending&&appState.physics.system_id==='+json.dumps(saved['system_id']))
    assert journey.phase()==journey.owner
    assert atlas_clock() == before
    journey.check('copia_guardada_campo_joviano_e_volta_a_1995_'+scale, utc=reading['epoch']['utc'],field_T=reading['field_norm_T'])


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument('--label',required=True)
    label=arg.parse_args().label
    assert label.isalnum()
    folder=ROOT/'output'/('native-laboratory-guidance-'+label)
    out=ROOT/'evidence'/('native-laboratory-guidance-'+label+'.json')
    assert not out.exists()
    folder.mkdir()
    proof=dict(accepted=False,completed=False,checks=[],captures=[],entries=[],protected_sha256={},javascript_errors=[])
    def save():
        out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    save()
    try:
        selection_path=ROOT/'evidence/laboratory-clock-selection-20261212a.json'
        selection=read(selection_path)
        assert selection['accepted'] and selection['completed']
        product=ROOT/read(ROOT/'config/local-working-product.json')['product']
        assert product.name.endswith('0.33.3') and sha(product/'build-manifest.json')==selection['manifest_sha256']
        proof['candidate']=selection['candidate']
        proof['sources_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in
                                 (Path(__file__),ROOT/'scripts/laboratory_input.py',selection_path)}
        saved=product/'gravity-sessions/latest.json'
        for p in [saved,saved.parent/read(saved)['binary'],product/'build-manifest.json',ROOT/'config/local-working-product.json']:
            proof['protected_sha256'][p.relative_to(ROOT).as_posix()]=sha(p)
        for shortcut in selection['entries']:
            assert sha(ROOT/shortcut)==selection['entries'][shortcut]
            subprocess.run(['cmd.exe','/d','/c',shortcut],cwd=ROOT,stdin=subprocess.DEVNULL,timeout=300,check=True)
            session=read(ROOT/'output/session.json')
            assert Path(session['serverScript'])==product/'app/server.py' and session['localProductVersion']==selection['candidate']
            proof['entries'].append(dict(shortcut=shortcut,app=session['app']))
        assert len(set(e['app'] for e in proof['entries']))==1
        with Page() as page:
            page.on('pageerror',lambda error:proof['javascript_errors'].append(error))
            journey=reference.Journey(page,session['app'],folder,proof)
            journey.window=LaboratoryInput(session['app'],page)
            journey.wait("appState.mode==='atlas'&&atlasState?.epoch&&!pending")
            epoch=page.evaluate('atlasState.epoch.utc')
            proof['initial_zoom']=page.evaluate("document.getElementById('ui-scale').value")
            proof['initial_atlas_utc']=epoch
            proof['initial_clock']=atlas_clock()
            assert proof['initial_clock']['utc']==epoch and proof['initial_clock']['paused']
            try:
                journey.click('#experiment',"!pending&&appState.mode==='experiment'")
                journey.tab('build')
                journey.click('#load','!pending&&appState.physics.system_id==='+json.dumps(read(saved)['system_id']))
                journey.owner=journey.phase()
                assert journey.owner==read(ROOT/'evidence/native-creative-laboratory-20261210a.json')['owner_phase_after']
                archived=read(ROOT/'evidence/laboratory-archived-comparison-20261210a.json')['selected']
                for scale in ('1','1.5'):
                    scale_journey(journey,scale,archived)
                    save()
                journey.click('#atlas',"!pending&&appState.mode==='atlas'&&!atlasPending")
                journey.wait("document.getElementById('atlas-time-reading').textContent.includes("+json.dumps(epoch)+")")
                proof['clock_before_recovery']=atlas_clock()
                assert proof['clock_before_recovery']==proof['initial_clock']
                journey.check('relogio_do_Atlas_preservado_antes_da_recuperacao', utc=epoch)
            except Exception:
                proof['failed_step']=proof.get('step')
                proof['ui']=page.evaluate("""({mode:appState.mode,notice:document.getElementById('notice').innerText,
                    workspace:document.getElementById('workspace-error').innerText,layer:document.getElementById('layers-error').innerText,
                    epoch:document.getElementById('layers-epoch').innerText,branch:document.getElementById('branch-comparison-status').innerText})""")
                journey.capture('interrupcao')
                raise
            finally:
                proof['actions']=journey.window.actions
                if journey.owner:
                    restore_atlas(journey,epoch)
                    assert journey.phase()==journey.owner
                    assert atlas_clock()==proof['initial_clock']
                    journey.capture('Atlas-restaurado')
        assert all(sha(ROOT/n)==h for n,h in proof['protected_sha256'].items())
        assert not proof['javascript_errors']
        proof.update(accepted=True,completed=True)
    except Exception:
        proof['failure']=traceback.format_exc()
    save()
    print(json.dumps({k:proof.get(k) for k in ('accepted','failed_step','failure')},ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
