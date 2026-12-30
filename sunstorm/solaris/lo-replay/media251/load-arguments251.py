# SPDX-License-Identifier: MPL-2.0
"""Keep one mutable descriptor. Read single values directly from UNO replies."""
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
pair = runpy.run_path(str(here.parent/'model-arguments.py'))['pair_reader']

# These are the canonical File > New requests shipped by new-menu251.py.
# Do not generalize to template paths, slots, queries or external factories.
def new_document(url):
    return '(' + ' || '.join(f'{url} == u"private:factory/s{app}"_ustr'
                             for app in ('writer','calc','draw')) + ')'


provider_reader = '''// Use the same duplicate-key and conversion rules as SequenceAsHashMap.
// Never retain pointers into a model or provider reply across a UNO call.
template<typename Rows, typename T>
T loadValue251(const Rows& args251, const OUString& name, T absent)
{
''' + pair + '''
    return read251(name, absent);
}

template<typename T>
T providerValue251(const uno::Any& reply, const OUString& name, T absent)
{
    if (!reply.hasValue())
        return absent;
    uno::Sequence<beans::NamedValue> named;
    if (reply >>= named)
        return loadValue251(named, name, absent);
    uno::Sequence<beans::PropertyValue> properties;
    if (reply >>= properties)
        return loadValue251(properties, name, absent);
    throw lang::IllegalArgumentException(
        u"Any contains wrong type."_ustr, uno::Reference<uno::XInterface>(), -1);
}

'''


def transform(text):
    once = runpy.run_path(str(here/'path-storage251.py'))['once']
    # New has no existing document URL. The subsequent frame recycling
    # decision (including the backing frame) still belongs to LoadEnv.
    text = once(text, '''        (ProtocolCheck::isProtocol(m_aURL.Complete, EProtocol::PrivateObject ))
        /*TODO should be private:factory here tested too? */''',
                '''        (ProtocolCheck::isProtocol(m_aURL.Complete, EProtocol::PrivateObject )) ||
        ''' + new_document('m_aURL.Complete'))
    anchor = 'comphelper::SequenceAsHashMap addModelArgs('
    text = once(text, anchor, provider_reader + anchor)
    # An explicit void macro mode still replaces the caller's value. A typed
    # accessor cannot distinguish that case from a missing field.
    text = once(text, '''        comphelper::SequenceAsHashMap aModelArgs(xModel->getArgs());
        auto pIt = aModelArgs.find(utl::MediaDescriptor::PROP_MACROEXECUTIONMODE);
        if (pIt != aModelArgs.end())
            rResult[utl::MediaDescriptor::PROP_MACROEXECUTIONMODE] = pIt->second;''',
                '''        const auto model = xModel->getArgs();
        for (sal_Int32 i = model.getLength(); i > 0; --i)
        {
            const auto& arg = model[i-1];
            if (arg.Name == utl::MediaDescriptor::PROP_MACROEXECUTIONMODE)
            {
                rResult[utl::MediaDescriptor::PROP_MACROEXECUTIONMODE] = arg.Value;
                break;
            }
        }''')
    text = once(text,'    comphelper::SequenceAsHashMap stlMediaDescriptor(lMediaDescriptor);\n','')
    for key,typ,var in [('INPUTSTREAM','io::XInputStream','xStream'),('MODEL','frame::XModel','xModel')]:
        text = once(text, f'''        auto pIt = stlMediaDescriptor.find(utl::MediaDescriptor::PROP_{key});
        css::uno::Reference< css::{typ} > {var};
        if (pIt != stlMediaDescriptor.end())
            pIt->second >>= {var};''', f'''        const auto {var} = loadValue251(lMediaDescriptor,
            utl::MediaDescriptor::PROP_{key}, uno::Reference<{typ}>());''')
    # Preserve the time of each lookup. A query, handler or filter may
    # change the configuration while the loader has released its mutex.
    for var,expr,field in [
        ('lTypeProps','xTypeCont->getByName(sType)','u"PreferredFilter"_ustr'),
        ('lFilterProps','xFilterCont->getByName(sFilter)','u"Flags"_ustr'),
        ('lProps','xSet->nextElement()','PROP_NAME'),
        ('lFilterProps','xFilterCont->getByName(sFilter)','u"UIComponent"_ustr'),
        ('lLoaderProps','xSet->nextElement()','PROP_NAME'),
        ('lProps','xFilterCfg->getByName(sFilter)','FILTER_PROPNAME_ASCII_DOCUMENTSERVICE')]:
        read = var+'.getUnpackedValueOrDefault('+field+', '
        pos = text.index(read)
        start = text.rindex('    ::comphelper::SequenceAsHashMap',0,pos)
        start = text.rindex('\n',0,start)+1
        end = text.index('\n',start)+1
        if ''.join(text[start:end].split())!='::comphelper::SequenceAsHashMap'+var+'('+expr+');':
            raise ValueError(('review provider reply',var))
        text = once(text[:start]+text[end:],read,'providerValue251('+expr+', '+field+', ')
    for suffix,init in [(';',';'),('(xModel->getArgs());',' = xModel->getArgs();')]:
        text = once(text, 'comphelper::SequenceAsHashMap lOldDocDescriptor'+suffix,
                    'uno::Sequence<beans::PropertyValue> lOldDocDescriptor'+init)
    old = 'lOldDocDescriptor.getUnpackedValueOrDefault('
    if text.count(old)!=3:
        raise ValueError('review frame reuse')
    text = text.replace(old, 'loadValue251(lOldDocDescriptor, ').replace(
        'loadValue251(lOldDocDescriptor, \n', 'loadValue251(lOldDocDescriptor,\n')
    text = once(text, '''    ::comphelper::SequenceAsHashMap lArgs;
    lArgs[u"Bookmark"_ustr] <<= aURL.Mark;
    xDispatcher->dispatch(aCmd, lArgs.getAsConstPropertyValueList());''',
                '''    beans::PropertyValue bookmark;
    bookmark.Name = u"Bookmark"_ustr;
    bookmark.Value <<= aURL.Mark;
    xDispatcher->dispatch(aCmd, { bookmark });''')
    if text.count('comphelper::SequenceAsHashMap')!=3:
        raise ValueError('review remaining mutable loader maps')
    return text
