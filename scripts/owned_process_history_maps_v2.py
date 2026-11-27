"""Retained native identity observer with raw poll timings and no cmdline reads."""
import copy
import ctypes as ct
import hashlib
import json
from pathlib import Path
import time

import owned_process_history as legacy
from native_clock_pair_v1 import Clock, FILES as CLOCK_FILES, monotonic

ROOT=Path(__file__).resolve().parents[1]
FILES=[*legacy.FILES,Path(__file__),*CLOCK_FILES,ROOT/'C2-14-MAPAS-PERFIL-REVISAO-D-20261127.md']


class History(legacy.History):
    def __init__(self,session,path):
        super().__init__(session,path)
        self.sources={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in FILES}
        self.paired_clock=Clock()
        self.raw_maximum_poll_gap_s=0.
        self.poll_path=Path(path).with_name('process-polls.jsonl')
        self.poll_stream=self.poll_path.open('x',encoding='utf8',newline='\n')

    def discover(self,entry,parent=None):
        pid=entry['pid']
        if pid in self.records:
            identity=self.records[pid]['identity']
            assert identity['parent']==entry['parent'] and identity['name']==entry['name'],'Retained PID/name/parent changed'
            self.refresh(pid)
            return identity
        assert len(self.records)<512,'Process history budget exhausted'
        handle=self.kernel.OpenProcess(0x101000,False,pid)
        if not handle:raise ct.WinError(ct.get_last_error())
        self.handles[pid]=handle
        value=self.native(pid)
        size=ct.c_uint32(32768);path=ct.create_unicode_buffer(size.value)
        if not self.kernel.QueryFullProcessImageNameW(handle,0,path,ct.byref(size)):
            self.kernel.CloseHandle(self.handles.pop(pid));raise ct.WinError(ct.get_last_error())
        identity=dict(**entry,created_filetime=value['created_filetime'],
          started_unix=(value['created_filetime']-116444736000000000)/1e7,
          executable=path.value,scope_root=pid in self.roots)
        assert Path(identity['executable']).name.lower()==entry['name'].lower(),'Native image differs from Toolhelp entry'
        if parent is not None:
            if identity['created_filetime']<parent['created_filetime']:
                self.old_parent_links[pid]=dict(identity=identity,parent_created_filetime=parent['created_filetime'])
                self.kernel.CloseHandle(self.handles.pop(pid));return None
            identity['parent_created_filetime']=parent['created_filetime']
        record=dict(identity=identity,first_observed_filetime=value['observed_filetime'],exit=None,last_native=value,
          command_line=None,command_line_policy='Not collected by the high-frequency native observer; host checks root launch arguments separately.')
        self.records[pid]=record
        self.emit('birth',record=copy.deepcopy(record))
        self.refresh(pid)
        return identity

    def step(self):
        start=self.paired_clock.read();began=monotonic(start);previous=self.previous_poll
        initial_count=self.polls
        try:return super().step()
        finally:
            finish=self.paired_clock.read();ended=monotonic(finish)
            gap=None if previous is None else began-previous
            if gap is not None:self.raw_maximum_poll_gap_s=max(self.raw_maximum_poll_gap_s,gap)
            self.previous_poll=began
            self.maximum_poll_gap_s=self.raw_maximum_poll_gap_s
            row=dict(index=initial_count,started_filetime=start['filetime'],finished_filetime=finish['filetime'],
              started_monotonic_s=began,duration_s=ended-began,gap_s=gap,
              clock_pair_start=start,clock_pair_finish=finish,
              completed=self.polls==initial_count+1)
            self.poll_stream.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
            self.poll_stream.flush()

    def snapshot(self):
        result=super().snapshot()
        result['generation']=dict(id='cosmos2:retained-native-history-maps-v2',version='0.3.0',source_sha256=self.sources)
        return result

    def close(self):
        super().close()
        self.poll_stream.close()
