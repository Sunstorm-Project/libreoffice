# SPDX-License-Identifier: MPL-2.0
"""Check the batch routing against the 508 source, without a cross compiler."""
from pathlib import Path
from textwrap import dedent
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

def compare_recovery(out,root):
    section = runpy.run_path(str(here/'check-metadata-demand251.py'))['section']
    recovery = runpy.run_path(str(here/'recovery-demand251.py'))
    generated = out/'trial/changed'
    app = (generated/'desktop/source/app/app.cxx').read_text()
    service = (generated/recovery['unit']).read_text()
    before = out/'control/changed'/recovery['unit']
    assert recovery['service'](before.read_text())==service
    assert 'const auto args251 = xDocument->getArgs2(' in service
    assert service.index('implts_stopListening();') < service.index('auto configListener251') < service.index('g.clear();\n        return;') < service.index('const auto& args251 = lArguments;')
    assert service.count('providerValue251(')==3 and service.count('factoryPair251(')==2
    assert service.index('xFilterCFG->getByName(') < service.index('u"com.sun.star.document.TypeDetection"_ustr')
    assert 'lModuleDescription' not in service and 'lFilterProps' not in service and 'lTypeProps' not in service
    assert 'aCmd.Path = "/disableRecovery";' in app and 'aCmd.Protocol = "vnd.sun.star.autorecovery:";' in app
    assert app.count('impl_hasSavedEntries251()')==3
    assert service.count('implts_saveOneDoc(backup251(), aInfo, xExternalProgress);')==2
    assert 'lOldArgs' not in service and 'rMediaDescriptor' not in service
    assert service.count('read251(utl::MediaDescriptor::PROP_')==7
    assert service.count('implts_generateNewTempURL(')==3
    assert 'lPatchDescriptor[utl::MediaDescriptor::PROP_FILTERNAME]' in service
    pieces = {
        'DETACH':section(service,'        implts_stopListening();\n        auto configListener251', '        return;'),
        'LOOKUP':section(service,'template<typename Arguments>\nauto recoveryReader251',
                         'class AutoRecovery  : private cppu::BaseMutex').replace('arg.Value ', 'arg.ValueData '),
        'PATH':section(service,'    OUString path251;', '    // Set the default timer action'),
        'SAVE':section(service,'    css::uno::Sequence<css::beans::NamedValue> aEncryptionData;',
                       '    // Further it must be saved').replace('rInfo.Document->','rInfo.DocumentPtr->'),
        'SAVED':section(app,'bool impl_hasSavedEntries251()', 'Reference< css::frame::XSynchronousDispatch > g_xRecoveryUI;'),
        'BACKING':section(app,'        if ((!rCmdLineArgs.WantsToLoadDocument()', '\n        {'),
        'RECOVER':section(app,'        bExistsRecoveryData = impl_hasSavedEntries251()', '\n        {'),
        'READER':section(service,'    const auto& args251 = lArguments;', '    // disable/enable AutoSave'),
        'FIELDS':section(service,'    bAsync = read251(', '    // Hold this instance alive')
    }
    template = (here/'check-recovery-demand251.cxx').read_text()
    for name,code in pieces.items():
        template = template.replace('@'+name+'@',code)
    fixture=root/'recovery.cxx'
    fixture.write_text(template)
    for feature in ('0','1'):
        subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-O1',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        '-DHAVE_FEATURE_BREAKPAD='+feature,fixture,'-o',root/'recovery'],check=True)
        subprocess.run([root/'recovery'],check=True)


