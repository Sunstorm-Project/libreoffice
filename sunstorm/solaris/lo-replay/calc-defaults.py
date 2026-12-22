# SPDX-License-Identifier: MPL-2.0
"""Defer creation of Calc's themed default table styles until first use."""
from pathlib import Path
import sys


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review Calc table styles near ' + old[:80])
    return text.replace(old, new)


pending = """
    // Capture the palette at the point of document initialization. Subsequent
    // imports and explicit theme changes still replace the defaults directly.
    struct PendingDefaults
    {
        ScDocument& mrDoc;
        model::ColorSet maColors;
    };
    mutable std::unique_ptr<PendingDefaults> mpPending;
    SAL_DLLPRIVATE void EnsureDefaults() const;
"""
methods = """
void ScTableStyles::DeferDefaults(ScDocument& rDoc, const model::ColorSet& rColors)
{
    assert(!HasTableStyle());
    mpPending = std::make_unique<PendingDefaults>(PendingDefaults{rDoc, rColors});
    if (mpBindings)
        mpBindings->Invalidate(SID_TABLE_STYLES);
}

void ScTableStyles::EnsureDefaults() const
{
    if (!mpPending)
        return;
    // Generation clears and then inserts into this collection. Detach the
    // request first, so those inserts cannot recursively trigger generation.
    auto request = std::move(mpPending);
    try
    {
        ScTableStyleGenerator::generateDefaultStyles(request->mrDoc, request->maColors);
    }
    catch (...)
    {
        // A retry clears partially generated defaults before inserting any.
        mpPending = std::move(request);
        throw;
    }
}
"""


def adapt(root):
    sc = root/'sc'
    inc = sc/'inc'
    src = sc/'source/core/data'
    header = (inc/'tablestyle.hxx').read_text()
    body = (src/'tablestyle.cxx').read_text()
    drawing = (src/'documen9.cxx').read_text()
    header = edit(header, '#include <memory>', '#include <memory>\n#include <docmodel/theme/ColorSet.hxx>')
    member = '    SfxBindings* mpBindings;'
    header = edit(header, member, member+'\n'+pending)
    ctor = '    ScTableStyles(SfxBindings* pBindings);'
    header = edit(header, ctor, ctor+'\n    SAL_DLLPRIVATE void DeferDefaults(ScDocument&, const model::ColorSet&);')
    header = edit(header, 'return !maTableStyles.empty();', 'return mpPending || !maTableStyles.empty();')
    body = edit(body, '#include <tablestyle.hxx>', '#include <tablestyle.hxx>\n#include <TableStyleGenerator.hxx>')
    add = 'void ScTableStyles::AddTableStyle(std::unique_ptr<ScTableStyle> pTableStyle)\n{'
    body = edit(body, add, methods.lstrip()+'\n'+add+'\n    EnsureDefaults();')
    clear = 'void ScTableStyles::ClearOOXMLDefaultStyles()\n{'
    body = edit(body, clear, clear+'\n    mpPending.reset();')
    for signature in ('GetTableStyle(const OUString& rName) const', 'generateJSON(tools::JsonWriter& rWriter) const'):
        start = 'ScTableStyles::'+signature+'\n{'
        body = edit(body, start, start+'\n    EnsureDefaults();')
    drawing = edit(drawing, 'ScTableStyleGenerator::generateDefaultStyles(*this, *pColorSet);',
                   'mpTableStyles->DeferDefaults(*this, *pColorSet);')
    drawing = edit(drawing, '#include <TableStyleGenerator.hxx>\n', '')
    drawing = edit(drawing, '// Generate default table styles from the document\'s theme colors.',
                   '// Keep the theme for the first use of default table styles.')
    # All anchors must match before changing the extracted source.
    for path, content in [(inc/'tablestyle.hxx', header), (src/'tablestyle.cxx', body),
                          (src/'documen9.cxx', drawing)]:
        path.write_text(content)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
