"""Rebuild the paired EditEngine and configuration overlay from a suite build."""
from pathlib import Path
import argparse
import runpy
import shlex
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument('current', type=Path, nargs='?')
parser.add_argument('--sources', type=Path, help='generate only, from this source tree')
parser.add_argument('out', type=Path)
args = parser.parse_args()
if (args.current is None) == (args.sources is None):
    parser.error('specify a build or --sources SRC')
out = args.out.resolve()
out.mkdir()
src = args.sources if args.sources else Path('/src')
units = {}


def change(file, old, new):
    content = units.setdefault(file, (src/file).read_text())
    if content.count(old) != 1:
        raise ValueError((file, old))
    units[file] = content.replace(old, new)


# ReleaseTree objects drop their initial tree immediately. Avoid constructing
# that unused tree, and avoid reopening it just to discover no listener.
config = 'unotools/source/config/configitem.cxx'
change(config, '''    if (nSetMode & ConfigItemMode::ReleaseTree)
        ConfigManager::getConfigManager().addConfigItem(*this);''',
       '''    if ((nSetMode & ConfigItemMode::ReleaseTree)
        || sSubTree == u"Office.Writer/AutoFunction")
        ConfigManager::getConfigManager().registerConfigItem(this);''')
change(config, '''    if(!m_xHierarchyAccess.is())
        xRet = ConfigManager::acquireTree(*this);''',
       '''    if(!m_xHierarchyAccess.is())
    {
        xRet = ConfigManager::acquireTree(*this);
        if (!(m_nMode & ConfigItemMode::ReleaseTree))
            m_xHierarchyAccess = xRet;
    }''')
anchor = 'void ConfigItem::RemoveChangesListener()\n{'
change(config, anchor, anchor + '''
    if (!xChangeLstnr.is())
        return;''')

# Keep public construction eager. Only the shared EditEngine entry point
# may use common preferences without first loading Writer's AutoFormat.
header = 'include/editeng/acorrcfg.hxx'
change(header, '    SvxAutoCorrCfg();', '''    SvxAutoCorrCfg();
    static SAL_DLLPRIVATE SvxAutoCorrect* GetForEditEngine251();
private:
    SAL_DLLPRIVATE explicit SvxAutoCorrCfg(bool loadWriter);
    static SAL_DLLPRIVATE SvxAutoCorrCfg& Common251();
public:''')
cfg = 'editeng/source/misc/acorrcfg.cxx'
change(cfg, 'SvxAutoCorrCfg::SvxAutoCorrCfg() :', '''SvxAutoCorrCfg::SvxAutoCorrCfg() : SvxAutoCorrCfg(true) {}

SvxAutoCorrCfg::SvxAutoCorrCfg(bool loadWriter) :''')
change(cfg, '    aSwConfig.Load(true);', '''    if (loadWriter)
        aSwConfig.Load(true);''')
change(cfg, '''SvxAutoCorrCfg& SvxAutoCorrCfg::Get()
{
    static SvxAutoCorrCfg theSvxAutoCorrCfg;
    return theSvxAutoCorrCfg;
}''', '''SvxAutoCorrCfg& SvxAutoCorrCfg::Common251()
{
    static SvxAutoCorrCfg common(false);
    return common;
}

SvxAutoCorrect* SvxAutoCorrCfg::GetForEditEngine251()
{
    return Common251().GetAutoCorrect();
}

SvxAutoCorrCfg& SvxAutoCorrCfg::Get()
{
    static SvxAutoCorrCfg& full = []() -> SvxAutoCorrCfg& {
        auto& common = Common251();
        common.aSwConfig.Load(true);
        return common;
    }();
    return full;
}''')
for unit in ('impedit2', 'editview'):
    change('editeng/source/editeng/'+unit+'.cxx',
           'SvxAutoCorrCfg::Get().GetAutoCorrect()', 'SvxAutoCorrCfg::GetForEditEngine251()')

# SfxBaseModel already listens to its shell. Route its print events through
# that subscription, including a menu-initiated first job. Registering a new
# broadcaster listener mid-event could miss the event or deliver it twice.
model = 'sfx2/source/doc/sfxbasemodel.cxx'
helper = 'sfx2/source/doc/printhelper.cxx'
decl = 'sfx2/source/doc/printhelper.hxx'
for event in ('LoadFinished', 'DocCreated'):
    anchor = '        case SfxEventHintId::'+event+':\n        {\n'
    change(model, anchor+'            impl_getPrintHelper();\n', anchor)
