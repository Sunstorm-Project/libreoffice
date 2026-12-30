# SPDX-License-Identifier: MPL-2.0
"""Apply recovery startup and dispatch changes to the paired desktop sources."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
Source = runpy.run_path(str(here/'metadata-demand251.py'))['Source']
unit = Path('framework/source/services/autorecovery.cxx')


def desktop(text):
    s = Source(text)
    # Only a launch actually eligible for the backing component needs
    # this test. Both a saved session and recovery data veto the window.
    s.change('''    // Backing Component
    bool bCrashed            = false;
    bool bExistsRecoveryData = false;
    bool bExistsSessionData  = false;

    impl_checkRecoveryState(bCrashed, bExistsRecoveryData, bExistsSessionData);

''','')
    s.change('''            (!bExistsRecoveryData                                                  ) &&
            (!bExistsSessionData                                                   ) &&''',
             '''            !impl_hasSavedEntries251() &&''')
    helper = s.section('/** @short  check if recovery must be started or not.', '\nReference< css::frame::XSynchronousDispatch > g_xRecoveryUI;')
    for token in ('bRecoveryDataExists = elements && !session;',
                  'bSessionDataExists = elements && session;',
                  'RecoveryList::get()', 'RecoveryInfo::Crashed::get()',
                  'CrashReporter::crashReportInfoExists()', 'RecoveryInfo::SessionData::get()'):
        if helper.count(token)!=1:
            raise ValueError(('recovery state changed',token))
    s.change(helper,'''bool impl_hasSavedEntries251()
{
    return officecfg::Office::Recovery::RecoveryList::get()->hasElements();
}
''')
    s.change('''        bool bCrashed            = false;
        bool bExistsSessionData  = false;
''','')
    s.change('''        impl_checkRecoveryState(bCrashed, bExistsRecoveryData, bExistsSessionData);''',
             '''        // Read fresh state here. Startup callbacks can change the list.
        bExistsRecoveryData = impl_hasSavedEntries251()
            && !officecfg::Office::Recovery::RecoveryInfo::SessionData::get();''')
    s.change('''                bCrashed               // => crash without files => error report''',
             '''                officecfg::Office::Recovery::RecoveryInfo::Crashed::get()
#if HAVE_FEATURE_BREAKPAD
                || CrashReporter::crashReportInfoExists()
#endif''')
    # The receiver compares Protocol and Path. Retain Complete for logging.
    s.change('''            Reference< css::util::XURLTransformer > xParser = css::util::URLTransformer::create( ::comphelper::getProcessComponentContext() );

            css::util::URL aCmd;
            aCmd.Complete = "vnd.sun.star.autorecovery:/disableRecovery";
            xParser->parseStrict(aCmd);''','''            css::util::URL aCmd;
            aCmd.Complete = "vnd.sun.star.autorecovery:/disableRecovery";
            aCmd.Protocol = "vnd.sun.star.autorecovery:";
            aCmd.Path = "/disableRecovery";''')
    if 'impl_checkRecoveryState' in s.text or 'bExistsSessionData' in s.text:
        raise ValueError('unexpected recovery consumer')
    return s.text


def service(text):
    s = Source(text)
    for token in ('constexpr OUString CMD_PROTOCOL = u"vnd.sun.star.autorecovery:"_ustr;',
                  'constexpr OUString CMD_DO_DISABLE_RECOVERY = u"/disableRecovery"_ustr;',
                  'if ( aURL.Protocol == CMD_PROTOCOL )','if ( aURL.Path == CMD_DO_DISABLE_RECOVERY )'):
        if token not in text:
            raise ValueError(('review recovery URL',token))
    # Use the same last-value and failed-conversion policy as the model
    # argument reader. The input sequence lives through the entire call.
    pair = runpy.run_path(str(here.parent/'model-arguments.py'))['pair_reader']
    # All five sequences are local to their callers. Share the typed
    # reverse lookup, with a reference valid only for that call.
    anchor = 'class AutoRecovery  : private cppu::BaseMutex'
    factory = '''template<typename Arguments>
auto recoveryReader251(const Arguments& args251)
{
''' + pair.replace('    const auto read251 = ', '    return ') + '''
}

'''
    reader = '    const auto read251 = recoveryReader251(args251);'
    s.change(anchor, factory+anchor)
    s.change(pair, reader)
    s.change('''     DispatchParams(const ::comphelper::SequenceAsHashMap&             lArgs ,
                    const css::uno::Reference< css::uno::XInterface >& xOwner);
''','')
    constructor = s.section('DispatchParams::DispatchParams(const ::comphelper::SequenceAsHashMap&', 'void DispatchParams::forget()')
    if constructor.count('lArgs.getUnpackedValueOrDefault(')!=3:
        raise ValueError('review dispatch fields')
    fields = constructor.split('{\n',1)[1].split('};',1)[0]
    fields = fields.replace('lArgs.getUnpackedValueOrDefault(', 'read251(')
    fields = '\n'.join('    aParams.'+line.strip() for line in fields.splitlines())
    fields = fields.replace('= xOwner;', '= static_cast< css::frame::XDispatch* >(this);')
    s.change(constructor,'')
    s.change('    ::comphelper::SequenceAsHashMap lArgs(lArguments);\n\n','')
    marker = '    // disable/enable AutoSave for this office session only'
    s.change(marker,'    const auto& args251 = lArguments;\n'+reader+'\n\n'+marker)
    s.change('lArgs.getUnpackedValueOrDefault(PROP_AUTOSAVE_STATE, true)', 'read251(PROP_AUTOSAVE_STATE, true)')
    s.change('''    bAsync = lArgs.getUnpackedValueOrDefault(PROP_DISPATCH_ASYNCHRON, false);
    aParams = DispatchParams(lArgs, static_cast< css::frame::XDispatch* >(this));''',
             '    bAsync = read251(PROP_DISPATCH_ASYNCHRON, false);\n'+fields)
    s.change('''    std::vector<css::uno::Any> lParams;
    css::beans::PropertyValue aParam;

    // set root path
    aParam.Name = "nodepath";
    aParam.Value <<= OUString(CFG_PACKAGE_RECOVERY);
    lParams.push_back(css::uno::Any(aParam));''','''    css::beans::PropertyValue aParam;
    aParam.Name = "nodepath";
    aParam.Value <<= OUString(CFG_PACKAGE_RECOVERY);''')
    s.change('                    comphelper::containerToSequence(lParams)),',
             '                    { css::uno::Any(aParam) }),')
    # The full descriptor remains authoritative for custom models and
    # encryption. Consume the sequence in place without retaining a map.
    for owner, end, fields in (
        ('aInfo', '    aInfo.UsedForSaving = false;', ('FILTERNAME','TITLE','DOCUMENTTITLE')),
        ('rInfo', '    return bNoAutoSave;', ('NOAUTOSAVE',)),
    ):
        start = f'    comphelper::SequenceAsHashMap lDescriptor({owner}.Document->getArgs());'
        block = s.section(start, end)
        updated = Source(block)
        updated.change(start, f'    const auto args251 = {owner}.Document->getArgs();\n'+reader)
        for key in fields:
            prop = 'utl::MediaDescriptor::PROP_'+key+','
            updated.change('lDescriptor.getUnpackedValueOrDefault('+prop, 'read251('+prop)
        if 'lDescriptor' in updated.text:
            raise ValueError('review recovery descriptor use')
        s.change(block,updated.text)

    # Read the module's URL and document service together. Do not materialize
    # the complete local factory record, or ask an override twice.
    factories = runpy.run_path(str(here/'factory-fields251.py'))
    s.text = factories['declare'](s.text)
    s.change('''    ::comphelper::SequenceAsHashMap lModuleDescription(xManager->getByName(rInfo.AppModule));
    lModuleDescription[CFG_ENTRY_PROP_EMPTYDOCUMENTURL] >>= rInfo.FactoryURL;
    lModuleDescription[CFG_ENTRY_PROP_FACTORYSERVICE] >>= rInfo.FactoryService;''',
             '''    css::uno::Any url251, service251;
    framework::factoryPair251(xManager.get(), rInfo.AppModule,
        CFG_ENTRY_PROP_EMPTYDOCUMENTURL, CFG_ENTRY_PROP_FACTORYSERVICE, url251, service251);
    url251 >>= rInfo.FactoryURL;
    service251 >>= rInfo.FactoryService;''')
    # Share the load environment's typed UNO reply reader. Each reply is
    # released before looking up the next service.
    provider = runpy.run_path(str(here/'load-arguments251.py'))['provider_reader']
    for ns in ('uno', 'beans', 'lang'):
        provider = provider.replace(ns+'::', 'css::'+ns+'::')
    s.change('#include <com/sun/star/frame/ModuleManager.hpp>',
             '#include <com/sun/star/frame/ModuleManager.hpp>\n#include <com/sun/star/lang/IllegalArgumentException.hpp>')
    s.change('template<typename Arguments>\nauto recoveryReader251',provider+'template<typename Arguments>\nauto recoveryReader251')
    filters = s.section('        css::uno::Reference< css::container::XNameAccess > xFilterCFG(',
                        '        if (lExtensions.hasElements())')
    type_start = filters.index('        css::uno::Reference< css::container::XNameAccess > xTypeCFG(')
    old = filters.index('        ::comphelper::SequenceAsHashMap')
    if (filters.count('createInstanceWithContext(')!=2 or filters.count('getByName(')!=2
        or filters.count('getUnpackedValueOrDefault(')!=2):
        raise ValueError('review recovery filter and type lookups')
    s.change(filters,filters[:type_start]+'''        OUString sTypeRegistration = providerValue251(xFilterCFG->getByName(rInfo.DefaultFilter),
            FILTER_PROP_TYPE, OUString());
''' + filters[type_start:old]+'''        auto lExtensions = providerValue251(xTypeCFG->getByName(sTypeRegistration),
            TYPE_PROP_EXTENSIONS, css::uno::Sequence<OUString>());
''')
    # A permanent disable removes both listeners. Release the detached
    # references outside the mutex. Temporary stops still keep the sources.
    s.change('''        implts_stopListening();
        return;''','''        implts_stopListening();
        auto configListener251 = std::move(m_xRecoveryCFGListener);
        auto documentListener251 = std::move(m_xNewDocBroadcasterListener);
        auto broadcaster251 = std::move(m_xNewDocBroadcaster);
        auto config251 = std::move(m_xRecoveryCFG);
        auto modules251 = std::move(m_xModuleCFG);
        g.clear();
        return;''')

    # The temporary URL generator never consumed the old descriptor.
    # Take the same snapshot before generating the URL, and release it
    # before the actual save rather than pinning it through every retry.
    s.change('                                   comphelper::SequenceAsHashMap& rMediaDescriptor,\n', '')
    s.change('                                             comphelper::SequenceAsHashMap& /*rMediaDescriptor*/,\n','')
    s.change('''    comphelper::SequenceAsHashMap lOldArgs(rInfo.Document->getArgs());
    implts_generateNewTempURL(sBackupPath, lOldArgs, rInfo);

    // if the document was loaded with a password, it should be
    // stored with password
    comphelper::SequenceAsHashMap lNewArgs;
    css::uno::Sequence< css::beans::NamedValue > aEncryptionData =
        lOldArgs.getUnpackedValueOrDefault(utl::MediaDescriptor::PROP_ENCRYPTIONDATA,
                css::uno::Sequence< css::beans::NamedValue >());''',
             '''    css::uno::Sequence<css::beans::NamedValue> aEncryptionData;
    {
        const auto args251 = rInfo.Document->getArgs();
        implts_generateNewTempURL(sBackupPath, rInfo);
''' + '    '+reader + '''
        aEncryptionData = read251(utl::MediaDescriptor::PROP_ENCRYPTIONDATA,
                                  css::uno::Sequence<css::beans::NamedValue>());
    }
    comphelper::SequenceAsHashMap lNewArgs;''')

    # Both save paths run outside the mutex. Cache even an empty path,
    # and only within the current save pass.
    s.change('    OUString                              sBackupPath(SvtPathOptions().GetBackupPath());',
             '''    OUString path251;
    bool havePath251 = false;
    const auto backup251 = [&]() -> const OUString& {
        if (!havePath251)
        {
            path251 = SvtPathOptions().GetBackupPath();
            havePath251 = true;
        }
        return path251;
    };''')
    call = '''        g.clear();
        // changing of aInfo and flushing it is done inside implts_saveOneDoc!
        implts_saveOneDoc(sBackupPath, aInfo, xExternalProgress);'''
    s.change(call,call.replace('sBackupPath','backup251()'),count=2)
    return s.text


def overlay(out):
    dest = out/unit
    dest.write_text(service(dest.read_text()))


def paired(src, out, recipes, control):
    # Reproduce the existing model argument transform before editing its
    # recovery consumer. The title helper belongs to a separate overlay.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        runpy.run_path(str(recipes.parent/'model-arguments.py'))['pair_consumers'](src,root)
        text = (root/unit).read_text()
    dest = out/unit
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('x') as stream:
        stream.write(text if control else service(text))
