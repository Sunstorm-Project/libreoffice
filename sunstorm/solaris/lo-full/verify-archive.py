from pathlib import Path
import hashlib,tarfile
archive=Path('desktop.tar.gz')
assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==Path('desktop.tar.gz.sha256').read_text().split()[0]
expected=dict()
for line in Path('manifest.sha256').read_text().splitlines():
    digest,name=line.split('  ',1)
    assert name not in expected
    expected[name]=digest
count=len(expected)
digests={}
with tarfile.open(archive,'r|gz') as tf:
    for info in tf:
        assert info.name.split('/')[0]=='libreoffice' and '..' not in info.name.split('/')
        if info.isfile() or info.islnk():
            digest=expected.pop(info.name)
            if info.islnk():
                assert digests[info.linkname]==digest
            else:
                assert hashlib.file_digest(tf.extractfile(info),'sha256').hexdigest()==digest,info.name
            digests[info.name]=digest
assert not expected,list(expected)[:5]
print('Verified archive and',count,'manifest entries')
