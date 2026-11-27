"""Exercise the real retained-process observer under archived-JSON contention, without UI access."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import threading
import time
import traceback

import owned_process_history_maps_v2 as observation
import c214_profile_history_v4 as admission
import expanded_residency_history_audit_v2 as identity

ROOT = Path(__file__).resolve().parents[1]
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    assert args.label and len(args.label) <= 20 and all(value in 'abcdefghijklmnopqrstuvwxyz0123456789-' for value in args.label)
    folder = ROOT/f'output/maps-observer-contention-{args.label}'
    out = ROOT/f'evidence/maps-observer-contention-{args.label}.json'
    assert not out.exists() and not folder.exists()
    folder.mkdir()
    data = ROOT/'output/c214-maps-profile-20261127b/http-objects/1417e6bfab3011407fa372331f0cfdcbc88729b81ea662531da355a43d645146.json'
    raw = data.read_bytes()
    assert len(raw) == 2498985 and sha(data) == data.stem
    files = [Path(__file__), *observation.FILES, Path(admission.__file__), Path(admission.previous.__file__),
             ROOT/'C2-14-MAPAS-PERFIL-CONTENCAO-20261127.md', data, ROOT/'output/session.json']
    sources = {path.relative_to(ROOT).as_posix(): sha(path) for path in files}
    session = json.loads((ROOT/'output/session.json').read_text(encoding='utf-8-sig'))
    report = dict(accepted=False, completed=False, session=session, source_sha256=sources, snapshots=[],
        scope='Retained native process/paired-clock observation under archived2.5MB JSON contention. No CDP, UI activation, input, desktop capture or product commands. Does not accept map graphics, RAM/GPU, science or integrated experience.')
    stop = threading.Event()
    reads, errors = [], []

    def load():
        try:
            count = 0
            while not stop.is_set():
                value = json.loads(raw)
                assert value['phase'] == 'complete'
                count += 1
                stop.wait(.005)
            reads.append(count)
        except Exception:
            errors.append(traceback.format_exc())

    thread = threading.Thread(target=load, daemon=True)
    tracker = observation.History(session, folder/'process-history.jsonl')
    try:
        thread.start()
        tracker.start()
        began = time.perf_counter()
        report['started_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        while time.perf_counter()-began < 32:
            report['snapshots'].append(tracker.snapshot())
            time.sleep(min(.5, max(0, 32-(time.perf_counter()-began))))
        report['duration_s'] = time.perf_counter()-began
        report['finished_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
    except Exception:
        report['failure'] = traceback.format_exc()
    finally:
        stop.set()
        thread.join(timeout=5)
        try:
            tracker.close()
            report['native_history'] = tracker.export()
        except Exception:
            report['observer_failure'] = traceback.format_exc()
        report['json_reads'] = reads[0] if reads else 0
        report['load_errors'] = errors
    try:
        assert not report.get('failure') and not report.get('observer_failure') and not errors and not thread.is_alive()
        assert 32 <= report['duration_s'] <= 40 and report['json_reads'] >= 100
        poll_path = folder/'process-polls.jsonl'
        polls = [json.loads(line) for line in poll_path.read_text().splitlines()]
        assert len(polls) >= 500
        report['admission'] = admission.admit(polls, report['native_history'],
            dict(started_utc=report['started_utc'], finished_utc=report['finished_utc']))
        identity.records(report['native_history'], session)
        assert all(sha(ROOT/name) == digest for name, digest in sources.items())
        report.update(accepted=True, completed=True)
    except Exception:
        report['admission_failure'] = traceback.format_exc()
    for name in ['process-polls.jsonl', 'process-history.jsonl']:
        report[name+'_sha256'] = sha(folder/name)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({key: report.get(key) for key in ['accepted', 'completed', 'duration_s', 'json_reads', 'admission', 'failure', 'observer_failure', 'admission_failure']}), flush=True)
    return 0 if report['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
