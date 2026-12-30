# SPDX-License-Identifier: MPL-2.0
"""Stage the same document-property and path changes for new and incremental builds."""
from pathlib import Path
import re


class Source:
    def __init__(self, text):
        self.text = text

    def change(self, old, new, count=1):
        if self.text.count(old) != count:
            raise ValueError(('unexpected source', old[:80], self.text.count(old)))
        self.text = self.text.replace(old, new)

    def section(self, start, end):
        if self.text.count(start) != 1:
            raise ValueError(('unexpected section', start))
        first = self.text.index(start)
        return self.text[first:self.text.index(end, first)]


def metadata(text):
    s = Source(text)
    s.change('#include <map>', '#include <array>\n#include <memory>\n#include <string_view>')
    anchor = 'class SfxDocumentMetaData:'
    s.change(anchor, Path(__file__).with_name('metadata-pending251.inc').read_text()+'\n'+anchor)
    tags = s.section('const char* const s_stdMeta[]', 'constexpr OUStringLiteral s_nsXLink')
    single = re.findall(r'^    "((?:meta|dc):[-a-z]+)",', tags, re.M)
    multiple = re.findall(r'^constexpr OUString \w+ = u"((?:meta|dc):[-a-z]+)"_ustr;', tags, re.M)
    if (len(single), len(multiple), len(set(single + multiple))) != (22, 5, 27):
        raise ValueError('metadata vocabulary changed')
    names = ''.join('    u"' + name + '",\n' for name in single + multiple)
    s.change(tags, '''constexpr std::u16string_view fields251[] = {
''' + names + '''};

size_t slot251(std::u16string_view name, bool list)
{
    const size_t start = list ? 22 : 0;
    const size_t stop = list ? std::size(fields251) : 22;
    for (size_t i = start; i < stop; ++i)
        if (fields251[i] == name)
            return i - start;
    throw css::uno::RuntimeException(u"Unexpected document property"_ustr);
}

''')
    s.change(s.section('    std::map< OUString, css::uno::Reference', '    css::uno::Reference<css::beans::XPropertyContainer> m_xUserDefined;'),
             '''    using Node251 = css::uno::Reference<css::xml::dom::XNode>;
    std::array<Node251, 22> m_meta;
    std::array<std::vector<Node251>, 5> m_metaList;
    Node251 parent251(const css::uno::Reference<css::xml::dom::XDocument>& i_xDoc);
    std::unique_ptr<PendingMeta251> m_pending251;
    void ensureDocument251(std::unique_lock<std::mutex>& guard);
    void index251();
    using Namespaces251 = css::uno::Sequence<css::beans::StringPair>;
    Namespaces251 m_savedNS251;
    bool stream251(const css::uno::Reference<css::xml::sax::XDocumentHandler>&,
                   const Namespaces251&, const MetaExtras251&);
    /// User-defined properties
''')
    s.change('const char* i_name) const', 'std::u16string_view name) const', 4)
    s.change('    const OUString name( OUString::createFromAscii(i_name) );\n', '')
    s.change('    OUString name = OUString::createFromAscii(i_name);\n', '')
    for key, count in [('m_meta', 3), ('m_metaList', 2)]:
        line = 'assert(' + key + '.find(name) != ' + key + '.end());'
        if s.text.count(line) != count:
            raise ValueError(line)
        s.text = re.sub('^ +'+re.escape(line)+'\n', '', s.text, flags=re.M)
    s.text, count = re.subn(r'(getMeta(?:Text|List)\(g, )"', r'\1u"', s.text)
    if count != 22:
        raise ValueError('metadata readers changed')
    parent = s.section('    // select nodes for standard meta data stuff', '    // select nodes for elements of which')
    s.change(parent, '    m_xParent = parent251(i_xDoc);\n    index251();\n\n')
    parent = parent.replace('m_xDoc,', 'i_xDoc,').replace('m_xParent.clear();', 'Node251 result;').replace('m_xParent', 'result')
    s.change(s.section('    // select nodes for elements of which we only', '    // initialize members corresponding'), '')
    s.change(s.section('std::vector<css::uno::Reference<css::xml::dom::XNode> > getChildNodeListByName(',
                       '// initialize state from DOM tree'),
             '''SfxDocumentMetaData::Node251 SfxDocumentMetaData::parent251(
        const css::uno::Reference<css::xml::dom::XDocument>& i_xDoc)
{
''' + parent.rstrip() + '''
    return result;
}

// Called under the existing document mutex. Publish only a complete pair.
// Do not reset pending attributes, user properties or listeners here.
void SfxDocumentMetaData::ensureDocument251(std::unique_lock<std::mutex>& guard)
{
    if (m_xDoc.is())
        return;
    auto doc = createDOM();
    auto parent = parent251(doc);
    m_xDoc = std::move(doc);
    m_xParent = std::move(parent);
    if (!m_pending251) return;
    // Reuse the regular DOM setters while holding the same lock. These
    // internal helpers never send modification notifications.
    try {
        for (const auto& entry : m_pending251->elements) {
            if (entry.values.hasElements())
                setMetaList(guard, entry.name, entry.values, nullptr);
            else if (entry.text.isEmpty())
                updateElement(guard, entry.name, &m_pending251->statistics);
            else
                setMetaText(guard, entry.name, entry.text);
        }
    } catch (...) {
        m_meta = {};
        m_metaList = {};
        m_xParent.clear();
        m_xDoc.clear();
        throw;
    }
    m_pending251.reset();
}

void SfxDocumentMetaData::index251()
{
    m_meta = {};
    m_metaList = {};
    // Keep the first singleton and every list occurrence in document order.
    // Unknown elements and duplicate singletons stay in the original tree.
    for (auto node = m_xParent->getFirstChild(); node.is(); node = node->getNextSibling())
    {
        css::uno::Reference<css::xml::dom::XElement> element(node, css::uno::UNO_QUERY);
        if (!element.is())
            continue;
        const OUString ns = element->getNamespaceURI();
        const bool dc = ns == s_nsDC;
        if (!dc && ns != s_nsODFMeta)
            continue;
        const OUString local = element->getNodeName();
        for (size_t i = 0; i < std::size(fields251); ++i)
        {
            const auto field = fields251[i];
            if (dc != (field[0] == 'd') || field.substr(dc ? 3 : 5) != local)
                continue;
            if (i >= m_meta.size())
                m_metaList[i - m_meta.size()].push_back(node);
            else if (!m_meta[i].is())
                m_meta[i] = node;
            break;
        }
    }
}

''')
    s.change('m_meta.find(name)->second', 'm_meta[slot251(name, false)]', 4)
    s.change('m_meta[name]', 'm_meta[slot251(name, false)]', 3)
    s.change('m_metaList.find(name)->second', 'm_metaList[slot251(name, true)]')
    s.change('m_metaList[name]', 'm_metaList[slot251(name, true)]')
    s.change('m_metaList[u"meta:user-defined"_ustr]', 'm_metaList[slot251(u"meta:user-defined", true)]')
    s.change('m_meta.clear();', 'm_meta = {};')
    s.change('m_metaList.clear();', 'm_metaList = {};')
    s.change('m_isInitialized(false)', 'm_isInitialized(true)')
    s.change('    std::unique_lock g(m_aMutex);\n    init(g, createDOM());\n', '')
    s.change('assert(m_xDoc.is() && m_xParent.is());', 'assert(m_xDoc.is() == m_xParent.is());')
    s.change('''        // For a new document, we create a new DOM tree here.
        xDoc = createDOM();''', '''        m_meta = {};
        m_metaList = {};
        m_xParent.clear();
        m_xDoc.clear();
        m_xUserDefined.clear();
        m_TemplateName.clear();
        m_TemplateURL.clear();
        m_TemplateDate = css::util::DateTime();
        m_AutoloadURL.clear();
        m_AutoloadSecs = 0;
        m_DefaultTarget.clear();
        m_isModified = false;
        m_isInitialized = true;
        return;''')
    # Scalar reads and writes do not need a DOM until a caller requests
    # a list, an XML operation or text requiring provider conversion.
    line = '    css::uno::Reference<css::xml::dom::XNode> xNode = m_meta[slot251(name, false)];'
    s.change(line+'\n    return (xNode.is())', '''    if (!m_xDoc.is())
        return m_pending251 ? m_pending251->get(name) : OUString();
''' + line + '\n    return (xNode.is())')
    s.change(line+'\n\n    try {\n        if (i_rValue.isEmpty())', '''    try {
        const auto slot = slot251(name, false);
        if (!m_xDoc.is()) {
            if (PendingMeta251::plain(i_rValue)) {
                if (!m_pending251) {
                    if (i_rValue.isEmpty()) return false;
                    m_pending251 = std::make_unique<PendingMeta251>();
                }
                return m_pending251->set(name, i_rValue);
            }
            ensureDocument251(rGuard);
        }
        Node251 xNode = m_meta[slot];
        if (i_rValue.isEmpty())''')
    start = s.text.index('SfxDocumentMetaData::setMetaText(')
    end = s.text.index('SfxDocumentMetaData::setMetaTextAndNotify(',start)
    body = s.text[start:end]
    if body.count('m_meta[slot251(name, false)]') != 2:
        raise ValueError('unexpected document text updates')
    s.change(body,body.replace('m_meta[slot251(name, false)]','m_meta[slot]'))
    s.change(line+'\n    if (xNode.is()) {', '''    if (!m_xDoc.is())
        return m_pending251 && name == u"meta:document-statistic"
            ? m_pending251->attribute(i_attr) : OUString();
''' + line + '\n    if (xNode.is()) {')
    marker = '        updateElement(g, u"meta:document-statistic"_ustr, &attributes);'
    s.change(marker, '''        if (!m_xDoc.is()) {
            if (!m_pending251) m_pending251 = std::make_unique<PendingMeta251>();
            m_pending251->replaceStatistics(std::move(attributes));
        } else {
    ''' + marker + '\n        }')
    mark = '    std::vector<css::uno::Reference<css::xml::dom::XNode> > const & vec ='
    s.change(mark, '''    if (!m_xDoc.is())
        return m_pending251 ? m_pending251->list(name) : PendingMeta251::List();
''' + mark)
    mark = '    assert((i_pAttrs == nullptr) ||'
    s.change(mark, '''    if (!m_xDoc.is()) {
        if (!i_pAttrs && std::all_of(i_rValue.begin(), i_rValue.end(), PendingMeta251::plain)) {
            if (!m_pending251) {
                if (!i_rValue.hasElements()) return false;
                m_pending251 = std::make_unique<PendingMeta251>();
            }
            return m_pending251->setList(name, i_rValue);
        }
        // Materialize before comparing or removing the prior sequence.
        ensureDocument251(rGuard);
    }
''' + mark)
    s.change('    m_xDoc = i_xDoc;', '    m_pending251.reset();\n    m_savedNS251 = {};\n    m_xDoc = i_xDoc;')
    s.change('    m_xDoc.clear();\n    m_xUserDefined.clear();',
             '    m_xDoc.clear();\n    m_savedNS251 = {};\n    m_pending251.reset();\n    m_xUserDefined.clear();')
    s.change('        m_xDoc.clear();\n        m_xUserDefined.clear();',
             '        m_xDoc.clear();\n        m_savedNS251 = {};\n        m_pending251.reset();\n        m_xUserDefined.clear();')
    marker = '    // NB: do not copy the modification listeners, only DOM'
    s.change(marker, '''    // A fresh clone has no listeners and starts unmodified. Keep
    // attributes requiring serialization and external property bags
    // on the ordinary deep-copy path.
    if (!m_xDoc.is() && !m_xUserDefined.is() && m_TemplateName.isEmpty()
        && m_TemplateURL.isEmpty() && !isValidDateTime(m_TemplateDate)
        && m_AutoloadURL.isEmpty() && !m_AutoloadSecs && m_DefaultTarget.isEmpty()) {
        pNew->m_savedNS251 = m_savedNS251;
        if (m_pending251)
            pNew->m_pending251 = std::make_unique<PendingMeta251>(*m_pending251);
        return css::uno::Reference<css::util::XCloneable>(pNew);
    }

''' + marker)
    # Convert the property bag and the three groups of linked attributes
    # once, in the original order, before choosing the output representation.
    s.change('    void updateUserDefinedAndAttributes(std::unique_lock<std::mutex>& rGuard);',
             '''    MetaExtras251 extras251() const;
    void updateUserDefinedAndAttributes(std::unique_lock<std::mutex>&, const MetaExtras251&);''')
    s.change('std::vector<std::pair<OUString, OUString> >* i_pAttrs',
             'const std::vector<std::pair<OUString, OUString> >* i_pAttrs', 2)
    s.change('return std::make_pair(comphelper::containerToSequence(values), attrs);',
             'return std::make_pair(comphelper::containerToSequence(values), std::move(attrs));')
    update = s.section('void SfxDocumentMetaData::updateUserDefinedAndAttributes(', 'css::uno::Reference<css::xml::dom::XDocument>\nSfxDocumentMetaData::createDOM()')
    links = Source(update[update.index('    // update elements with attributes'):update.rindex('}')])
    for index, tag in enumerate(('template', 'auto-reload', 'hyperlink-behaviour')):
        call = 'updateElement(g, u"meta:'+tag+'"_ustr'
        links.change(call+', &attributes);\n    } else {\n        '+call+');',
                     f'result.links[{index}].second.swap(attributes);')
    links.change('    attributes.clear();\n', '', 3)
    s.change(update, '''MetaExtras251 SfxDocumentMetaData::extras251() const
{
    MetaExtras251 result;
    if (m_xUserDefined.is()) {
        const css::uno::Reference<css::beans::XPropertySet> props(
            m_xUserDefined, css::uno::UNO_QUERY_THROW);
        result.user = propsToStrings(props);
    }
''' + links.text + '''    return result;
}

void SfxDocumentMetaData::updateUserDefinedAndAttributes(
    std::unique_lock<std::mutex>& g, const MetaExtras251& data)
{
    ensureDocument251(g);
    if (m_xUserDefined.is())
        setMetaList(g, u"meta:user-defined"_ustr, data.user.first, &data.user.second);
    for (const auto& [name, attributes] : data.links)
        updateElement(g, name, attributes.empty() ? nullptr : &attributes);
}

''')
    s.change('        updateUserDefinedAndAttributes(g);', '        updateUserDefinedAndAttributes(g, extras251());')
    stats = '    ::std::vector<css::beans::NamedValue> stats;'
    s.change(stats, '''    if (!m_xDoc.is() && (!m_pending251 || m_pending251->statistics.empty()))
        return {};
''' + stats)
    s.change('#include <comphelper/compbase.hxx>', '''#include <comphelper/compbase.hxx>
#include <comphelper/attributelist.hxx>
#include <rtl/ref.hxx>
#include <com/sun/star/xml/sax/XDocumentHandler.hpp>
#include <com/sun/star/beans/StringPair.hpp>''')
    s.change('''        g.unlock();
        std::unique_lock g2(pNew->m_aMutex);
        pNew->init(g2, xDoc);''', '''        auto namespaces = m_savedNS251;
        g.unlock();
        std::unique_lock g2(pNew->m_aMutex);
        pNew->init(g2, xDoc);
        pNew->m_savedNS251 = std::move(namespaces);''')
    mark = 'void SAL_CALL SfxDocumentMetaData::serialize('
    s.change(mark, Path(__file__).with_name('metadata-stream251.inc').read_text()+'\n'+mark)
    s.change('''    checkInit(g);
    updateUserDefinedAndAttributes(g);''', '''    checkInit(g);
    const auto extras = extras251();
    if (stream251(i_xHandler, i_rNamespaces, extras))
        return;
    updateUserDefinedAndAttributes(g, extras);''')
    s.change('    xSAXable->serialize(i_xHandler, i_rNamespaces);', '''    if (m_savedNS251.hasElements()) {
        xSAXable->serialize(i_xHandler, comphelper::concatSequences(m_savedNS251, i_rNamespaces));
        m_savedNS251 = {};
    } else {
        xSAXable->serialize(i_xHandler, i_rNamespaces);
    }''')
    if s.text.count('updateElement(') != 5:
        raise ValueError('review new metadata element writers before deferral')
    return s.text


