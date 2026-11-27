"""Measure standalone MSVC float32 conversion against the accepted point file, preserving textual names."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import struct
import subprocess
import traceback
import c204_stars_scene_admission_v1 as admission

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);args=parser.parse_args()
    assert args.label and len(args.label)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.label)
    folder=ROOT/f'output/c204-stars-cpp-parser-{args.label}';out=ROOT/f'evidence/c204-stars-cpp-parser-{args.label}.json'
    assert not folder.exists() and not out.exists();folder.mkdir()
    report=dict(accepted=False,completed=False,rows=0,actual_openspace_loading=False)
    try:
        build_path=ROOT/'output/c204-stars-parser-build-v1/build-receipt.json';build=json.loads(build_path.read_text(encoding='utf-8-sig'))
        assert all(sha(ROOT/name)==value for name,value in build['source_sha256'].items())
        executable=ROOT/build['exe'];assert sha(executable)==build['exe_sha256']
        audit_path=ROOT/'evidence/c204-stars-scene-audit-20261127a.json';audit=json.loads(audit_path.read_text())
        assert audit['accepted'] and audit['completed'] and audit['rows']==100000
        assert all(sha(ROOT/name)==value for name,value in audit['source_sha256'].items())
        manifest_path=ROOT/'output/c204-stars-scene-20261127a/scene.json';metadata=json.loads(manifest_path.read_text())
        source=manifest_path.parent/metadata['file'];assert sha(source)==metadata['file_sha256']
        protected={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'output/session.json',ROOT/'config/local-working-product.json']}
        binary=folder/'parsed-float32.bin'
        process=subprocess.run([str(executable),str(source),str(binary)],capture_output=True,timeout=30,check=True)
        (folder/'stdout.txt').write_bytes(process.stdout);(folder/'stderr.txt').write_bytes(process.stderr)
        assert json.loads(process.stdout)==dict(completed=True,rows=100000)
        names=hashlib.sha256();maximum_relative=maximum_m=0.
        with binary.open('rb') as stream:
            assert stream.read(8)==b'C2GF321\n' and struct.unpack('<Q',stream.read(8))==(100000,)
            for ordinal,identifier,position in admission.records(source):
                converted=stream.read(12);length,=struct.unpack('<H',stream.read(2));name=stream.read(length).decode('ascii')
                assert converted==struct.pack('<fff',*position),'MSVC conversion differs from predicted float32.'
                assert name==identifier and type(name) is str
                names.update((name+'\n').encode());rounded=struct.unpack('<fff',converted)
                error=math.dist(position,rounded);maximum_m=max(maximum_m,error);maximum_relative=max(maximum_relative,error/math.hypot(*position))
                report['rows']=ordinal+1
            assert stream.read()==b''
        assert report['rows']==100000 and names.hexdigest()==metadata['ordered_ids_sha256']
        assert maximum_relative<=1.2e-7
        assert maximum_m==metadata['predicted_float32']['maximum_position_error_m']
        assert all(sha(ROOT/name)==value for name,value in protected.items())
        report.update(accepted=True,completed=True,returncode=process.returncode,all300000float_values_bit_equal=True,
            all100000text_names_equal=True,maximum_relative_display_error=maximum_relative,maximum_position_error_m=maximum_m,
            binary_sha256=sha(binary),binary_bytes=binary.stat().st_size,protected_sha256=protected,
            source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),Path(admission.__file__),build_path,audit_path,manifest_path]},
            executable_sha256=build['exe_sha256'],compiler_sha256=build['compiler_sha256'],
            scope='Standalone MSVC std::from_chars on generated simple CSV only:300kfloat values bit-equal to predicted rounding and100kName strings unchanged. Not full GhoulCSV/OpenSpace loading, graph, GPU, native UI, selection or performance acceptance.')
    except Exception:report['failure']=traceback.format_exc()
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['source_sha256','protected_sha256']},ensure_ascii=False),flush=True)
    return 0 if report['accepted'] else 1


if __name__=='__main__':raise SystemExit(main())