def compare_loader(out,root):
    unit = 'changed/framework/source/loadenv/loadenv.cxx'
    old,new = [(out/mode/unit).read_text() for mode in ('control','trial')]
    loader = runpy.run_path(str(here/'load-arguments251.py'))
    assert new==loader['transform'](old)
    guard = loader['new_document']
    search = new.index('LoadEnv::impl_searchAlreadyLoaded()')
    assert search < new.index(guard('m_aURL.Complete')) < new.index('xSupplier->getFrames()',search)
    assert new.count('impl_searchRecycleTarget()')==old.count('impl_searchRecycleTarget()')>0
    desktop = (out/'trial/changed/desktop/source/app/app.cxx').read_text()
    start = desktop.index('OUString GetURL_Impl(')
    assert start < desktop.index(guard('rName')) < desktop.index('smartRel2Abs(',start)
    assert old.count('comphelper::SequenceAsHashMap')==14
    assert new.count('comphelper::SequenceAsHashMap')==3
    assert new.count('providerValue251(')==7
    for call in ('getByName(', 'createInstanceWithContext(', 'xModel->getArgs()',
                 'xSet->nextElement()', 'xDetect->queryTypeByDescriptor('):
        assert new.count(call)==old.count(call)>0
    code = new[new.index('template<typename Rows, typename T>'):new.index('comphelper::SequenceAsHashMap addModelArgs(')]
    fixture=root/'loader.cxx'
    fixture.write_text((here/'check-load-arguments251.cxx').read_text()
                       .replace('@READERS@',code).replace('@FACTORY@',guard('name')))
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-O1',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    fixture,'-o',root/'loader'],check=True)
    subprocess.run([root/'loader'],check=True)


def compare_defaults(out,root):
    files = {}
    for name,transform in ops['defaults']['units'].items():
        old, new = [(out/mode/'changed'/name).read_text() for mode in ('control','trial')]
        assert old==(src/name).read_text() and new==transform(old)
        files[Path(name).stem]=new
    # Compare the moved statements with upstream separately from the
    # generator. The normal request must still complete in the caller.
    def section(source, begin, end):
        return source.split(begin, 1)[1].split(end, 1)[0]
    def moved(unit, name):
        block = section(files[unit], name+' = [&]() __attribute__((noinline, cold))\n',
                        name+'();')
        lines = dedent(block).rstrip().splitlines()
        assert lines[0]=='{' and lines[-1]=='};'
        return '\n'.join(lines[1:-1]).rstrip()
    dispatch = (src/'desktop/source/app/dispatchwatcher.cxx').read_text()
    start = dispatch.index('                if ( xDoc.is() )', dispatch.index('bool DispatchWatcher::executeDispatchRequests('))
    stop = dispatch.index('                // request is completed',start)
    assert moved('dispatchwatcher','finishBatch251')==dedent(dispatch[start:stop]).rstrip()
    assert files['dispatchwatcher'].count('RequestsCompleted();')==dispatch.count('RequestsCompleted();')
    assert files['dispatchwatcher'].index('finishBatch251();') < files['dispatchwatcher'].rindex('RequestsCompleted();')
    logger = (src/'vcl/source/uitest/logger.cxx').read_text()
    event = 'void UITestLogger::logEvent(const EventDescription& rDescription)\n{\n'
    assert moved('logger','formatEvent251')==dedent(section(logger,event,'\n}'))
    assert section(files['logger'],event,'auto formatEvent251').strip()=='if (!mbValid)\n        return;'
    toolkit = (src/'toolkit/source/awt/vclxtoolkit.cxx').read_text()
    controls = moved('vclxtoolkit','createControl251')
    switch = '        switch ( eType )'
    start = toolkit.index(switch,toolkit.index('vcl::Window* VCLXToolkit::ImplCreateWindow('))
    stop = toolkit.index('\n    }\n\n    // tdf#126717',start)
    first = toolkit.index('            case WindowType::WORKWINDOW:',start)
    last = toolkit.index('            case WindowType::CONTROL:',first)
    assert controls==dedent(toolkit[start:first]+toolkit[last:stop])
    assert files['vclxtoolkit'].count(toolkit[first:last])==1
    assert files['vclxtoolkit'].count('case WindowType::')==toolkit.count('case WindowType::')
    assert 'SvtAccessibilityOptions::SetVCLSettings();' in files['app']
    assert 'svtools::ApplyFontSubstitutionsToVcl();' in files['app']
    template = (here/'check-desktop-defaults251.cxx').read_text()
    for token,unit,signature in [
            ('APPEARANCE','apearcfg','void SvtTabAppearanceCfg::SetApplicationDefaults'),
            ('DESKTOP','app','void Desktop::OverrideSystemSettings'),
            ('ENABLED','fontsubstconfig','bool IsFontSubstitutionsEnabled()'),
            ('PAIRS','fontsubstconfig','std::vector<SubstitutionStruct> GetFontSubstitutions()'),
            ('APPLY','fontsubstconfig','void ApplyFontSubstitutionsToVcl()')]:
        source = files[unit]
        start = source.index(signature)
        template = template.replace('@'+token+'@', source[start:source.index('\n}',start)+2])
    fixture = root/'defaults.cxx'
    fixture.write_text(template)
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-O1',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    fixture,'-o',root/'defaults'],check=True)
    subprocess.run([root/'defaults'],check=True)


