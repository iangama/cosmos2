"""Expose TAP overflow and identity/band errors before any partitioned data acquisition."""
from pathlib import Path
import csv
import io
import json
import c204_stars_recipe_v2 as recipe
import c204_stars_transport_v1 as transport

ROOT=recipe.ROOT
OUT=ROOT/'evidence/c204-stars-transport-20261127a.json'


def xml(rows,status='OK',footer=''):
    return ('<VOTABLE><RESOURCE type="results"><INFO name="QUERY_STATUS" value="'+status+'"/><TABLE>'+
        '<FIELD name="source_id" datatype="long"/><FIELD name="parallax" datatype="double" unit="mas"/>'+
        '<DATA><TABLEDATA>'+''.join('<TR><TD>'+source+'</TD><TD>'+str(parallax)+'</TD></TR>' for source,parallax in rows)+
        '</TABLEDATA></DATA></TABLE>'+footer+'</RESOURCE></VOTABLE>').encode()


def refuse(callback):
    try:callback()
    except (AssertionError,ValueError) as error:return str(error)
    raise AssertionError('Invalid transport fixture accepted.')


def main():
    assert not OUT.exists()
    rows=[('9007199254740992',25),('9007199254740993',24)]
    accepted=transport.selection(xml(rows),20,25,2)
    assert [row['source_id'] for row in accepted]==[row[0] for row in rows]
    refusals={}
    for name,body in [('overflow',xml(rows,footer='<INFO name="QUERY_STATUS" value="OVERFLOW"/>')),
        ('error',xml(rows,status='ERROR')),('missing_status',xml(rows).replace(b'<INFO name="QUERY_STATUS" value="OK"/>',b'')),
        ('duplicate',xml([rows[0],rows[0]])),('reordered',xml(list(reversed(rows)))),
        ('outside_band',xml([('9007199254740992',20)])),('float_id',xml([('9.007199254740993e15',25)]))]:
        refusals[name]=refuse(lambda:transport.selection(body,20,25,2))
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=recipe.COLUMNS);writer.writeheader()
    row={name:'' for name in recipe.COLUMNS};row.update(source_id=rows[0][0]);writer.writerow(row)
    body=stream.getvalue().encode()
    assert transport.full_rows(body,recipe.COLUMNS,[rows[0][0]])[rows[0][0]]==row
    refusals['missing_full_id']=refuse(lambda:transport.full_rows(body,recipe.COLUMNS,[rows[0][0],rows[1][0]]))
    query=recipe.selection_query(20,25,100000)
    assert recipe.WHERE in query and 'parallax > 20 AND parallax <= 25' in query and 'TOP 100000' in query
    paths=[Path(__file__),Path(transport.__file__)]
    result=dict(accepted=True,completed=True,exact_ids=[row['source_id'] for row in accepted],refusals=refusals,
        source_sha256=recipe.sources() | {p.relative_to(ROOT).as_posix():recipe.sha(p) for p in paths},
        scope='Synthetic transport/overflow/ID/band fixtures only. Original canonical cuts/33full fields retained; no live100k data, index/science/native/performance admission.')
    OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(accepted=True,refusals=len(refusals),exact_ids=len(accepted))))


if __name__=='__main__':main()
