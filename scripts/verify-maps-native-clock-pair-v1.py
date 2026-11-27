"""Expose a35ms native-to-Python handoff delay without accepting altered polls."""
from pathlib import Path
import argparse
import copy
import ctypes as ct
import hashlib
import io
import json
import time
from unittest.mock import patch

import owned_process_history as legacy
import owned_process_history_maps_v1 as previous
import owned_process_history_maps_v2 as revised
import native_clock_pair_v1 as native
import c214_profile_history_v4 as admission

ROOT = Path(__file__).resolve().parents[1]
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


def stub(self):
    self.previous_poll = time.perf_counter()
    self.polls += 1
    return {}, []


class DelayedPair:
    def __init__(self):
        self.clock = native.Clock()
        self.calls = 0

    def read(self):
        pair = self.clock.read()
        self.calls += 1
        if self.calls % 2:
            time.sleep(.035)
        return pair


def observer(cls):
    value = cls.History.__new__(cls.History)
    value.previous_poll = None
    value.polls = 0
    value.maximum_poll_gap_s = value.raw_maximum_poll_gap_s = 0.
    value.poll_stream = io.StringIO()
    return value


def rejected(callback):
    try:
        callback()
    except (ValueError, AssertionError, KeyError) as error:
        return str(error)
    raise AssertionError('Invalid instrument fixture was accepted.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label and len(args.label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    out = ROOT/f'evidence/maps-native-clock-pair-{args.label}.json'
    assert not out.exists()
    new, old = observer(revised), observer(previous)
    new.paired_clock = DelayedPair()
    old.kernel = ct.WinDLL('kernel32', use_last_error=True)
    old.kernel.GetSystemTimePreciseAsFileTime.argtypes = [ct.POINTER(legacy.FileTime)]
    old.calls = 0

    def old_clock(self):
        instant = legacy.History.clock(self)
        self.calls += 1
        if self.calls % 2:
            time.sleep(.035)
        return instant

    with patch.object(legacy.History, 'step', stub):
        for _ in range(4):
            new.step()
            time.sleep(.01)
        with patch.object(previous.History, 'clock', old_clock):
            for _ in range(4):
                old.step()
                time.sleep(.01)
    polls = [json.loads(line) for line in new.poll_stream.getvalue().splitlines()]
    old_polls = [json.loads(line) for line in old.poll_stream.getvalue().splitlines()]
    summary = dict(polls=new.polls, maximum_poll_gap_s=new.maximum_poll_gap_s)
    assert len(polls) == 4 and all(row['duration_s'] >= .035 for row in polls)
    accepted = admission.admit(polls, summary)
    refusals = dict(old_handoff=rejected(lambda: admission.previous.admit(old_polls,
        dict(polls=old.polls, maximum_poll_gap_s=old.maximum_poll_gap_s))))
    assert refusals['old_handoff'] == 'Native poll clocks disagree'
    changed = copy.deepcopy(polls)
    changed[1]['duration_s'] += .020
    refusals['changed_duration'] = rejected(lambda: admission.admit(changed, summary))
    changed_pair = copy.deepcopy(polls)
    changed_pair[1]['clock_pair_start']['filetime'] += 1
    refusals['changed_pair'] = rejected(lambda: admission.admit(changed_pair, summary))
    refusals['dropped_poll'] = rejected(lambda: admission.admit(polls[1:], summary))
    wide_pair = copy.deepcopy(polls)
    wide_pair[1]['clock_pair_start']['qpc_after'] += int(.002*wide_pair[1]['clock_pair_start']['frequency'])
    refusals['wide_native_interval'] = rejected(lambda: admission.admit(wide_pair, summary))
    sources = [Path(__file__), Path(revised.__file__), Path(admission.__file__), Path(admission.previous.__file__),
               *native.FILES, ROOT/'C2-14-MAPAS-PERFIL-REVISAO-D-20261127.md']
    result = dict(accepted=True, completed=True, polls=polls, old_polls=old_polls, admission=accepted, refusals=refusals,
        source_sha256={path.relative_to(ROOT).as_posix(): sha(path) for path in sources},
        scope='Real native paired-clock fixture with35ms post-capture handoff delay, unchanged10ms/250ms admission plus1ms pair bound. Old observation and tampered/dropped polls refused. No product/science, process-gauge or performance acceptance.')
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps(dict(accepted=True, polls=len(polls), admission=accepted, refusals=refusals)), flush=True)


if __name__ == '__main__':
    main()
