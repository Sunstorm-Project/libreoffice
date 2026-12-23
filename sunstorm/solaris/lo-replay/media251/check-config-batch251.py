# SPDX-License-Identifier: MPL-2.0
"""Compare the unotools consumer bodies against a counting property provider."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile


def body(text, anchor):
    i = text.index(anchor)
    return text[i:text.index('\n}', i)+2]


def test(src):
    here = Path(__file__).resolve().parent
    transform = runpy.run_path(str(here/'config-batch251.py'))
    directory = src/'unotools/source/config'
    old = (directory/'configitem.cxx').read_text()
    lingu = (directory/'lingucfg.cxx').read_text()
    candidate = transform['options'](lingu)
    for method in ('GetProperty( sal_Int32', 'SetProperty( sal_Int32',
                   'IsReadOnly( sal_Int32', 'GetOptions('):
        caller = body(candidate, 'SvtLinguConfigItem::'+method)
        if caller.index('ensureOptions251();') < caller.index('std::unique_lock'):
            raise ValueError(method)
    table = body(lingu, 'NamesToHdl constexpr aNamesToHdl[]')
    names = re.findall(r'^\{[^"\n]*u"([^"]*)"_ustr,', table, flags=re.M)
    if names[-2:] != ['', ''] or len(names) != 32:
        raise ValueError('review aliases')
    template = (here/'check-config-batch251.cxx').read_text()
    items = {'TABLE': ',\n'.join('    {u"%s",%d}' % (name, 100+i) for i,name in enumerate(names)),
             'READY': body(candidate, 'void SvtLinguConfigItem::ensureOptions251()'),
             'HANDLE': candidate.split('sal_Int32 nPropertyHandle(0);', 1)[1].split(
                 'switch ( nPropertyHandle )', 1)[0]}
    for key, config, language in [('Old',old,lingu),
                                  ('New',transform['permissions'](old),candidate)]:
        items[key+'States'] = body(config, 'Sequence< sal_Bool > ConfigItem::GetReadOnlyStates(').replace(
            'ConfigItem::GetReadOnlyStates', 'states'+key)
        items[key+'Names'] = body(language, 'uno::Sequence< OUString > SvtLinguConfigItem::GetPropertyNames()').replace(
            'SvtLinguConfigItem::GetPropertyNames', 'names'+key)
    for key,value in items.items():
        if template.count('@'+key+'@') != 1:
            raise ValueError(key)
        template = template.replace('@'+key+'@',value)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'check'
        subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-x','c++','-','-o',exe],
                       input=template, text=True, check=True)
        subprocess.run([exe],check=True)


if __name__ == '__main__':
    test(Path(sys.argv[1]))
