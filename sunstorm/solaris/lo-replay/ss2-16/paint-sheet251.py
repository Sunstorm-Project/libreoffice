"""Build a diagnostic ODS with repeated rich text and rotated cells."""
from pathlib import Path
import argparse
import io
import zipfile
from xml.etree import ElementTree as ET

parser = argparse.ArgumentParser()
parser.add_argument('blank', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--size', type=int, help='exact length for private UFS fixture slot')
args = parser.parse_args()
styles = '''<office:automatic-styles>
<style:style style:name="turn" style:family="table-cell">
<style:table-cell-properties style:rotation-angle="30"/>
</style:style>
<style:style style:name="high" style:family="table-row">
<style:table-row-properties style:row-height="1.4cm" style:use-optimal-row-height="false"/>
</style:style>
<style:style style:name="bold" style:family="text">
<style:text-properties fo:font-weight="bold"/>
</style:style>
</office:automatic-styles>'''
rows = ['<table:table-column table:number-columns-repeated="3"/>']
for n in range(1, 41):
    rows.append(f'''<table:table-row table:style-name="high">
<table:table-cell office:value-type="string"><text:p>Row {n}</text:p></table:table-cell>
<table:table-cell office:value-type="string"><text:p>Line <text:span text:style-name="bold">{n}</text:span></text:p><text:p>Second</text:p></table:table-cell>
<table:table-cell table:style-name="turn" office:value-type="string"><text:p>Tilt {n}</text:p></table:table-cell>
</table:table-row>''')
buf = io.BytesIO()
with zipfile.ZipFile(args.blank) as source, zipfile.ZipFile(buf, 'w') as out:
    for entry in source.infolist():
        data = source.read(entry)
        if entry.filename == 'content.xml':
            text = data.decode()
            text = text.replace('<office:document-content ', '''<office:document-content
xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" ''')
            text = text.replace('<office:body>', styles+'<office:body>')
            data = (text[:text.index('<table:table-column')]+''.join(rows)+
                    text[text.index('</table:table>'):]).encode()
            ET.fromstring(data)
        if entry.filename == 'META-INF/manifest.xml':
            entry.compress_type = zipfile.ZIP_STORED
        out.writestr(entry, data)
if args.size is not None:
    padding = args.size-len(buf.getvalue())
    if padding < 0:
        raise ValueError('fixture exceeds slot')
    padded = io.BytesIO()
    with zipfile.ZipFile(buf) as source, zipfile.ZipFile(padded,'w') as out:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == 'META-INF/manifest.xml':
                data += b' '*padding
                ET.fromstring(data)
            out.writestr(entry, data)
    buf = padded
    if len(buf.getvalue()) != args.size:
        raise ValueError('unexpected fixture size')
with zipfile.ZipFile(buf) as check:
    if check.testzip() or check.read('content.xml').count(b'<table:table-row ') != 40:
        raise ValueError('invalid fixture')
with args.output.open('xb') as f:
    f.write(buf.getvalue())
