"""Exercise real solar HTTP admission and source construction with an observed clock double."""
import argparse
import hashlib
from http.server import ThreadingHTTPServer
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
import threading
import traceback
from types import SimpleNamespace
import urllib.error
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'output/creative-laboratory-clock-staging'
MIDNIGHT='2026-10-11T00:00:00Z'
NOON='2026-10-11T12:00:00Z'


class AtlasClock:
    def __init__(self):
        self.utc=NOON
        self.changes=[]

    def apply_epoch(self,utc):
        self.changes.append(utc)
        self.utc=utc


class Lab:
    mode='atlas'
    initial=None

    def status(self):
        return {'mode':self.mode}

    def command(self,request):
        assert request['command']=='import_atlas'
        self.initial=request['initial_state']
        self.mode='experiment'
        return {'ok':True}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--label',required=True)
    label=parser.parse_args().label
    assert label.isalnum()
    out=ROOT/'evidence'/('laboratory-independent-clock-'+label+'.json')
    assert not out.exists()
    proof=dict(accepted=False,completed=False,checks=[],sources_sha256={})
    for path in (Path(__file__),STAGE/'preparation.json',STAGE/'app/server.py'):
        proof['sources_sha256'][path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    http=None
    try:
        lab,clock=Lab(),AtlasClock()
        bench=SimpleNamespace(status=lambda:{'active':False,'busy':False,'recovery_required':False})
        for module,cls,obj in [('laboratory','Laboratory',lab),('moon_atlas','Atlas',clock),
                               ('is4_laboratory','ParticleLaboratory',bench),('is5_laboratory','SolarLaboratory',bench),
                               ('is6_spatial_import_laboratory_v2','SpatialLaboratory',bench),('is6_layers_laboratory','LayerLaboratory',bench),
                               ('moon_navigation','Navigation',bench),('timelike_service','Laboratory',bench),
                               ('is5_reference_browser','Library',bench),('star_http','Routes',bench),('star_layer','Layer',bench)]:
            sys.modules[module]=SimpleNamespace(**{cls:lambda *a,obj=obj,**kw:obj})
        spec=spec_from_file_location('candidate_clock_server',STAGE/'app/server.py')
        server=module_from_spec(spec)
        spec.loader.exec_module(server)
        http=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        threading.Thread(target=http.serve_forever,daemon=True).start()
        def request(body):
            r=urllib.request.Request(f'http://127.0.0.1:{http.server_port}/api/solar/experiment',data=json.dumps(body).encode(),
                                     headers={'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(r,timeout=30) as resp:return resp.status,json.load(resp)
            except urllib.error.HTTPError as exc:return exc.code,json.load(exc)
        for invalid in ({'utc':MIDNIGHT,'preserve_atlas_clock':1},{'utc':MIDNIGHT,'preserve_atlas_clock':False},
                        {'utc':'1700-01-01T00:00:00Z','preserve_atlas_clock':True}):
            status,value=request(invalid)
            assert status==400 and not value['ok'] and clock.utc==NOON and lab.initial is None,(status,value)
        proof['checks'].append('rejeicoes_preservam_estado_e_relogio')
        status,value=request({'utc':MIDNIGHT,'preserve_atlas_clock':True})
        assert status==200 and value['ok'] and clock.utc==NOON and not clock.changes,(status,value)
        assert lab.initial['source']['epoch']['utc'].startswith(MIDNIGHT[:-1]) and lab.initial['kind']=='solar_four_physical_centers'
        proof['checks'].append('copia_independente_tem_epoca_solicitada_e_conserva_relogio')
        assert request({'utc':MIDNIGHT,'preserve_atlas_clock':True})[0]==400 and not clock.changes
        lab.mode='atlas'
        status,value=request({'utc':MIDNIGHT})
        assert status==200 and value['ok'] and clock.changes==[MIDNIGHT],(status,value)
        proof['checks'].append('copia_tradicional_conserva_contrato_de_relogio')
        proof.update(accepted=True,completed=True)
    except Exception:
        proof['failure']=traceback.format_exc()
    finally:
        if http:
            http.shutdown()
            http.server_close()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(proof,ensure_ascii=False))
    return 0 if proof['accepted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
