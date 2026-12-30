# SPDX-License-Identifier: MPL-2.0
"""Compare the original and generated scanners against the same host ICU."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/'paragraph-runs251.py'))
src, icu = map(Path, sys.argv[1:])
head = (src/'include/i18nutil/scriptchangescanner.hxx').read_text()
head = head[head.index('namespace i18nutil'):].replace('I18NUTIL_DLLPUBLIC ', '')
scan = (src/api['scanner']).read_text()
classes = (src/api['scanner']).with_name('scriptclass.cxx').read_text()
classes = classes[classes.index('namespace i18nutil'):]
engine = (src/api['engine']).read_text()


def version(name, scanner, edit):
    body = scanner[scanner.index('namespace i18nutil'):]
    code = (head + classes + body).replace('i18nutil', name)
    begin = edit.index('void ImpEditEngine::InitScriptTypes(')
    part = edit[begin:edit.index('\n}', begin)+2]
    return code + '\nnamespace ' + name + ' {\n' + part.replace(
        'ImpEditEngine::InitScriptTypes', 'Engine::init').replace('i18nutil::', name+'::') + '\n}\n'


template = (here/'check-paragraph-runs251.cxx').read_text()
code = template.replace('// SCANNERS', version('before', scan, engine) + version(
    'after', api['directions'](scan), api['paragraphs'](engine)))
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)/'test'
    subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-I'+str(icu/'include'),
                    '-x','c++','-','-L'+str(icu/'lib'),'-licuuc','-o',out],
                   input=code,text=True,check=True)
    subprocess.run([out],check=True)
