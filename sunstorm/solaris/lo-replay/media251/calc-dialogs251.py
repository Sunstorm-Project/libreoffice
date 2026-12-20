"""Separate Calc's reference dialog factory and its exclusive implementations."""
from pathlib import Path
import os
import re
import runpy
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
helpers = runpy.run_path(str(here/'draw-providers251.py'))
symbols, require = helpers['symbols'], helpers['require']
calc = 'libsclo.so'
dialogs = 'libsstscdialogs.so'


def compile_parts(out, commands):
    key = 'sc/source/ui/view/tabvwshc'
    text = Path('/src/'+key+'.cxx').read_text()
    header = text[:text.index('void ScTabViewShell::SetCurRefDlgId')]
    pos = text.index('std::shared_ptr<SfxModelessDialogController> ScTabViewShell::CreateRefDialogController(')
    body = text.index('    std::shared_ptr<SfxModelessDialogController> xResult;',pos)
    end = text.index('int ScTabViewShell::getPart()',body)
    includes = '''#include <osl/module.hxx>
#include <com/sun/star/uno/DeploymentException.hpp>
#include <com/sun/star/uno/XComponentContext.hpp>
'''
    signature = '''extern "C" SAL_DLLPUBLIC_EXPORT std::shared_ptr<SfxModelessDialogController>
sst_calc_dialog_v1(ScTabViewShell* shell, SfxBindings* pB, SfxChildWindow* pCW,
                   SfxChildWinInfo* pInfo, weld::Window* pParent, sal_uInt16 nSlotId)'''
    provider = header + text[pos:text.index('{',pos)+1] + '\n' + text[body:end] + signature + '''
{
    return shell->CreateRefDialogController(pB,pCW,pInfo,pParent,nSlotId);
}
'''
    stub = header + includes + signature + ''';
namespace {
void dialogAnchor251() {}
auto loadDialogs251()
{
    osl::Module module;
    if (!module.loadRelative(dialogAnchor251, "libsstscdialogs.so", SAL_LOADMODULE_NOW))
        throw css::uno::DeploymentException(u"Cannot load Calc reference dialogs"_ustr);
    auto entry = reinterpret_cast<decltype(&sst_calc_dialog_v1)>(
        module.getFunctionSymbol("sst_calc_dialog_v1"));
    if (!entry)
        throw css::uno::DeploymentException(u"Missing Calc reference dialog factory"_ustr);
    module.release(); // Modeless controllers can outlive this call.
    return entry;
}
}
''' + text[len(header):body] + '''    static auto const create = loadDialogs251();
    return create(this,pB,pCW,pInfo,pParent,nSlotId);
}

''' + text[end:]
    cmd, = [line for line in commands.read_text().splitlines() if '-c $S/'+key+'.cxx' in line]
    flags = cmd[cmd.index('sparc-sun-solaris2.7-g++'):].replace('$W','/tmp/check/workdir').replace('$S','/src').replace('$B','/tmp/check')
    import shlex
    args = shlex.split(flags)
    units = [('stub',stub),('factory',provider)]
    if os.getenv('SST251_SPLIT_FORUI') == '1':
        src = Path('/src/formula/source/ui/dlg')
        controls = (src/'funcutl.cxx').read_text()
        wizard = (src/'formula.cxx').read_text()
        a = controls.index('ArgEdit::ArgEdit(')
        b = controls.index('RefEdit::RefEdit(')
        c = wizard.index('class FormulaDlg_Impl')
        d = wizard.index('void FormEditData::SaveValues()')
        units.extend([('ranges',controls[:a]+controls[b:]),
                      ('arguments',controls[:b]+'\n}\n'),
                      ('editdata',re.sub(r'^#define TOKEN_(OPEN|CLOSE).*$', '', wizard[:c], flags=re.M)+wizard[d:]),
                      ('wizard',wizard[:d]+'\n}\n')])
    for kind,source in units:
        if kind == 'ranges':
            args[args.index('-DSC_DLLIMPLEMENTATION')] = '-DFORMULA_DLLIMPLEMENTATION'
            args[1:1] = ['-I/src/formula/inc','-I/src/formula/source/ui/dlg']
        path = out/(kind+'.cxx')
        path.write_text(source)
        args[args.index('-c')+1] = str(path)
        args[args.index('-o')+1] = str(out/(kind+'.o'))
        sp.run([*args,'-ffunction-sections','-fdata-sections'],check=True,cwd='/src')


