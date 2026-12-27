# SPDX-License-Identifier: MPL-2.0
"""Exercise the generated UCP directory code with counted file and UNO interfaces."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent


def method(body,marker):
    start = body.index(marker)
    return body[start:body.index('\n}',start)+2]


def test(root,trial):
    recipe = runpy.run_path(str(here/'file-properties251.py'))
    src = Path(sys.argv[1])
    if trial:
        recipe['overlay'](src,root/'active')
        sources = {p.name:p.read_text() for p in (root/'active').iterdir()}
    else:
        sources = recipe['property_sources'](src)
    task,header,rows,result = [sources[key] for key in
        ('filtask.cxx','filtask.hxx','filrset.cxx','filrset.hxx')]
    if trial:
        assert 'friend class XResultSet_impl;' in header
        assert 'static void\n        getMaskFromProperties(' in header
        assert task.count('getMaskFromProperties( n_Mask,properties );')==1
        assert rows.count('TaskManager::getMaskFromProperties(m_statusMask251, m_sProperty);')==1
        assert task.count('fileKind251(aFileStatus, size251)')==2
        assert result.count('m_aItems[m_nRow].values->')==20
        marker = '        struct Entry251 {'
        kind = method(task,'static osl::FileStatus::Type fileKind251(')
    else:
        marker = '        typedef std::vector< css::uno::Reference< css::ucb::XContentIdentifier > >'
        kind = ''
    commit = method(task,'void\nTaskManager::commit(')
    commit = commit[commit.index('    bool isDirectory;'):commit.index('        it1 = properties.find( IsVolume );')]
    args = header[header.index('        bool\n        getv( const css::uno::Sequence'):]
    fields = result[result.index(marker):result.index('        const OUString                 m_aBaseDirectory;')]
    code = (here/'check-file-listing251.cxx').read_text()
    for name,content in {
            'FIELDS':fields,
            'GETV':args[:args.index(';')+1],
            'KIND':kind, 'COMMIT':commit,
            'DIRECTORY':method(task,'bool\nTaskManager::getv(\n'),
            'NEXT':method(rows,'bool\nXResultSet_impl::OneMore('),
            'STRING':method(rows,'OUString SAL_CALL\nXResultSet_impl::queryContentIdentifierString()'),
            'ID':method(rows,'uno::Reference< ucb::XContentIdentifier > SAL_CALL\nXResultSet_impl::queryContentIdentifier()')
    }.items():
        token = '// '+name
        assert code.count(token)==1
        code = code.replace(token,content)
    target = root/'listing'
    subprocess.run(['clang++', '-DTRIAL='+str(int(trial)), '-std=c++20','-Wall','-Werror','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',target],input=code,text=True,check=True)
    subprocess.run([target],check=True)


with tempfile.TemporaryDirectory() as tmp:
    for trial in (False,True):
        test(Path(tmp),trial)
