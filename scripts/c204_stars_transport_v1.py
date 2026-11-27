"""Strict TAP TABLEDATA selection and exact full-row CSV batches; no silent truncation."""
import csv
import io
import math
import re
import xml.etree.ElementTree as ET


def identity(value):
    assert type(value) is str and re.fullmatch('[1-9][0-9]{0,18}',value) and int(value)<2**63,'Invalid exact Gaia identifier.'
    return value


def selection(raw,lower,upper,remaining):
    root=ET.fromstring(raw)
    resources=[node for node in root.iter() if node.tag.rsplit('}',1)[-1]=='RESOURCE' and node.get('type')=='results']
    assert len(resources)==1,'Exactly one TAP result resource required.'
    statuses=[node.get('value') for node in resources[0].iter() if node.tag.rsplit('}',1)[-1]=='INFO' and node.get('name','').upper()=='QUERY_STATUS']
    assert statuses and all(value=='OK' for value in statuses),'TAP error/overflow/missing completion status.'
    tables=[node for node in resources[0].iter() if node.tag.rsplit('}',1)[-1]=='TABLE']
    assert len(tables)==1
    fields=[node for node in tables[0] if node.tag.rsplit('}',1)[-1]=='FIELD']
    assert [node.get('name') for node in fields]==['source_id','parallax']
    assert fields[0].get('datatype')=='long' and fields[1].get('datatype')=='double' and fields[1].get('unit')=='mas'
    data=[node for node in tables[0].iter() if node.tag.rsplit('}',1)[-1]=='TABLEDATA']
    assert len(data)==1,'Requested TABLEDATA serialization required.'
    result=[];seen=set();previous=None
    for node in data[0]:
        assert node.tag.rsplit('}',1)[-1]=='TR'
        values=[cell.text or '' for cell in node]
        assert len(values)==2 and all(cell.tag.rsplit('}',1)[-1]=='TD' for cell in node)
        source=identity(values[0]);parallax=float(values[1])
        assert source not in seen and math.isfinite(parallax) and parallax>lower and (upper is None or parallax<=upper)
        key=(-parallax,int(source));assert previous is None or previous<=key,'Selection order differs.'
        previous=key;seen.add(source);result.append(dict(source_id=source,parallax=parallax))
    assert len(result)<=remaining,'TOP/remaining bound exceeded.'
    return result


def full_rows(raw,columns,identifiers):
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),strict=True)
    assert reader.fieldnames==columns,'Full Gaia header differs.'
    result={}
    for row in reader:
        assert set(row)==set(columns) and all(type(value) is str for value in row.values()),'Malformed full Gaia CSV row.'
        source=identity(row['source_id']);assert source not in result,'Duplicate full Gaia row.'
        result[source]=row
    assert len(result)==len(identifiers) and set(result)==set(identifiers),'Full Gaia batch lost or added IDs.'
    return result
