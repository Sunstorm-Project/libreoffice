# SPDX-License-Identifier: MPL-2.0
"""Exercise SFX cache selection and save prompts with instrumented UNO stand-ins."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
src = Path(sys.argv[1])
api = runpy.run_path(str(here/'filter-requests251.py'))


def extract(text,begin,end):
    i=text.index(begin)
    return text[i:text.index(end,i)]


with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    overlay=runpy.run_path(str(here/'filter-sources251.py'))
    overlay['generate'](src,root)
    folder=root/overlay['folder']
    header=(folder/'typedetection.hxx').read_text()
    source=(folder/'typedetection.cxx').read_text()
    assert source.count('css::frame::Desktop::create(')==1
    assert source.count('m_xTerminateListener->cancelled251()')==4
    assert 'm_xDesktop251->addTerminateListener(m_xTerminateListener);' in source
    assert 'm_xDesktop251->removeTerminateListener(m_xTerminateListener);' in source
    listener=extract(header,'class TerminateDetection :','\n};')+'\n};'
    original,save=((src/name).read_text() for name in api['units'])
    def method(text,name):
        body=extract(text,'SfxFilterMatcher::GetFilter4FilterName(', '\n}')+'\n}'
        return 'std::shared_ptr<const SfxFilter> '+body.replace('SfxFilterMatcher::GetFilter4FilterName',name)
    transformed=api['save'](save)
    assert transformed.count('GetRecommendedExtension( aTypeName, xTypeDetection )')==1
    warning=extract(transformed,'        if ( aPreusedFilterName != aFilterName && aUIName != aDefUIName )',
                    '            if ( !SfxStoringHelper::WarnUnacceptableFormat(')
    fixture=here.joinpath('check-filter-requests251.cxx').read_text()
    code=(fixture.replace('// MATCHER',method(original,'original')+'\n'+method(api['matcher'](original),'current'))
          .replace('// LISTENER',listener).replace('// WARNING',warning))
    out=root/'test'
    subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',out],
                   input=code,text=True,check=True)
    subprocess.run([out],check=True)
