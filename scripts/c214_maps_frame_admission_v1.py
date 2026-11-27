"""The declared1440x900 map framebuffer with the unchanged native frame rules."""
import math
from c214_maps_profile_contract_v1 import require,LIMITS


def frames(capture, wall_s, *, steady):
    require(capture['width'] == 1440 and capture['height'] == 900, 'Framebuffer dimensions differ')
    require(capture['invalid_samples'] == 0 and capture['capacity_reached'] is False, 'Native frame data invalid or truncated')
    raw = capture['samples_s']
    if isinstance(raw, dict):
        require(set(raw) == {str(index) for index in range(1, len(raw) + 1)}, 'Native frame indices differ')
        raw = [raw[str(index)] for index in range(1, len(raw) + 1)]
    require(isinstance(raw, list) and all(type(value) in (int, float) and math.isfinite(value) and value > 0 for value in raw), 'Invalid native frame duration')
    values = raw[1:] if steady else raw
    require(values, 'Empty native frame interval')
    ordered = sorted(values)
    def percentile(q):
        position = (len(ordered) - 1) * q
        a, b = math.floor(position), math.ceil(position)
        return ordered[a] + (ordered[b] - ordered[a]) * (position - a)
    result = dict(frames=len(values), excluded_initial_intervals=1 if steady else 0,
                  interval_s=math.fsum(values), median_ms=percentile(.5) * 1000,
                  p95_ms=percentile(.95) * 1000, p99_ms=percentile(.99) * 1000,
                  maximum_ms=max(values) * 1000, over_100ms=sum(value > .1 for value in values))
    if steady:
        require(len(values) > 1000 and abs(result['interval_s'] - 60) < .5 and abs(wall_s - 60) < .5, 'Frame interval does not cover the60second stable window')
        require(all(result[key] <= LIMITS[key] for key in ['median_ms', 'p95_ms', 'p99_ms', 'over_100ms']), 'Stable frame limits exceeded')
    return result | dict(framebuffer_width=capture['width'],framebuffer_height=capture['height'])
