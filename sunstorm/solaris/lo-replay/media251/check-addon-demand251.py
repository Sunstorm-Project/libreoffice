# SPDX-License-Identifier: MPL-2.0
"""Exercise the generated AddonUI dispatcher with observable providers."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
overlay = runpy.run_path(str(here/'addon-demand251.py'))


def section(text, first, last):
    start = text.index(first)
    return text[start:text.index(last,start)]


def test(source, registry):
    upstream = (source/overlay['unit']).read_text()
    text = overlay['edit'](upstream)
    template = (here/'check-addon-demand251.cxx').read_text()
    # Verify the independent paths against the staged component schema,
    # including the trailing slashes used in the original merge readers.
    paths = re.findall(r'u"AddonUI/(\w+)/?"',template)
    schema = ET.parse(registry/'org.openoffice.Office.Addons.tree251').getroot()
    name = '{http://openoffice.org/2001/registry}name'
    sets = [x.attrib[name] for group in schema.findall('.//component/group')
            if group.attrib[name]=='AddonUI' for x in group.findall('set')]
    if sorted(paths)!=sorted(sets) or len(paths)!=10:
        raise ValueError('review installed AddonUI configuration')
    if 'ReadConfigurationData();' not in section(upstream,'AddonsOptions_Impl::AddonsOptions_Impl()',
                                                 'AddonsOptions_Impl::~AddonsOptions_Impl()'):
        raise ValueError('review eager control')
    constructor = section(text,'AddonsOptions_Impl::AddonsOptions_Impl()',
                          'AddonsOptions_Impl::~AddonsOptions_Impl()')
    if ('EnableNotification' not in constructor or 'Read' in constructor or
            'Require251' in constructor or 'Labels251' in constructor or
            'Invalidate251();' not in text.split('IMPL_LINK_NOARG(AddonsOptions_Impl, NotifyEvent')[1]):
        raise ValueError('unexpected constructor or notification')
    for changed in (upstream.replace('GetAddonsToolBarCount();','AnotherCount();'),
                    upstream.replace('ReadOfficeHelpSet( m_aCachedHelpMenuProperties );',''),
                    upstream.replace('m_aImageManager.emplace','m_aImageManager.insert')):
        try:
            overlay['edit'](changed)
        except ValueError:
            continue
        raise ValueError('accepted changed upstream consumer')
    decl = section(text,'enum class Part251','    private:')
    decl += section(text,'unsigned m_ready251','Sequence< Sequence< PropertyValue > >')
    calls = re.findall(r'^    Read(\w+)\( (m_a\w+(?:, m_a\w+)?) \);$',upstream,re.M)
    for i,(reader,args) in enumerate(calls):
        params = 'const Sequence<OUString>& nodes'
        before = ''
        if reader == 'Images':
            params += ', ImageManager&'
        else:
            for j,member in enumerate(args.split(', ')):
                decl += 'Result '+member+';\n'
                params += ', Result& out'+str(j)
                before += 'out'+str(j)+'.emplace_back(); '
        decl += 'void Read'+reader+'('+params+') { '+before+'simulate('+str(i)+',nodes); }\n'
    code = section(text,'void AddonsOptions_Impl::Invalidate251()', '//  public method')
    code += section(text,'bool AddonsOptions_Impl::HasAssociatedImages(', '\n}')+'\n}\n'
    code += 'int AddonsOptions_Impl::GeneratePrefixURL()\n'+section(
        text.split('OUString AddonsOptions_Impl::GeneratePrefixURL()')[1],'{','    // Create a unique')
    code += '    return ++popup;\n}\n'
    generated = template.replace('// DECLARATIONS',decl).replace('// DEFINITIONS',code)
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder)/'fixture.cxx'
        exe = Path(folder)/'exercise'
        file.write_text(generated)
        subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-O1',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        file,'-o',exe],check=True)
        subprocess.run([exe],check=True)
    print('Empty startup fixture queried 5 sets, no row readers or image maps')
    print('All installed roots matched and three input changes rejected')


if __name__ == '__main__':
    test(*map(Path,sys.argv[1:]))
