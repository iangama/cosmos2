"""Read independently timestamped UTC/QPC pairs within one sealed native call."""
from pathlib import Path
import ctypes as ct
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT/'output/native-clock-pair-v1/build-receipt.json'
DLL = ROOT/'build/native-clock-pair-v1/Release/cosmos2_clock_pair.dll'
FILES = [Path(__file__), BUILD, DLL, ROOT/'scripts/native_clock_pair_v1/clock_pair.cpp',
         ROOT/'scripts/native_clock_pair_v1/CMakeLists.txt', ROOT/'scripts/build-native-clock-pair-v1.ps1']
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


class RawPair(ct.Structure):
    _fields_ = [(key, ct.c_uint64) for key in ['filetime', 'qpc_before', 'qpc_after', 'frequency', 'abi']]


class Clock:
    def __init__(self):
        receipt = json.loads(BUILD.read_text(encoding='utf-8-sig'))
        assert receipt['schema'] == receipt['abi'] == 1
        assert ROOT/receipt['dll'] == DLL and sha(DLL) == receipt['dll_sha256']
        assert all(sha(ROOT/name) == digest for name, digest in receipt['source_sha256'].items())
        self.library = ct.CDLL(str(DLL))
        self.library.c2_clock_pair.argtypes = [ct.POINTER(RawPair)]
        self.library.c2_clock_pair.restype = ct.c_int

    def read(self):
        raw = RawPair()
        assert self.library.c2_clock_pair(ct.byref(raw)) == 1, 'Native paired clock failed.'
        return {key: int(getattr(raw, key)) for key, _ in raw._fields_}


def monotonic(pair):
    return (pair['qpc_before']+pair['qpc_after'])/(2*pair['frequency'])
