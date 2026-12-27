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
        if label == 'trial':
            gate = '        sal_Unicode text[2];'
            assert snippet.count(gate) == 1
            snippet = '#define CHECK_PACKED251 1\n' + snippet.replace(
                gate, '        ++expanded;\n        expandedBytes += value > 0xffff ? 14 : 12;\n' + gate)
            guard = '    if (entry && !entry->word.possible(rTxt, rStt, nEndPos))'
            assert snippet.count(guard) == 1
            snippet = snippet.replace(guard + '\n        return std::nullopt;',
                                      '    if (entry) ++visited251;\n' + guard
                                      + ' { ++rejected251; return std::nullopt; }')
            swap = 'maHash.swap(empty);'
            assert snippet.count(swap) == 1
            snippet = snippet.replace(swap, 'auto minimum = empty.bucket_count(); ' + swap
                                      + ' assert(maHash.bucket_count() == minimum);')
            for marker, counter in [('auto page = new Page;', '++blocks251; ++requests251;'),
                                    ('delete page;', '--blocks251;')]:
                assert snippet.count(marker) == 1
                snippet = snippet.replace(marker,marker+' '+counter)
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
        assert b[5] == 0 and b[6] <= b[7] and b[7] > 0
        assert 0 < b[10] <= b[9]
        print(path.name, b[10], 'of', b[9], 'shortcut reads skipped,', b[6], 'expanded by searches of', b[7], 'packed values,',
              b[8], 'modeled bytes before searches,', a[1], 'shortcuts', a[2], 'comparisons', a[3], '->', b[3], 'input slices')
