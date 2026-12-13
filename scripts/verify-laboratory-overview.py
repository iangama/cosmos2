"""Validate the initial solar framing against real saved positions without touching the renderer."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT/'output/creative-laboratory-overview-staging'
sys.path.insert(0,str(STAGE/'app'))
from laboratory import Laboratory


def read(path):
    return json.loads(path.read_bytes())


def check(physics):
    before = copy.deepcopy(physics)
    view = object.__new__(Laboratory)
    positions = view._display_positions(physics['bodies'],physics['atlas_initial'])
    center = [(min(row[k] for row in positions)+max(row[k] for row in positions))/2 for k in range(3)]
    labels, camera, up = view._solar_overview(physics,positions,center)
    assert before == physics
    assert 'Terra / Lua' in labels and 'Júpiter' in labels and 'Sol' in labels
    assert labels.count('.Renderable.Enabled",true)')==3
    assert math.isclose(math.hypot(*up),1.) and math.hypot(*camera)>=3.79*max(math.dist(p,center) for p in positions)
    assert abs(sum(a*b for a,b in zip(camera,up)))/math.hypot(*camera)<1e-10
    assert 'Anchor="LabFrame"' in view._navigation('LabFrame',camera,up)
    return dict(epoch=physics['atlas_initial']['source']['epoch']['utc'],position=camera,up=up)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--label',required=True)
    label = parser.parse_args().label
    assert label.isalnum()
    out = ROOT/'evidence'/f'laboratory-overview-{label}.json'
    assert not out.exists()
    saved = ROOT/'evidence/native-laboratory-events-20261212a.json'
    physics = read(saved)['owner_phase_after']
    checks = [check(physics)]
    for i,body in enumerate(physics['bodies']):
        body['position']=[i,0.,0.]
    checks.append(dict(check(physics),synthetic_collinear=True))
    prep = STAGE/'preparation.json'
    inputs = [Path(__file__),saved,prep,*(STAGE/n for n in read(prep)['changed'])]
    sources = {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    proof = dict(accepted=True,completed=True,installed=False,native_user_flow_accepted=False,
                 checks=checks,sources_sha256=sources)
    out.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
    print(checks)


if __name__=='__main__':
    main()