def compare_paths(out,root):
    section = runpy.run_path(str(here/'check-metadata-demand251.py'))['section']
    template = (here/'check-path-roundtrip251.cxx').read_text()
    for mode in ('control','trial'):
        src = (out/mode/'changed/framework/source/services/substitutepathvars.cxx').read_text()
        common = section(src,'enum PreDefVariable','typedef comphelper::')
        if mode=='control':
            template = template.replace('@COMMON@',common)
        else:
            assert common in template
        code = '''struct SubstitutePathVariables : cppu::OWeakObject {
    PredefinedPathVariables m_aPreDefVars{};
    OUString work;
    void SetPredefinedPathVariables() {}
    OUString GetWorkVariableValue() { return work; }
    OUString GetWorkPath() { return work; }
    OUString GetPathVariableValue(OUString value) { return value; }
    void impl_initialize();
    OUString impl_substituteVariable(const OUString&,bool);
    OUString reverse(OUString aURL);
''' + section(src,'std::array<ReSubstFixedVarOrder','\n};') + '\n};\n'
        code += section(src,'void SubstitutePathVariables::impl_initialize()', 'void SAL_CALL SubstitutePathVariables::initialize')
        code += section(src,'const OUString& SubstitutePathVariables::value251(', 'OUString SubstitutePathVariables::impl_reSubstituteVariables')
        code += 'OUString SubstitutePathVariables::reverse(OUString aURL)\n{\n'
        code += section(src,'if (!m_sorted251)' if mode=='control' else 'if (!m_reverseCount251)',
                        '// This method support both request schemes')
        template = template.replace('@'+mode.upper()+'@',code.replace('SubstitutePathVariables',mode.title()))
    fixture = root/'paths.cxx'
    fixture.write_text(template)
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-O1',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    fixture,'-o',root/'paths'],check=True)
    subprocess.run([root/'paths'],check=True)


