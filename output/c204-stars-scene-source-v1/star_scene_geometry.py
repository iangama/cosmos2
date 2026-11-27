"""Fixed J2016.0 catalogue positions, rotated into existing Root axes; display geometry only."""
import math
import struct

AU_M=149597870700
PARSEC_M=648000*AU_M/math.pi
EPOCH=dict(julian_year=2016.0,scale='TCB')
FRAME='GALACTIC'
CSV_COLUMNS=['x','y','z','id']


def render_position(record,rotation):
    position=record['position_estimate']['icrs_pc']
    if len(position)!=3 or any(type(value) not in [int,float] or not math.isfinite(value) for value in position):
        raise ValueError('Invalid authoritative ICRS position.')
    if len(rotation)!=3 or any(len(row)!=3 for row in rotation):raise ValueError('Invalid rotation shape.')
    return [math.fsum(float(a)*float(b) for a,b in zip(row,position,strict=True))*PARSEC_M for row in rotation]


def float32_position(values):
    return [struct.unpack('<f',struct.pack('<f',value))[0] for value in values]
