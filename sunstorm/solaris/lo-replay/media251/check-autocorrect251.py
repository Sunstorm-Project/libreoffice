# SPDX-License-Identifier: MPL-2.0
"""Compare EditEngine list operations using the original and the Solaris implementations."""
from pathlib import Path
import os
import runpy
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

here = Path(__file__).resolve().parent
source, header, lists = map(Path, sys.argv[1:])
old = source.read_text()
h = header.read_text()
adapt = runpy.run_path(str(here/'input-demand251.py'))['autocorrect']
new = adapt(old)
for marker in ['typedef std::unordered_map<OUString, SvxAutocorrWord>', 'if (ContainsPattern(aShort))',
               'WordMatches(&*it, rTxt, rStt, nEndPos)', 'OUString sWord( rTxt.substr(nCalcStt']:
    try:
        adapt(old.replace(marker, 'changed', 1))
    except ValueError:
        continue
    raise ValueError(marker)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    files = []
    for locale in ('en-AU', 'en-GB', 'en-US', 'en-ZA'):
        path = root/locale
        files.append(path)
        with zipfile.ZipFile(lists/('acor_'+locale+'.dat')) as z, path.open('wb') as out:
            for row in ET.fromstring(z.read('DocumentList.xml')):
                for name in ('abbreviated-name', 'name'):
                    value = row.attrib['{http://openoffice.org/2001/block-list}'+name].encode('utf-16-le')
                    out.write(struct.pack('<I', len(value)//2)+value)
    stats = []
    for label, text in [('control', old), ('trial', new)]:
        snippet = h[h.index('class EDITENG_DLLPUBLIC SvxAutocorrWord\n'):
                    h.index('class EDITENG_DLLPUBLIC SvxAutoCorrectLanguageLists\n')]
        snippet += text[text.index('static bool NonFieldWordDelim('):text.index('\n}', text.index('static bool IsWordDelim('))+2]
        snippet += '\n'+text[text.index('// Keep the list sorted ...'):]
        (root/'words.inc').write_text(snippet)
        subprocess.run([os.environ.get('CXX','clang++'), '-std=c++20', '-O1', '-g',
                        '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                        '-I', root, here/'check-autocorrect251.cxx', '-o', root/label], check=True)
        with (root/(label+'.out')).open('wb') as output:
            proc = subprocess.run([root/label, *files], stdout=output, stderr=subprocess.PIPE)
        if proc.returncode:
            sys.stderr.buffer.write(proc.stderr)
            proc.check_returncode()
        stats.append([list(map(int, line.split())) for line in proc.stderr.decode().splitlines()])
    assert (root/'control.out').read_bytes()==(root/'trial.out').read_bytes()
    for i, path in enumerate(files):
        a,b = stats[0][i], stats[1][i]
        assert a[:3]==b[:3] and 0 < b[3] < a[3] and b[4]<=a[4]
        print(path.name, a[1], 'shortcuts', a[2], 'comparisons', a[3], '->', b[3], 'input slices')
