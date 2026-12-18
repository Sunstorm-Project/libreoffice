from xml.etree import ElementTree as ET
from zipfile import ZipFile
from pathlib import Path
import sys
tag=sys.argv[1]
with ZipFile('../ss2-ui32/'+tag+'-strip-calc.ods') as f:
    assert not f.testzip()
    root=ET.fromstring(f.read('content.xml'))
def attr(n,k,v):
    return n.get('{urn:oasis:names:tc:opendocument:xmlns:'+k+':1.0}'+v)
rows=root.findall('.//{*}table-row')
cells=[row.find('{*}table-cell') for row in rows[:4]]
actual=[(attr(n,'office','value'),attr(n,'table','formula')) for n in cells]
print(actual)
assert actual==[('21',None),('42','of:=[.A1]*2'),('21','of:=SUM([.A1])'),('42','of:=SUM([.A2])')]
if '--dates' in sys.argv[2:]:
    extra=[row.find('{*}table-cell') for row in rows[4:9]]
    dates=[attr(n,'office','date-value') for n in extra[:2]]
    diff=(attr(extra[2],'office','value'),attr(extra[2],'table','formula'))
    words=[''.join(n.itertext()) for n in extra[3:]]
    print(dates,diff,words)
    assert dates==['2024-02-29','2024-03-01']
    assert diff==('1','of:=[.A6]-[.A5]')
    assert words==['Monday','Marching']
    assert all(attr(n,'office','value-type')=='string' for n in extra[3:])