here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'desktop-batch251.py'))
src = Path(sys.argv[1]).resolve()
archive = Path(sys.argv[2]).resolve()
table = Path(sys.argv[3]).resolve()
base = '3a18629d60e8b36820f62a896539eed28528bb6e'
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/'original').mkdir()
    subprocess.run(['tar','-xf','-','-C',root/'original'],check=True,input=subprocess.check_output(
        ['git','archive',base+':sunstorm/solaris/lo-replay'],cwd=here.parents[3]))
    samples = {ops['icon_unit']:Path('sources/icon-index251.hxx'),
               ops['form_unit']:Path('sources/motif-builder251.hxx')}
    invalid = root/'other.zip'
    invalid.write_bytes(b'wrong archive')
    try:
        ops['sources'](src,root/'original/media251',root/'invalid',invalid,table)
    except ValueError as exc:
        assert 'Colibre input mismatch' in str(exc)
    else:
        raise AssertionError('accepted wrong Colibre ZIP')
    out = root/'batch'
    units = ops['sources'](src,root/'original/media251',out,archive,table)
    compare_recovery(out,root)
    compare_loader(out,root)
    compare_defaults(out,root)
    compare_paths(out,root)
    # Captured gbuild recipes use the builder's mount points.
    build_src = Path('/src')
    build_dir = Path('/tmp/check')
    profile = root/'reference'
    profile.mkdir()
    names = [line.split()[0] for line in (here/'desktop-overlay251.list').read_text().splitlines()]
    names.extend('objects/'+unit+'.o' for unit in (here/'desktop-o2251.list').read_text().splitlines())
    names.append('objects/xmloff/source/style/xmlstyle.o')
    names.append('objects/xmloff/source/draw/shapeimport.o')
    names.append('objects/framework/source/loadenv/loadenv.o')
    names.append('objects/framework/source/services/pathsettings.o')
    names.append('objects/framework/source/services/autorecovery.o')
    names.append('objects/framework/source/services/modulemanager.o')
    names.append('objects/framework/source/services/substitutepathvars.o')
    names.extend('objects/svtools/source/config/'+name+'.o' for name in ('apearcfg','fontsubstconfig'))
    names.append('objects/sfx2/source/doc/SfxDocumentMetaData.o')
    names.append('objects/sfx2/source/appl/app.o')
    names.append('objects/sfx2/source/appl/appuno.o')
    names.append('objects/vcl/source/bitmap/dibtools.o')
    for path in (*ops['requests']['units'], ops['runs']['scanner'], *ops['locales']['units'],ops['numeric']['scanner'],ops['colors']['unit'],str(ops['doc_ui']['keys']), str(ops['doc_ui']['manager']), *ops['storage']['units'], ops['wrapper_stem']+'.cxx',ops['image_stem']+'.cxx',ops['dictionary']['unit'],ops['languages']['unit'], *ops['constructors']['sources'], *ops['defaults']['units'],
                 *ops['odf_text']['sources'], *ops['draw_streams']['sources']):
        obj = ('objects/CxxObject/' if path[:-4] in ops['stock'] else 'objects/')+str(Path(path).with_suffix('.o'))
        if obj not in names:
            names.append(obj)
    xml = ops['xml']
    for stem in sorted(xml['stems']):
        names.append(('objects/CxxObject/' if stem in ops['stock'] else 'objects/')+stem+'.o')
    (profile/'body').write_text('\n'.join(names)+'\n')
    commands = root/'commands'
    selected = {}
    with commands.open('w') as log:
        for name,(stem,file,_) in ops['desktop_inventory'](profile).items():
            key=ops['unit_key'](stem,file)
            if key not in ops['changed']:
                continue
            selected[name] = key
            (profile/name).parent.mkdir(exist_ok=True,parents=True)
            unit = samples.get(key,units[key])
            (profile/name).write_bytes((out/'control'/unit).read_bytes())
            if stem in ops['stock']:
                continue
            print(f'sparc-sun-solaris2.7-g++ -mcpu=v7 -fPIC -O2 -I$S/include -I$W/UnoApiHeadersTarget/udkapi/normal -c $S/{stem}.cxx -o $W/CxxObject/{stem}.o',file=log)

    private = root/'private'
    seen = set()
    run = subprocess.run
    def route(args, **kwargs):
        if args[0]=='bash':
            return run(args,**kwargs)
        target = Path(args[args.index('-o')+1])
        source = Path(args[args.index('-c')+1])
        mode = target.relative_to(out).parts[0]
        name = str(target.relative_to(out/mode))
        key = selected[name]
        stock = key in {Path(k).name for k in ops['stock']}
        mappings = [a for a in args if a.startswith('-fmacro-prefix-map=')]
        expected = f"-fmacro-prefix-map={out/mode/'changed'}={build_src}"
        assert mappings == ([expected] if mode=='trial' and key in ('shapeimport','sdxmlexp','sdxmlimp','txtimp','txtparae','print3','printdlg','genprnpsp','langtab','lokhelper','graphichelper','StylesPreviewWindow','xmlexp','tablestylesparser','zformat','zforscan','syslocale','localedatawrapper','zforlist',
                'cairopixelprocessor2d','dlistimp','iprcache','EnumContext','fontcharmap','DocWindow','ITiledRenderable') else [])
        assert ('-I'+str(out/mode/'lengths/include') in args)==(key=='printdlg')
        assert args.count('-ffunction-sections')==int(not stock and key not in (ops['command_unit'],'lngsvcmgr'))
        assert ('-I'+str(out/mode/'reader') in args)==(
            mode=='trial' and key in {Path(k).name for k in xml['stems']})
        for folder,public in [('inline',build_src/'include'),
                              ('normal',build_dir/'workdir/UnoApiHeadersTarget/udkapi/normal')]:
            flag = '-I'+str(private/folder)
            if key in ops['private_units']:
                assert args.index(flag)+1==args.index('-I'+str(public))
            else:
                assert flag not in args
        if key==ops['command_unit']:
            assert kwargs['cwd']==out/mode/'sources' and source.name=='command-index251.cxx'
            source=out/mode/units[key]
        elif key=='lngsvcmgr':
            assert kwargs['cwd']==out/mode/'sources/language' and source.name=='lngsvcmgr.cxx'
            source=kwargs['cwd']/source
        elif key==ops['icon_unit']:
            assert kwargs['cwd']==out/mode/'sources' and source.name=='ImplImageTree251.cxx'
            assert '-I/src/vcl/source/image' in args
            source = kwargs['cwd']/'icon-index251.hxx'
        elif key==ops['form_unit']:
            assert kwargs['cwd']==out/mode/'sources' and source.name=='motif-builder251.cxx'
            assert '-I/src/vcl/source/app' in args
            source = kwargs['cwd']/'motif-builder251.hxx'
        elif key in ops['original_units'] and mode=='control':
            assert source==build_src/units[key].relative_to('changed') and '-iquote' not in args
            source=out/mode/units[key]
        else:
            assert source==out/mode/units[key] and kwargs['cwd']==build_src
        if key == 'impedit2':
            include = out/mode/'sources/config/include'
            assert args.index('-I'+str(include)) < args.index('-I'+str(private/'inline'))
            assert 'GetForEditEngine251()' in (include/'editeng/acorrcfg.hxx').read_text()
            assert 'SvxAutoCorrCfg::GetForEditEngine251()' in source.read_text()
        if key == 'itemset':
            assert '-O2' in args and 'svl/source/items/itemset' in (here/'desktop-o2251.list').read_text().splitlines()
        assert ('-Os' in args)==(not stock and key not in ('ColorSets','xmlimp','txtimp','txtparae','tablestylesparser','xmlexp','itemset','fontconfig','app','dispatchwatcher','vclxtoolkit','sfxbasemodel','CommandImageResolver','hostfilter','lok','lokhelper','cairopixelprocessor2d'))
        if key in ('TextLayoutCache','impglyphitem'):
            assert '-I'+str(out/mode/'sources/include') in args
        seen.add((mode,key))
        target.write_bytes(source.read_bytes())

    # A stale control must fail before any profile is emitted.
    stale = profile/next(iter(selected))
    prior = stale.read_bytes()
    stale.write_bytes(b'stale')
    fresh = root/'fresh'
    ops['sources'](src,root/'original/media251',fresh,archive,table)
    with patch('subprocess.run',route):
        try:
            ops['rebuild'](build_src,build_dir,commands,profile,out,units,2,private)
        except ValueError as exc:
            assert 'unexpected object identity' in str(exc)
        else:
            raise AssertionError('accepted stale profile')
        assert not (out/'profile').exists() and not (out/'objects.tsv').exists()
        stale.write_bytes(prior)
        out = fresh
        seen.clear()
        ops['rebuild'](build_src,build_dir,commands,profile,out,units,2,private)
    assert len(selected)==83 and len((out/'objects.tsv').read_text().splitlines())==83
    assert seen=={(mode,key) for mode in ('control','trial') for key in ops['changed']}
    for name,key in selected.items():
        units[key]=samples.get(key,units[key])
        assert (profile/name).read_bytes()==(out/'control'/units[key]).read_bytes()
        assert (out/'profile'/name).read_bytes()==(out/'trial'/units[key]).read_bytes()
    assert not (profile/'body').samefile(out/'profile/body')
    print(len(selected), 'paired routes, stale control rejection and private profile copy passed')