change(model, '''    impl_getPrintHelper();
    if ( m_pData->m_xPrintable.is() )
        m_pData->m_xPrintable->removePrintJobListener''',
       '''    if ( m_pData->m_xPrintable.is() )
        m_pData->m_xPrintable->removePrintJobListener''')
change(decl, '    SfxPrintHelper() ;', '''    SfxPrintHelper() ;
    void attachModel251(SfxObjectShell& shell);
    void forwardJob251(SfxBroadcaster& source, const SfxHint& hint);''')
anchor = 'SfxPrintHelper::~SfxPrintHelper()'
change(helper, anchor, '''void SfxPrintHelper::attachModel251(SfxObjectShell& shell)
{
    m_pData->m_pObjectShell = &shell;
}

void SfxPrintHelper::forwardJob251(SfxBroadcaster& source, const SfxHint& hint)
{
    m_pData->Notify(source, hint);
}

'''+anchor)
change(model, '''    m_pData->m_xPrintable->initialize( { Any(Reference < frame::XModel > (this)) } );''',
       '''    if (m_pData->m_pObjectShell)
        m_pData->m_xPrintable->attachModel251(*m_pData->m_pObjectShell);''')
anchor = '        postEvent_Impl( rNamedHint.GetEventName(), pViewHint ? pViewHint->GetController() : Reference< frame::XController2 >(), aSupplement );'
change(model, anchor, anchor+'''
        if (rNamedHint.GetEventId() == SfxEventHintId::PrintDoc && m_pData
            && m_pData->m_pObjectShell.get() == &rBC)
        {
            impl_getPrintHelper();
            auto printable = m_pData->m_xPrintable;
            printable->forwardJob251(rBC, rHint);
        }''')

arguments = runpy.run_path(str(Path(__file__).resolve().parents[1]/'model-arguments.py'))
units[model] = arguments['transform'](units[model], (src/arguments['media']).read_text())

batch = runpy.run_path(str(Path(__file__).with_name('config-batch251.py')))
units[config] = batch['permissions'](units[config])
runs = runpy.run_path(str(Path(__file__).with_name('paragraph-runs251.py')))
units[runs['engine']] = runs['paragraphs'](units[runs['engine']])
for name, content in units.items():
    target = out/name
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(content)

if args.sources:
    raise SystemExit(0)

rows = (args.current/'changes.tsv').read_text().splitlines()
objects = dict(line.split('\t') for line in rows)
if len(objects) != len(rows):
    raise ValueError('duplicate object')
for name in units:
    if not name.endswith('.cxx'):
        continue
    obj = Path(name).with_suffix('.o')
    key = str(Path('/tmp/check/workdir/CxxObject')/obj)
    prior = Path(objects[key])
    build = prior.parents[len(obj.parts)-1]
    split = build.name == 'split'
    if split:
        build = build.parent
    cmd, = [line for line in (build/'log3').read_text().splitlines()
            if ' -c $S/'+name+' ' in line]
    cmd = cmd[cmd.index('sparc-sun-solaris2.7-g++ '):]
    for k,v in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
        cmd = cmd.replace(k,v)
    argv = shlex.split(cmd)
    i = argv.index('-o')+1
    if argv[i] != key or '-fPIC' not in argv or set(argv) & {'&&','-MF','-MMD','-MD'}:
        raise ValueError(name)
    argv.append('-ffunction-sections')
    if not split:
        argv.append('-Os')
    for mode in ('control-objects','demand'):
        target = out/mode/obj
        target.parent.mkdir(parents=True, exist_ok=True)
        argv[i] = str(target)
        if mode == 'demand':
            argv[argv.index(str(src/name))] = str(out/name)
            argv[1:1] = ['-I'+str(out/'include'), '-iquote', str((src/name).parent)]
        with target.with_suffix('.log').open('w') as log:
            subprocess.run(argv, cwd=src, stdout=log, stderr=log, check=True)
        if mode == 'control-objects':
            subprocess.run(['cmp', prior, target], check=True)
    objects[key] = str(target)
(out/'changes.tsv').write_text(''.join(f'{a}\t{b}\n' for a,b in objects.items()))
