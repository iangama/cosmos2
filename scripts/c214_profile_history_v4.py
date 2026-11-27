"""Keep v3 admission intact and recompute each poll from its raw native pairs."""
import c214_profile_history_v3 as previous
from c214_profile_contract import require


def admit(polls, history, initialization=None, rows=None):
    result = previous.admit(polls, history, initialization, rows)
    frequency = None
    maximum = 0.
    last_finish = None
    for poll in polls:
        instants = []
        for name in ['clock_pair_start', 'clock_pair_finish']:
            pair = poll[name]
            require(set(pair) == {'filetime', 'qpc_before', 'qpc_after', 'frequency', 'abi'}, 'Exact native clock pair required')
            require(all(type(value) is int for value in pair.values()) and pair['abi'] == 1, 'Native pair integer/ABI invalid')
            require(pair['frequency'] > 0 and 0 <= pair['qpc_before'] <= pair['qpc_after'], 'Native pair counters invalid')
            if frequency is None:
                frequency = pair['frequency']
            require(pair['frequency'] == frequency, 'Native pair frequency changed')
            span = (pair['qpc_after']-pair['qpc_before'])/frequency
            require(span <= .001, 'Native pair interval exceeds1ms')
            maximum = max(maximum, span)
            instants.append((pair['qpc_before']+pair['qpc_after'])/(2*frequency))
        start, finish = poll['clock_pair_start'], poll['clock_pair_finish']
        require(start['qpc_after'] <= finish['qpc_before'], 'Native poll pairs overlap')
        if last_finish is not None:
            require(last_finish <= start['qpc_before'], 'Native pairs reordered')
        last_finish = finish['qpc_after']
        require(start['filetime'] == poll['started_filetime'] and finish['filetime'] == poll['finished_filetime'], 'Native pair UTC differs')
        require(abs(instants[0]-poll['started_monotonic_s']) < 1e-10 and
                abs(instants[1]-instants[0]-poll['duration_s']) < 1e-10, 'Native pair monotonic values differ')
    return result | dict(clock_pair_abi=1, frequency=frequency, maximum_pair_span_s=maximum)
