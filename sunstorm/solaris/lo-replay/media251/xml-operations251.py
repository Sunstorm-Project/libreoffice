"""Split the six XML backend calls after the 219 unsigned-package check."""
import os
from pathlib import Path
import shlex
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
name = 'libxmlsecurity.so'
provider = 'libsstxmlops.so'
backend = 'libxsec_xmlsec.so'
omit = {backend, 'libnspr4.so', 'libnss3.so', 'libplc4.so', 'libsmime3.so'}
calls = {
    '_Z10initXmlSecv', '_Z12deInitXmlSecv',
    '_ZN11xmlsecurity23EqualDistinguishedNamesESt17basic_string_viewIDsSt11char_traitsIDsEES3_NS_9EqualModeE',
    '_ZN11xmlsecurity25bigIntegerToNumericStringERKN3com3sun4star3uno8SequenceIaEE',
    '_ZN11xmlsecurity25numericStringToBigIntegerESt17basic_string_viewIDsSt11char_traitsIDsEE',
    '_ZN29XMLDocumentWrapper_XmlSecImplC1Ev',
}


def build(base, runtime):
    out = Path.cwd()
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1', SST251_SHARED_UNWIND=str(runtime))
    sys.path.insert(0, str(base))
    import desktop251 as desk
    desk.flags += ['-Wl,-T,'+str(base/'readonly-frames251.ld')]
    control = base/'second/candidate'
    orig = Path('/tmp/check/workdir/CxxObject/xmlsecurity/source/helper/xsecctl.o')
    src = Path('/src/xmlsecurity/source/helper/xsecctl.cxx')
    items = (control/'objects.list').read_text().split()
    if items.count(str(orig)) != 1:
        raise ValueError('review XML controller inputs')
    old = 'xmlsecurity/source/component/documentdigitalsignatures'
    line, = [x for x in (base/'commands').read_text().splitlines() if ' -c $S/'+old+'.cxx ' in x]
    cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
    for k,v in (('$S/','/src/'),('$W/','/tmp/check/workdir/'),('$B/','/tmp/check/'),('$I/','/tmp/check/instdir/')):
        cmd = cmd.replace(k,v)
    flags = shlex.split(cmd)
    def compile(source, target, *extra):
        args = flags.copy()
        args[args.index('/src/'+old+'.cxx')] = str(source)
        args[args.index('-o')+1] = str(out/target)
        sp.run([*args,*extra], cwd='/src', check=True)
    compile(src,'control.o')
    sp.run(['cmp',out/'control.o',orig],check=True)
    text = src.read_text()
    needle = 'new XMLDocumentWrapper_XmlSecImpl()'
    if text.count(needle) != 1:
        raise ValueError('review XML wrapper construction')
    text = text.replace(needle,'createXmlWrapper251()')
    anchor = '#include <xmlsec/xmldocumentwrapper_xmlsecimpl.hxx>'
    if text.count(anchor) != 1:
        raise ValueError(anchor)
    (out/src.name).write_text(text.replace(anchor,anchor+'\nXMLDocumentWrapper_XmlSecImpl* createXmlWrapper251();'))
    compile(out/src.name,'controller.o','-I'+str(src.parent))
    compile(here/'xml-operations251.cxx','client.o')
    compile(here/'xml-operations251.cxx','provider.o','-DSST_XML_PROVIDER')
    desk.logs = out/'logs'
    desk.logs.mkdir()
    desk.liblists[name] = control/'objects.list'
    if desk.link(name, out):
        raise RuntimeError((desk.logs/name).read_text()[-1500:])
    strip = ['sparc-sun-solaris2.7-strip','--strip-unneeded']
    sp.run([*strip,out/name],check=True)
    sp.run(['cmp',control/name,out/name],check=True)
    (out/name).rename(out/'control.so')
    # Never allow the dispatch functions to interpose on the backend.
    local = sorted(x for x in calls if not x.startswith('_ZN29'))
    (out/'client.map').write_text('{ local: '+'; '.join(local)+'; };\n')
    (out/'provider.map').write_text('{ global: sst_xml_operations_v1; local: *; };\n')
    for mode in ('provider','client'):
        target = provider if mode == 'provider' else name
        obj = [str(out/(mode+'.o'))]
        if mode == 'client':
            obj += [str(out/'controller.o') if x == str(orig) else x for x in items]
        desk.liblists[name] = out/(mode+'.list')
        desk.liblists[name].write_text('\n'.join(obj)+'\n')
        dest = out/mode
        desk.flags.append('-Wl,--version-script='+str(out/(mode+'.map')))
        if desk.link(name, dest, omit=omit if mode=='client' else (), soname=target):
            raise RuntimeError((desk.logs/name).read_text()[-1500:])
        desk.flags.pop()
        sp.run([*strip,'-o',out/target,dest/name],check=True)
        print(target,(out/target).stat().st_size)


if __name__ == '__main__':
    build(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
