"""Check the controlled en-US spelling run against the unmodified discovery order."""
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

def check(root):
    data=(root/'ss2-ui64/spell-pair.log').read_text()
    # Split on whole marker lines so the matching end marker is unambiguous.
    sessions=data.split('\nsnapshot start\n')[1:]
    assert len(sessions)==2
    for session,which in zip(sessions,('spell','eager')):
        path=root/'ss2-ui32'/f'{which}-strip-writer.odt'
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None
            doc=ET.fromstring(z.read('content.xml'))
        paras=[''.join(p.itertext()) for p in doc.iter('{urn:oasis:names:tc:opendocument:xmlns:text:1.0}p')]
        assert paras==['Sunstorm SS2','Second page'],paras
        for stage,chunk in [('start',session),('save',session.split('\nsnapshot save\n')[1])]:
            summary=chunk.split('end snapshot '+stage)[0]
            assert ('libspelllo.so' in summary)==(stage=='save' or which=='eager')
            assert ('libhyphenlo.so' in summary)==(which=='eager')
            assert 'libcurl.so.4' not in summary
            row=list(map(int,summary.splitlines()[0].split()))
            assert len(row)==8
            print(which,stage,'RSS',row[1],'virtual',row[2],'heap',row[3],'CPU ms',sum(row[4:6]),'major',row[7])
if __name__=='__main__':
    check(Path(__file__).resolve().parents[1])