def partition(out, sax, version):
    chosen = set('''condformatdlg condformatdlgentry condformateasydlg consdlg dbnamdlg
        dbtabledlg filtdlg foptmgr PivotLayoutDialog PivotLayoutTreeListBase
        PivotLayoutTreeListData PivotLayoutTreeListLabel PivotLayoutTreeList sfiltdlg
        SparklineDialog SparklineDataRangeDialog crnrdlg highred solvrdlg tabopdlg
        areasdlg xmlsourcedlg'''.split())
    order = (sax/(calc+'.order')).read_text()
    groups = [[],[out/'factory.o']]
    if os.getenv('SST251_SPLIT_FORUI') == '1':
        folder = Path('/tmp/check/workdir/CxxObject/formula/source/ui/dlg')
        groups[0].extend([out/'ranges.o',out/'editdata.o',folder/'FormulaHelper.o'])
        groups[1].extend([out/'arguments.o',out/'wizard.o',folder/'funcpage.o',
                          folder/'parawin.o',folder/'structpg.o'])
    found = set()
    for item in (sax/(calc+'.list')).read_text().split():
        path = Path(item)
        if item.endswith('/ui/view/tabvwshc.o'):
            path = out/'stub.o'
            order = order.replace(item+'(',str(path)+'(')
        move = (('/ui/StatisticsDialogs/' in item and path.stem != 'TableFillingAndNavigationTools')
                or item.endswith('/ui/formdlg/formula.o'))
        if '/ui/' in item and path.stem in chosen:
            move = True
            found.add(path.stem)
        groups[int(move)].append(path)
    require(found==chosen and out/'stub.o' in groups[0],chosen-found)
    defs,refs = ([set(),set()] for _ in range(2))
    for i,paths in enumerate(groups):
        for path in paths:
            for n,defined,_,_ in symbols(path.read_bytes()):
                (defs if defined else refs)[i].add(n)
    require(not (refs[0]-defs[0])&defs[1],(refs[0]-defs[0])&defs[1])
    shared = (refs[1]-defs[1]) & defs[0]
    script = version.read_text()
    require(script.startswith('{ local:') and script.count(':')==1,'Calc version map')
    local = set(script.split(':')[1].split('}')[0].replace(';',' ').split()) - shared
    (out/'calc.map').write_text('{ local:\n'+';\n'.join(sorted(local))+';\n};\n')
    (out/'dialogs.map').write_text('{ global: sst_calc_dialog_v1; local: *; };\n')
    for i,paths in enumerate(groups):
        for j,path in enumerate(paths):
            data = bytearray(path.read_bytes())
            changed = False
            for n,defined,other,pos in symbols(data):
                if n in shared and other&3 in (1,2):
                    data[pos] &= 0xfc
                    changed = True
            if changed:
                target = out/('%d-%d-'%(i,j)+path.name)
                target.write_bytes(data)
                order = order.replace(str(path)+'(',str(target)+'(')
                paths[j] = target
        (out/((calc,dialogs)[i]+'.list')).write_text('\n'.join(map(str,paths))+'\n')
    (out/'calc.order').write_text(order)
    print('provider objects',len(groups[1]),'shared references',len(shared),flush=True)


def link(out,sax,hint,runtime):
    runs = (sax/'inputs').read_text().split()[1]
    os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1',SST251_RELATIVE_OBJECT=runs,
                      SST251_SHARED_UNWIND=str(runtime))
    import desktop251 as d
    d.logs = out/'logs'
    d.logs.mkdir()
    start = d.start
    flags = [*d.flags,'-Wl,-T,'+str(here/'readonly-frames251.ld'),'-Wl,--gc-sections']
    d.start = [*start,hint]
    d.flags = [*flags,'-Wl,--version-script='+str(out/'calc.map'),
               '-Wl,--section-ordering-file='+str(out/'calc.order')]
    d.liblists[calc] = out/(calc+'.list')
    omit = {'libicui18n.so.78','liborcus-parser-0.21.so.0','libtextconversiondlgslo.so'}
    if os.getenv('SST251_SPLIT_FORUI') == '1':
        omit.add('libforuilo.so')
    if d.link(calc,out,omit=omit):
        raise RuntimeError((d.logs/calc).read_text()[-1600:])
    d.start = [*start,out/calc]
    d.flags = [*flags,'-Wl,--version-script='+str(out/'dialogs.map')]
    d.liblists[calc] = out/(dialogs+'.list')
    del os.environ['SST251_RELATIVE_OBJECT']
    provider = out/'provider'
    if d.link(calc,provider,omit=omit,soname=dialogs):
        raise RuntimeError((d.logs/calc).read_text()[-1600:])
    (provider/calc).replace(out/dialogs)
    for n in (calc,dialogs):
        sp.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',out/n],check=True)


if __name__ == '__main__':
    commands,sax,version,hint,runtime = (Path(s).resolve(strict=True) for s in sys.argv[1:])
    out = Path.cwd()
    compile_parts(out,commands)
    partition(out,sax,version)
    link(out,sax,hint,runtime)