def paths(text):
    s = Source(text)
    s.change('#include <unordered_map>', '#include <algorithm>\n#include <array>\n#include <string_view>\n#include <vector>')
    table = s.section('constexpr FixedVariable aFixedVarTable', 'struct PredefinedPathVariables')
    names = re.findall(r'u"\$\(([a-z]+)\)"_ustr', table)
    if len(set(names)) != 20 or len(names) != 20:
        raise ValueError('fixed path vocabulary changed')
    s.change(table, table + '''// Substitution ignores ASCII case. Direct property requests remain exact.
static PreDefVariable lookup251(std::u16string_view name, bool fold, bool bare = false)
{
    for (int i = 0; i < PREDEFVAR_COUNT; ++i)
    {
        const auto& key = aFixedVarTable[i].pVarName;
        auto view = std::u16string_view(key);
        if (bare)
            view = view.substr(2, view.size() - 3);
        if (view.size() == name.size() && (fold ? key.equalsIgnoreAsciiCase(name) : view == name))
            return PreDefVariable(i);
    }
    return PREDEFVAR_COUNT;
}

''')
    s.change(s.section('    OUString   m_FixedVarNames[', '};'), '')
    s.change(s.section('    typedef std::unordered_map<', '    PredefinedPathVariables      m_aPreDefVars;'), '')
    s.change(s.section('    std::vector<ReSubstFixedVarOrder>', '};'), '''    std::array<ReSubstFixedVarOrder, PREDEFVAR_COUNT - 2> m_aReSubstFixedVarOrder;
    unsigned char m_reverseCount251 = 0;
    bool m_pathReady251 = false;
    const OUString& value251(PreDefVariable index);
''')
    s.change(s.section('    // Init the predefined/fixed variable', '\n}'), '''    // Snapshot original lengths before transient work paths can change.
    // Do not accumulate duplicate rows when initialize() runs again.
    size_t next = 0;
    for (int i = 0; i < PREDEFVAR_COUNT; ++i)
        if (i != PREDEFVAR_WORKDIRURL && i != PREDEFVAR_PATH)
            m_aReSubstFixedVarOrder[next++] = {
                m_aPreDefVars.m_FixedVar[i].getLength(), PreDefVariable(i) };
    m_reverseCount251 = 0;''')
    mark = '    // Get transient predefined path variable $(work) value before starting resubstitution'
    s.change(mark, '''    if (!m_reverseCount251)
    {
        std::sort(m_aReSubstFixedVarOrder.begin(), m_aReSubstFixedVarOrder.end());
        // Preserve the winner selected by the full sort for equal lengths.
        // Only immutable entries with identical boundary rules can shadow
        // later aliases. The work directory can change between requests.
        for (const auto row : m_aReSubstFixedVarOrder)
        {
            const auto id = row.eVariable;
            bool duplicate = false;
            if (id != PREDEFVAR_WORK)
            {
                for (unsigned j = m_reverseCount251; j > 0; --j)
                {
                    const auto& prior = m_aReSubstFixedVarOrder[j - 1];
                    if (prior.nVarValueLength != row.nVarValueLength)
                        break;
                    const auto other = prior.eVariable;
                    if (other != PREDEFVAR_WORK
                        && aFixedVarTable[id].bAbsPath == aFixedVarTable[other].bAbsPath
                        && m_aPreDefVars.m_FixedVar[id] == m_aPreDefVars.m_FixedVar[other])
                    {
                        duplicate = true;
                        break;
                    }
                }
            }
            if (!duplicate)
                m_aReSubstFixedVarOrder[m_reverseCount251++] = row;
        }
    }

''' + mark)
    s.change('''        for (auto const & i: m_aReSubstFixedVarOrder)
        {
            OUString aValue =''', '''        for (unsigned j = 0; j < m_reverseCount251; ++j)
        {
            const auto& i = m_aReSubstFixedVarOrder[j];
            const OUString& aValue =''')
    # The recursion limit is fixed. Save the original depth before the
    # upstream cycle check can change it to signal termination.
    s.change('    sal_Int32   nPosition = aWorkText.indexOf( "$(" );\n', '')
    s.change('    OUString   aWorkText = rText;', '''    sal_Int32 nPosition = rText.indexOf( "$(" );
    if (nPosition == -1)
        return rText;
    OUString   aWorkText = rText;''')
    s.change('''    // Use vector with strings to detect endless recursions!
    std::vector< OUString > aEndlessRecursiveDetector;''', '''    std::array<OUString, nMaxRecursiveDepth> aEndlessRecursiveDetector;''')
    s.change('const sal_uInt32 nCount = aEndlessRecursiveDetector.size();',
             'const sal_uInt32 nCount = nDepth;')
    s.change('aEndlessRecursiveDetector.push_back( aWorkText );',
             'aEndlessRecursiveDetector[nCount] = aWorkText;')
    s.change('m_aPreDefVars.m_FixedVarNames[i.eVariable]', 'aFixedVarTable[i.eVariable].pVarName')
    s.change('static OUString GetPathVariableValue();', 'static OUString GetPathVariableValue(const OUString& aPathList);')
    s.change('m_aPreDefVars.m_FixedVar[ PREDEFVAR_PATH ] = GetPathVariableValue();',
             '''m_aPreDefVars.m_FixedVar[ PREDEFVAR_PATH ] = o3tl::getEnvironment(u"PATH"_ustr);
    m_pathReady251 = false;''')
    s.change('OUString SubstitutePathVariables::GetPathVariableValue()', 'OUString SubstitutePathVariables::GetPathVariableValue(const OUString& aPathList)')
    s.change('    OUString aPathList = o3tl::getEnvironment(u"PATH"_ustr);\n', '')
    mark = 'OUString SubstitutePathVariables::impl_substituteVariable('
    s.change(mark, '''// Keep the initialization-time PATH snapshot, converting only on demand.
const OUString& SubstitutePathVariables::value251(PreDefVariable index)
{
    auto& value = m_aPreDefVars.m_FixedVar[index];
    if (index == PREDEFVAR_PATH && !m_pathReady251)
    {
        value = GetPathVariableValue(value);
        m_pathReady251 = true;
    }
    return value;
}

''' + mark)
    s.change(s.section('            OUString aSubString ', '                // Determine variable value'), '''            const auto nIndex = lookup251(
                std::u16string_view(aWorkText).substr(nPosition, nLength), true);
            if (nIndex != PREDEFVAR_COUNT)
            {
''')
    s.change('aReplacement = m_aPreDefVars.m_FixedVar[ nIndex ];', 'aReplacement = value251(nIndex);')
    s.change(s.section('    OUString aVariable;\n\n    sal_Int32 nPos = rVariable', '\n    {\n        throw NoSuchElementException'), '''    const auto nIndex = lookup251(rVariable, false, rVariable.indexOf("$(") == -1);
    if (nIndex == PREDEFVAR_COUNT)''')
    s.change('''    PreDefVariable nIndex = pNTOIIter->second;
    return m_aPreDefVars.m_FixedVar[static_cast<sal_Int32>(nIndex)];''', '    return value251(nIndex);')
    return s.text


units = {'sfx2/source/doc/SfxDocumentMetaData.cxx': metadata,
         'framework/source/services/substitutepathvars.cxx': paths}


def apply(src, out):
    changes = {out / name: edit((src / name).read_text()) for name, edit in units.items()}
    for target, text in changes.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('w' if src == out else 'x') as stream:
            stream.write(text)
