"""Strict admission of the new point-file envelope; authoritative IDs never become floating point."""
import csv
import math
import re

COLUMNS=['x','y','z','id']


def identity(value):
    if type(value) is not str or not re.fullmatch(r'gaia:dr3:[1-9][0-9]{0,18}',value):
        raise ValueError('Canonical textual Gaia identifier required.')
    if int(value[len('gaia:dr3:'):])>2**63-1:raise ValueError('Gaia identifier outside signed64bit range.')
    return value


def envelope(metadata,rotation):
    if (metadata.get('format')!='c204.gaia-scene-positions/0.1.0' or metadata.get('rows')!=100000 or
        metadata.get('unit')!='m' or metadata.get('frame')!='GALACTIC' or metadata.get('source_frame')!='ICRS' or
        metadata.get('origin')!='Solar System Barycenter' or metadata.get('epoch')!=dict(julian_year=2016.0,scale='TCB') or
        metadata.get('columns')!=COLUMNS or metadata.get('id_column')!='id' or
        metadata.get('native_name_mapping')!='Name=id; original string preserved' or
        metadata.get('rotation')!=rotation or metadata.get('kinematic_propagation') is not False):
        raise ValueError('Incompatible point-file frame, epoch, unit, mapping or rotation.')


def records(path,expected_rows=100000):
    seen=set();count=0
    with path.open(encoding='utf8',newline='') as stream:
        reader=csv.reader(stream,strict=True)
        if next(reader,None)!=COLUMNS:raise ValueError('Invalid point-file header.')
        for count,row in enumerate(reader,1):
            if count>expected_rows or len(row)!=4:raise ValueError('Unexpected point-file row shape/count.')
            position=[float(value) for value in row[:3]]
            if not all(math.isfinite(value) for value in position) or math.hypot(*position)<=0:
                raise ValueError('Nonfinite or degenerate point position.')
            source=identity(row[3])
            if source in seen:raise ValueError('Duplicate source in point file.')
            seen.add(source)
            yield count-1,source,position
    if count!=expected_rows:raise ValueError('Truncated point file.')
