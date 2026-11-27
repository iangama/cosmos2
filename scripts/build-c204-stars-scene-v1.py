"""Create an isolated100k SI point file and proposed asset; native loading and admission follow separately."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math
import shutil
import sqlite3
import sys
import traceback
import spiceypy as spice

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/c204-stars-scene-source-v1'
sys.path.insert(0,str(SOURCE))
import star_scene_geometry as geometry
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder=ROOT/f'output/c204-stars-scene-{args.label}';out=ROOT/f'evidence/c204-stars-scene-export-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    report=dict(accepted=False,completed=False,rows=0,scope='Isolated new SI scene export only. No independent coordinate admission, actual native parser/renderer load, selection, performance or product change.')
    connection=None
    try:
        index=ROOT/'output/c204-stars-index-20261127a';index_manifest=index/'index.json';metadata=json.loads(index_manifest.read_text())
        admission_path=ROOT/'evidence/c204-stars-audit-20261127a.json';admission=json.loads(admission_path.read_text())
        assert admission['accepted'] and admission['completed'] and admission['rows']==100000
        assert all(sha(ROOT/name)==value for name,value in admission['source_sha256'].items())
        assert sha(index/'catalogue.sqlite3')==metadata['database_sha256']
        assert metadata['epoch']==geometry.EPOCH and metadata['frame']=='ICRS' and metadata['units']['position']=='pc'
        native_names=['src/data/csvloader.cpp','src/data/datamapping.cpp',
            'include/openspace/util/distanceconstants.h','modules/base/rendering/pointcloud/renderablepointcloud.cpp',
            'modules/base/rendering/pointcloud/renderablepointcloud.h']
        saved_sources=folder/'native-contract-sources';saved_sources.mkdir()
        native={}
        for name in native_names:
            source=ROOT/'.upstream/openspace'/name;target=saved_sources/source.name;shutil.copy2(source,target)
            assert sha(source)==sha(target);native[name]=dict(copy=target.relative_to(ROOT).as_posix(),sha256=sha(target))
        sources={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),SOURCE/'star_scene_geometry.py',index_manifest,
            admission_path,ROOT/'C2-04-ESTRELAS-CENA-CONTRATO-20261127.md']}
        rotation=spice.pxform('J2000','GALACTIC',0.0).tolist()
        path=folder/'stars.csv';identities=hashlib.sha256();maximum_float_relative=0.;maximum_float_m=0.;maximum_sigma_ratio=0.
        connection=sqlite3.connect((index/'catalogue.sqlite3').as_uri()+'?mode=ro',uri=True)
        with path.open('x',encoding='utf8',newline='') as stream:
            writer=csv.writer(stream,lineterminator='\n');writer.writerow(geometry.CSV_COLUMNS)
            for ordinal,source_id,payload in connection.execute('SELECT ordinal,source_id,payload FROM stars ORDER BY ordinal'):
                record=json.loads(payload);assert ordinal==report['rows'] and type(source_id) is str and record['id']=='gaia:dr3:'+source_id
                position=geometry.render_position(record,rotation);writer.writerow([*(format(value,'.17g') for value in position),record['id']])
                identities.update((record['id']+'\n').encode())
                rounded=geometry.float32_position(position);error=math.dist(position,rounded)
                distance=record['position_estimate']['distance_pc']*geometry.PARSEC_M
                sigma=record['position_estimate']['formal_radial_sigma_pc']*geometry.PARSEC_M
                maximum_float_relative=max(maximum_float_relative,error/distance);maximum_float_m=max(maximum_float_m,error)
                maximum_sigma_ratio=max(maximum_sigma_ratio,error/sigma)
                report['rows']=ordinal+1
        connection.close();connection=None
        assert report['rows']==100000 and path.stat().st_size<=24*1024**2 and maximum_float_relative<=1.2e-7
        asset=folder/'gaia-fixed.asset'
        asset.write_text('''-- Proposed isolated catalogue layer; no auto-install or physical stellar radii.
local Node = {
  Identifier = "CosmosGaiaDR3Fixed2016", Parent = "Root",
  Renderable = {
    Type = "RenderablePointCloud", Enabled = false,
    File = asset.resource("stars.csv"), Unit = "m", UseCaching = false,
    DataMapping = { X = "x", Y = "y", Z = "z", Name = "id" },
    Coloring = { FixedColor = { 0.55, 0.80, 1.0 } }
  },
  GUI = { Name = "Gaia DR3 · posições estimadas J2016.0", Path = "/Cosmos2/Estrelas" }
}
asset.onInitialize(function() openspace.addSceneGraphNode(Node) end)
asset.onDeinitialize(function() openspace.removeSceneGraphNode(Node) end)
''',encoding='utf8')
        manifest=dict(format='c204.gaia-scene-positions/0.1.0',rows=report['rows'],frame='GALACTIC',origin='Solar System Barycenter',
            epoch=geometry.EPOCH,unit='m',source_frame='ICRS',rotation=rotation,rotation_definition='SPICE built-in J2000→GALACTIC; existing Atlas display convention',
            parsec_m=geometry.PARSEC_M,parsec_definition='648000*149597870700/pi m',
            file='stars.csv',file_sha256=sha(path),asset='gaia-fixed.asset',asset_sha256=sha(asset),
            columns=geometry.CSV_COLUMNS,id_column='id',native_name_mapping='Name=id; original string preserved',
            ordered_ids_sha256=identities.hexdigest(),source_manifest_sha256=sha(index_manifest),
            source_database_sha256=metadata['database_sha256'],native_contract_sources=native,
            predicted_float32=dict(maximum_relative=maximum_float_relative,maximum_position_error_m=maximum_float_m,
                maximum_error_over_formal_radial_sigma=maximum_sigma_ratio,actual_native_loading_measured=False),
            position_method='inverse_parallax_at_catalogue_epoch',kinematic_propagation=False,
            display='Fixed illustrative point markers; size/color are display choices, not measured radius/luminosity',
            source_sha256=sources,spice_version=spice.tkvrsn('TOOLKIT'),spiceypy_version=spice.__version__)
        manifest_path=folder/'scene.json';manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        assert all(sha(ROOT/name)==value for name,value in sources.items())
        report.update(completed=True,manifest=manifest_path.relative_to(ROOT).as_posix(),manifest_sha256=sha(manifest_path),
            source_sha256=sources,csv_bytes=path.stat().st_size,predicted_float32=manifest['predicted_float32'])
    except Exception:report['failure']=traceback.format_exc()
    finally:
        if connection:connection.close()
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='source_sha256'},ensure_ascii=False),flush=True)
    return 0 if report['completed'] else 1


if __name__=='__main__':raise SystemExit(main())
