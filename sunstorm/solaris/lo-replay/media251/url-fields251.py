# SPDX-License-Identifier: MPL-2.0
"""Decode the three URL registration fields using the validated type plan."""
from pathlib import Path
import runpy

edit = runpy.run_path(str(Path(__file__).with_name('schema-parser251.py')))['edit']


def apply(root):
    edit(root, 'access.cxx',
         ('if ((aPropertyNames.getLength() == 4 || aPropertyNames.getLength() == 6)',
          '''if ((aPropertyNames.getLength() == 3 || aPropertyNames.getLength() == 4
         || aPropertyNames.getLength() == 6)'''))
    edit(root, 'data.hxx', ('direct = 0, indexed = 0;', 'direct = 0, indexed = 0, urls = 0;'))
    file = root/'xcuparser.cxx'
    text = file.read_text()
    start = text.index('static bool standardFields251(')
    end = text.index('\n}', start)+2
    old = text[start:end]
    if old.count('out[i]') != 4:
        raise ValueError('review standard projection writes')
    new = old.replace('out[i]', 'slot')
    for a, b in (
        ('const& keys)', 'const& keys, css::uno::Sequence<css::uno::Any>* urls = nullptr)'),
        ('values(keys.getLength());', 'values(urls ? 3 : keys.getLength());'),
        ('        auto finalLayer = prop->getFinalized();',
         '''        // Validate all six boundaries, including the skipped values.
        if (urls && (i < 2 || i > 4)) continue;
        auto& slot = out[urls ? i-2 : i];
        auto finalLayer = prop->getFinalized();'''),
        ('    record.standard = std::move(values);', '''    if (urls) {
        *urls = std::move(values);
        ++part.context->data->discovery251.urls;
        return true;
    }
    record.standard = std::move(values);''')):
        if new.count(a) != 1:
            raise ValueError(a)
        new = new.replace(a, b)
    edit(root, 'xcuparser.cxx',
         (old, new + '''
static css::uno::Sequence<css::uno::Any> urlFields251(FilterRecord251& record)
{
    static const css::uno::Sequence<OUString> all{
        u"PreferredFilter"_ustr, u"DetectService"_ustr, u"URLPattern"_ustr,
        u"Extensions"_ustr, u"Preferred"_ustr, u"ClipboardFormat"_ustr};
    css::uno::Sequence<css::uno::Any> result;
    standardFields251(record, all, &result);
    return result;
}'''),
         ('Data::DiscoveryStats251::~DiscoveryStats251()\n{',
          '''static css::uno::Sequence<css::uno::Any> urlFields251(FilterRecord251&);

Data::DiscoveryStats251::~DiscoveryStats251()
{
    if (urls && (std::getenv("SST251_PHASE_MARKS") || std::getenv("SST251_UI_TRACE")))
        std::fprintf(stderr, "urlFields251 %u\\n", urls);'''),
         ('    if (names.getLength() == 4) {', '''    if (names.getLength() == 3) {
        if (!state251_.fields || templateName_ != u"org.openoffice.TypeDetection.Types:Type"
            || names[0] != u"URLPattern" || names[1] != u"Extensions"
            || names[2] != u"Preferred") return {};
        if (state251_.loading)
            throw css::uno::RuntimeException(u"recursive registry record"_ustr);
        // This projection never replaces or admits a full discovery row.
        if (pending->standard.hasElements())
            return css::uno::Sequence<css::uno::Any>(pending->standard.getConstArray()+2, 3);
        return urlFields251(*pending);
    }
    if (names.getLength() == 4) {'''))
