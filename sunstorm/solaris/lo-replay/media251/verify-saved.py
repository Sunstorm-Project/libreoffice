"""Check the private guest's saved.odt, saved.ods or saved.odg transfer."""
from pathlib import Path
import sys, io, binascii, zipfile
from xml.etree import ElementTree as ET

def decode(line):
    # Solaris may leave nonzero padding bits in a short final group.
    n = (line[0] - 32) % 64
    if n > 45 or len(line) != 1 + 4*((n+2)//3):
        raise ValueError('invalid uuencoded line')
    return binascii.a2b_uu(bytes([32+3*((n+2)//3)]) + line[1:])[:n]

def verify(blob, ext):
    kind = {'.odt':'text', '.ods':'spreadsheet', '.odg':'graphics'}[ext]
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if z.testzip() or z.read('mimetype') != b'application/vnd.oasis.opendocument.' + kind.encode():
            raise ValueError('invalid archive')
        root = ET.fromstring(z.read('content.xml'))
    ns = {k:'urn:oasis:names:tc:opendocument:xmlns:'+k+':1.0' for k in ('text','table','office')}
    ns['draw'] = 'urn:oasis:names:tc:opendocument:xmlns:drawing:1.0'
    if ext in ('.odt', '.odg'):
        path = './/office:text//text:p' if ext == '.odt' else './/office:drawing/draw:page//draw:text-box//text:p'
        paras = [''.join(x.itertext()) for x in root.findall(path, ns)]
        if 'Sunstorm SS2' not in paras:
            raise ValueError('missing saved text')
        print(len(blob), 'bytes', len(paras), 'paragraphs', repr(paras[:3]))
    else:
        rows = root.find('.//table:table', ns).findall('table:table-row', ns)
        a1, a2 = [r.find('table:table-cell', ns) for r in rows[:2]]
        values = [float(c.attrib['{'+ns['office']+'}value']) for c in (a1,a2)]
        formula = a2.attrib['{'+ns['table']+'}formula']
        if values != [21,42] or formula.split(':=')[-1] != '[.A1]*2':
            raise ValueError((values,formula))
        print(len(blob), 'bytes', values, formula)

if __name__ == '__main__':
    out = Path(sys.argv[2])
    data = Path(sys.argv[1]).read_bytes().splitlines()
    start = max(i for i,s in enumerate(data) if s == b'begin 600 saved'+out.suffix.encode())
    end = data.index(b'end',start+1)
    blob = b''.join(decode(s) for s in data[start+1:end] if s)
    verify(blob, out.suffix)
    out.write_bytes(blob)
