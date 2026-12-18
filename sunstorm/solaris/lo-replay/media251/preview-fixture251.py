"""Generate a deterministic 24-page drawing for preview-cache comparisons."""
import sys
from zipfile import ZipFile
from xml.etree import ElementTree as ET
with ZipFile('blank.odg') as src, ZipFile(sys.argv[1],'x') as out:
    for info in src.infolist():
        data=src.read(info)
        if info.filename=='content.xml':
            marker=b'<draw:page draw:name="Page 1"/>'
            assert data.count(marker)==1
            pages=''.join(f'<draw:page draw:name="Page {n}"><draw:frame svg:x="2cm" svg:y="{2+n%9}cm" svg:width="12cm" svg:height="2cm"><draw:text-box><text:p>Sunstorm page {n}</text:p></draw:text-box></draw:frame></draw:page>' for n in range(1,25))
            data=data.replace(marker,pages.encode())
            assert len(ET.fromstring(data).findall('.//{*}page'))==24
        out.writestr(info,data)
