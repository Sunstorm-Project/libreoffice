# SPDX-License-Identifier: MPL-2.0
"""Run original and generated control methods against identical host fixtures."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile


def fixture(props, view):
    parts = []
    for method in ('DeleteDeviceFromPaintView', 'DeactivateControls'):
        i = view.index('void FmFormView::'+method+'(')
        parts.append(view[i:view.index('\n}', i)+2].replace('FmFormView::', ''))
    body = props[props.index('namespace {'):props.index('bool CompareProperties(')]
    return body.replace('u"', '"') + '\nstruct View : E3dView {\n' + '\n'.join(parts)


def check(src):
    here = Path(__file__).resolve().parent
    script = runpy.run_path(str(here/'control-demand251.py'))
    props = (src/'toolkit/source/helper/property.cxx').read_text()
    view = (src/'svx/source/form/fmview.cxx').read_text()
    header = (src/'toolkit/inc/helper/property.hxx').read_text()
    ids = re.findall(r'^#define BASEPROPERTY_\w+\s+\d+', header, re.M)
    original = fixture(props,view)
    revised = fixture(script['properties'](props),script['views'](view))
    # Distinct opaque host types let the fixture compare the requested
    # C++ template arguments without loading an office process.
    kinds = sorted(set(k.strip() for k in re.findall(
        r'^\s*DECL_\w+\s*\([^,]*,[^,]*,([^,]+),', props, re.M)), key=len, reverse=True)
    if len(kinds) != 26:
        raise ValueError('unexpected toolkit types')
    for index, kind in enumerate(kinds):
        original = re.sub(r',\s*'+re.escape(kind)+r'\s*,', ',Kind<'+str(index)+'>,', original)
        revised = revised.replace('UnoType<'+kind+'>', 'UnoType<Kind<'+str(index)+'>>')
    test = (here/'check-control-demand251.cxx').read_text()
    for key, val in [('IDS','\n'.join(ids)),('OLD',original),('NEW',revised)]:
        test = test.replace('@'+key+'@',val)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'controls'
        subprocess.run(['c++','-std=c++17','-x','c++','-','-o',exe],
                       input=test,text=True,check=True)
        subprocess.run([exe],check=True)


if __name__ == '__main__':
    check(Path(sys.argv[1]))
