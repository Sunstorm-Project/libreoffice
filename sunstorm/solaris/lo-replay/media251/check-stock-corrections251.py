# SPDX-License-Identifier: MPL-2.0
"""Check exact wire matching and every callback against the installed XML."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

here = Path(__file__).resolve().parent
source, package = map(Path,sys.argv[1:])
gen = runpy.run_path(str(here/'stock-corrections251.py'))
original = (source/'editeng/source/misc/svxacorr.cxx').read_text()
transform = runpy.run_path(str(here/'input-demand251.py'))['autocorrect']
trial = gen['apply'](source,transform(original))
assert trial.count('StockCorrections251::words(')==1
assert trial.count('xParser->parseStream( aParserInput );')==2
assert trial.count('sShareAutoCorrFile != sUserAutoCorrFile')==original.count('sShareAutoCorrFile != sUserAutoCorrFile')+2
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/'generated.inc').write_text(gen['generate'](source))
    expected = bytearray()
    files = []
    with zipfile.ZipFile(package) as archive:
        for name in ('DocumentList.xml','SentenceExceptList.xml','WordExceptList.xml'):
            raw = archive.read(name)
            files.append(root/name)
            files[-1].write_bytes(raw)
            count = 0
            for entry in ET.fromstring(raw):
                fields = ['abbreviated-name']
                if name=='DocumentList.xml':
                    fields.append('name')
                values = [entry.attrib['{http://openoffice.org/2001/block-list}'+k] for k in fields]
                if all(values):
                    assert len(set(values))==len(values)
                    count += 1
                    for text in values:
                        expected.extend((text+'\0').encode('utf-16-le'))
            print(name,len(raw),'bytes',count,'callbacks')
    binary = root/'compare'
    subprocess.run([os.environ.get('CXX','clang++'),'-std=c++20','-O1','-g',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-I',root,here/'check-stock-corrections251.cxx','-o',binary],check=True)
    assert subprocess.check_output([binary,*files])==expected
    print('ordered replacements and exceptions, chunking, edits, EOF and read faults passed')
