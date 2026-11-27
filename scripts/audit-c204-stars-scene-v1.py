"""Audit only new Gaia display coordinates/IDs/units, with64independent80dps references and corrupt fixtures."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math
import sqlite3
import sys
import traceback

import mpmath as mp
import numpy as np
import spiceypy as spice
import c204_stars_scene_admission_v1 as admission

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'output/c204-stars-scene-source-v1'))
import star_scene_geometry as geometry
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    out=ROOT/f'evidence/c204-stars-scene-audit-{args.label}.json';folder=ROOT/f'output/c204-stars-scene-audit-{args.label}'
    assert not out.exists() and not folder.exists();folder.mkdir()
    proof=dict(accepted=False,completed=False,rows=0,refusals=[],high_precision=[])
    connection=None
    try:
        build_path=ROOT/f'evidence/c204-stars-scene-export-{args.label}.json';built=json.loads(build_path.read_text())
        assert built['completed'] and not built.get('failure') and built['rows']==100000
        manifest_path=ROOT/built['manifest'];assert sha(manifest_path)==built['manifest_sha256']
        metadata=json.loads(manifest_path.read_text());source=manifest_path.parent/metadata['file']
        rotation=spice.pxform('J2000','GALACTIC',0.).tolist();admission.envelope(metadata,rotation)
        assert rotation==spice.pxform('J2000','GALACTIC',1e9).tolist()
        matrix=np.array(rotation);orthogonal=float(np.max(np.abs(matrix@matrix.T-np.eye(3))))
        determinant=float(np.linalg.det(matrix));assert orthogonal<=3e-15 and abs(determinant-1)<=3e-15
        assert sha(source)==metadata['file_sha256'] and source.stat().st_size<=24*1024**2
        assert sha(manifest_path.parent/metadata['asset'])==metadata['asset_sha256']
        for item in metadata['native_contract_sources'].values():assert sha(ROOT/item['copy'])==item['sha256']
        assert all(sha(ROOT/name)==seal for name,seal in built['source_sha256'].items())
        index=ROOT/'output/c204-stars-index-20261127a';index_metadata=json.loads((index/'index.json').read_text())
        assert sha(index/'index.json')==metadata['source_manifest_sha256']
        database=index/'catalogue.sqlite3';before=sha(database);assert before==metadata['source_database_sha256']==index_metadata['database_sha256']
        connection=sqlite3.connect(database.as_uri()+'?mode=ro',uri=True)
        stored=connection.execute('SELECT ordinal,source_id,payload FROM stars ORDER BY ordinal')
        chosen={round(i*99999/63) for i in range(64)};identities=hashlib.sha256()
        maximum=mp.mpf(0);maximum_float_relative=0.;maximum_float_m=0.;maximum_sigma_ratio=0.
        with mp.workdps(80):
            pc=mp.mpf(648000)*149597870700/mp.pi
            parsec_error=abs(mp.mpf(geometry.PARSEC_M)/pc-1);assert parsec_error<=mp.mpf('3e-16')
            rotation_mp=[[mp.mpf(repr(v)) for v in row] for row in rotation]
            for parsed,saved in zip(admission.records(source),stored,strict=True):
                ordinal,source_id,position=parsed;stored_ordinal,stored_id,payload=saved;record=json.loads(payload)
                assert ordinal==stored_ordinal and source_id==record['id']=='gaia:dr3:'+stored_id
                expected=geometry.render_position(record,rotation);assert position==expected
                identities.update((source_id+'\n').encode())
                distance=record['position_estimate']['distance_pc']*geometry.PARSEC_M
                assert abs(math.hypot(*position)/distance-1)<=2e-14
                rounded=geometry.float32_position(position);error=math.dist(position,rounded)
                maximum_float_relative=max(maximum_float_relative,error/distance);maximum_float_m=max(maximum_float_m,error)
                maximum_sigma_ratio=max(maximum_sigma_ratio,error/(record['position_estimate']['formal_radial_sigma_pc']*geometry.PARSEC_M))
                if ordinal in chosen:
                    values=record['source_values'];alpha=mp.mpf(repr(values['ra']))*mp.pi/180;delta=mp.mpf(repr(values['dec']))*mp.pi/180
                    radial=mp.mpf(1000)/mp.mpf(repr(values['parallax']))
                    icrs=[radial*mp.cos(delta)*mp.cos(alpha),radial*mp.cos(delta)*mp.sin(alpha),radial*mp.sin(delta)]
                    reference=[mp.fsum(a*b for a,b in zip(row,icrs,strict=True))*pc for row in rotation_mp]
                    relative=mp.sqrt(mp.fsum((mp.mpf(p)-q)**2 for p,q in zip(position,reference,strict=True)))/(radial*pc)
                    assert relative<=mp.mpf('2e-14');maximum=max(maximum,relative)
                    proof['high_precision'].append(dict(ordinal=ordinal,id=source_id,relative_error=float(relative)))
                proof['rows']=ordinal+1
        assert proof['rows']==100000 and len(proof['high_precision'])==64
        assert identities.hexdigest()==metadata['ordered_ids_sha256']
        assert maximum_float_relative<=1.2e-7
        assert metadata['predicted_float32']==dict(maximum_relative=maximum_float_relative,maximum_position_error_m=maximum_float_m,
            maximum_error_over_formal_radial_sigma=maximum_sigma_ratio,actual_native_loading_measured=False)
        for axis in range(3):
            for sign in [-1,1]:
                position=[0.,0.,0.];position[axis]=sign
                transformed=geometry.render_position(dict(position_estimate=dict(icrs_pc=position)),rotation)
                assert all(math.isclose(v,sign*rotation[row][axis]*geometry.PARSEC_M,rel_tol=2e-15,abs_tol=1) for row,v in enumerate(transformed))
        def refuse(name,callback):
            try:callback()
            except (ValueError,TypeError):proof['refusals'].append(name);return
            raise AssertionError('Corrupt scene input accepted: '+name)
        for name,field,value in [('wrong_unit','unit','pc'),('wrong_frame','frame','ICRS'),('wrong_source_frame','source_frame','FK5'),
            ('wrong_origin','origin','Sun'),('wrong_scale','epoch',dict(julian_year=2016.,scale='UTC')),
            ('wrong_epoch','epoch',dict(julian_year=2026.,scale='TCB')),('numeric_id_mapping','native_name_mapping','id=float'),
            ('transposed_rotation','rotation',matrix.T.tolist()),('invented_propagation','kinematic_propagation',True)]:
            altered=copy.deepcopy(metadata);altered[field]=value;refuse(name,lambda v=altered:admission.envelope(v,rotation))
        for value in [9007199254740993,'gaia:dr3:01','gaia:dr3:9223372036854775808']:
            refuse('invalid_id_'+str(value),lambda v=value:admission.identity(v))
        good='x,y,z,id\n1,2,3,gaia:dr3:9007199254740993\n4,5,6,gaia:dr3:9007199254740995\n'
        cases={'duplicate':good.replace('9007199254740995','9007199254740993'),'truncated':good.rsplit('\n',2)[0]+'\n',
            'nan':good.replace('1,2,3,','NaN,2,3,'),'inf':good.replace('1,2,3,','Inf,2,3,'),
            'extra_field':good.replace('1,2,3,','1,2,3,4,'),'missing_id':good.replace('gaia:dr3:9007199254740993',''),
            'bad_header':good.replace('x,y,z,id','x,y,z,numeric_id'),'numeric_suffix_junk':good.replace('1,2,3,','1junk,2,3,')}
        for name,text in cases.items():
            path=folder/(name+'.csv');path.write_text(text,encoding='utf8');refuse(name,lambda p=path:list(admission.records(p,2)))
        good_path=folder/'text-identities.csv';good_path.write_text(good,encoding='utf8')
        assert [value[1] for value in admission.records(good_path,2)]==['gaia:dr3:9007199254740993','gaia:dr3:9007199254740995']
        connection.close();connection=None;assert sha(database)==before
        assert all(sha(ROOT/name)==seal for name,seal in built['source_sha256'].items())
        proof.update(accepted=True,completed=True,maximum_relative_science_error=float(maximum),parsec_relative_error=float(parsec_error),
            orthogonality_error=orthogonal,determinant=determinant,axis_fixtures=6,csv_bytes=source.stat().st_size,
            predicted_float32=metadata['predicted_float32'],source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in
                [Path(__file__),Path(admission.__file__),Path(geometry.__file__),build_path,manifest_path]},
            scope='Only new100k SI point-file geometry/IDs/order/envelope and64independent80dps references admitted;6axis fixtures/20refusals. Float32 error is predicted, actual native parser/renderer/selection/performance/product delivery still pending.')
    except Exception:proof['failure']=traceback.format_exc()
    finally:
        if connection:connection.close()
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in proof.items() if k not in ['source_sha256','high_precision']},ensure_ascii=False),flush=True)
    return 0 if proof['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
