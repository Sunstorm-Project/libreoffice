# SPDX-License-Identifier: MPL-2.0
"""Decode URL registrations and individual type predicates using the validated type plan."""
from pathlib import Path
import runpy

edit = runpy.run_path(str(Path(__file__).with_name('schema-parser251.py')))['edit']


def apply(root):
    edit(root, 'access.cxx',
         ('if ((aPropertyNames.getLength() == 4 || aPropertyNames.getLength() == 6)',
          '''if (((aPropertyNames.getLength() == 1 && (aPropertyNames[0] == u"Extensions"
             || aPropertyNames[0] == u"ClipboardFormat")) || aPropertyNames.getLength() == 3 || aPropertyNames.getLength() == 4
         || aPropertyNames.getLength() == 6)'''))
    edit(root, 'data.hxx', ('direct = 0, indexed = 0;', 'direct = 0, indexed = 0, urls = 0, predicates = 0;'))
    file = root/'xcuparser.cxx'
    text = file.read_text()
    start = text.index('static bool standardFields251(')
    end = text.index('\n}', start)+2
    old = text[start:end]
    if old.count('out[i]') != 4:
        raise ValueError('review standard projection writes')
    new = old.replace('out[i]', 'slot')
    for a, b in (
        ('const& keys)', 'const& keys, css::uno::Sequence<css::uno::Any>* projection = nullptr, sal_Int32 first = 0, sal_Int32 count = 0)'),
        ('values(keys.getLength());', 'values(projection ? count : keys.getLength());'),
        ('        auto finalLayer = prop->getFinalized();',
         '''        // Validate all six boundaries, including the skipped values.
        if (projection && (i < first || i >= first + count)) continue;
        auto& slot = out[projection ? i-first : i];
        auto finalLayer = prop->getFinalized();'''),
        ('    record.standard = std::move(values);', '''    if (projection) {
        *projection = std::move(values);
        auto& stats = part.context->data->discovery251;
        if (count == 1) ++stats.predicates;
        else ++stats.urls;
        return true;
    }
    record.standard = std::move(values);''')):
        if new.count(a) != 1:
            raise ValueError(a)
        new = new.replace(a, b)
    edit(root, 'xcuparser.cxx',
         (old, new + '''
static css::uno::Sequence<css::uno::Any> projectType251(FilterRecord251& record, sal_Int32 first, sal_Int32 count)
{
    static const css::uno::Sequence<OUString> all{
        u"PreferredFilter"_ustr, u"DetectService"_ustr, u"URLPattern"_ustr,
        u"Extensions"_ustr, u"Preferred"_ustr, u"ClipboardFormat"_ustr};
    css::uno::Sequence<css::uno::Any> result;
    standardFields251(record, all, &result, first, count);
    return result;
}'''),
         ('Data::DiscoveryStats251::~DiscoveryStats251()\n{',
          '''static css::uno::Sequence<css::uno::Any> projectType251(FilterRecord251&, sal_Int32, sal_Int32);

Data::DiscoveryStats251::~DiscoveryStats251()
{
    if (predicates && (std::getenv("SST251_PHASE_MARKS") || std::getenv("SST251_UI_TRACE")))
        std::fprintf(stderr, "predicateFields251 %u\\n", predicates);
    if (urls && (std::getenv("SST251_PHASE_MARKS") || std::getenv("SST251_UI_TRACE")))
        std::fprintf(stderr, "urlFields251 %u\\n", urls);'''),
         ('    if (names.getLength() == 4) {', '''    if (names.getLength() == 3 || names.getLength() == 1) {
        if (!state251_.fields || templateName_ != u"org.openoffice.TypeDetection.Types:Type")
            return {};
        sal_Int32 first = 2;
        if (names.getLength() == 1) {
            if (names[0] == u"Extensions") first = 3;
            else if (names[0] == u"ClipboardFormat") first = 5;
            else return {};
        } else if (names[0] != u"URLPattern" || names[1] != u"Extensions"
                   || names[2] != u"Preferred") return {};
        if (state251_.loading)
            throw css::uno::RuntimeException(u"recursive registry record"_ustr);
        // This projection never replaces or admits a full discovery row.
        if (pending->standard.hasElements())
            return css::uno::Sequence<css::uno::Any>(pending->standard.getConstArray()+first, names.getLength());
        return projectType251(*pending, first, names.getLength());
    }
    if (names.getLength() == 4) {'''))
