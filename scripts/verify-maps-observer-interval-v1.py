"""A real scheduling delay must remain in both clocks; no discarded native poll."""
from pathlib import Path
import ctypes as ct
import hashlib
import io
import json
import time
from unittest.mock import patch
import owned_process_history_maps_v1 as revised
import owned_process_history as legacy
import c214_profile_history_v3 as admission

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/maps-observer-interval-20261126a.json'


def main():
    assert not OUT.exists()
    h=revised.History.__new__(revised.History)
    h.kernel=ct.WinDLL('kernel32',use_last_error=True)
    h.kernel.GetSystemTimePreciseAsFileTime.argtypes=[ct.POINTER(legacy.FileTime)]
    h.previous_poll=None;h.polls=0;h.maximum_poll_gap_s=0.;h.raw_maximum_poll_gap_s=0.;h.poll_stream=io.StringIO()
    def delayed(self):
        time.sleep(.035)
        self.previous_poll=time.perf_counter();self.polls+=1
        return {},[]
    with patch.object(legacy.History,'step',delayed):
        for _ in range(4):h.step();time.sleep(.01)
    polls=[json.loads(line) for line in h.poll_stream.getvalue().splitlines()]
    assert len(polls)==4 and all(p['duration_s']>=.035 for p in polls)
    accepted=admission.admit(polls,dict(polls=h.polls,maximum_poll_gap_s=h.maximum_poll_gap_s))
    result=dict(accepted=True,completed=True,polls=polls,admission=accepted,
        source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),Path(revised.__file__),ROOT/'C2-14-MAPAS-PERFIL-REVISAO-B-20261126.md']},
        scope='Clock-interval fixture with real35ms delay and unchanged10ms/250ms admission; no Cosmos2 UI, process-gauge or performance acceptance.')
    OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(accepted=True,polls=len(polls),minimum_duration_s=min(p['duration_s'] for p in polls))))


if __name__=='__main__':main()
