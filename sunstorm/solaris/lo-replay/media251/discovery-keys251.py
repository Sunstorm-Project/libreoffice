# SPDX-License-Identifier: MPL-2.0
"""Share installed type/filter key strings while reading indexed configuration."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
edit = runpy.run_path(str(here/'schema-parser251.py'))['edit']


def apply(root):
    edit(root, 'member-directory251.hxx',
         ('size_t lower(const Key& key)', 'template<class Query> size_t lower(const Query& key)'),
         ('[](const Item* entry,const Key& k)', '[](const Item* entry,const Query& k)'),
         ('bool matches(size_t i,const Key& key)', 'template<class Query> bool matches(size_t i,const Query& key)'),
         ('    iterator find(const Key& key) {', '''    template<class Query> const Item* existing251(const Query& key) const {
        size_t i = lower(key);
        return matches(i,key) ? rows[i] : nullptr;
    }
    iterator find(const Key& key) {'''))
    edit(root, 'nodemap.hxx',
         ('    bool empty() const', '''    // Read existing entries without ensuring a pending branch or detaching defaults.
    const value_type* existing251(std::u16string_view key) const {
        return maImpl.existing251(key);
    }
    bool empty() const'''))
    edit(root, 'groupnode.hxx',
         ('    void loadFont251();', '''    void loadFont251();
    NodeMap const* existing251() noexcept {
        if (pending251() || directory251().owner251) return nullptr;
        return &directory251();
    }'''))
    edit(root, 'setnode.hxx',
         ('    bool excludesPanelKey251', '''    NodeMap const* existing251() const noexcept {
        return keys251_ ? nullptr : &members_;
    }
    bool excludesPanelKey251'''))
    edit(root, 'registry-text251.hxx',
         ('#include <memory>', '#include <memory>\n#include <com/sun/star/uno/Sequence.hxx>'),
         ('    struct Names {', """    struct FlagLists { css::uno::Sequence<OUString> items[32]; };
    std::unique_ptr<FlagLists> flags;
    struct Names {"""),
         ('        if (!idle.names)', """        if (!idle.flags)
            idle.flags = std::move(text.flags);
        if (!idle.names)"""))
    anchor = 'static bool standardFields251('
    edit(root, 'xcuparser.cxx',
         (anchor, (here/'discovery-keys251.inc').read_text() + '\n' + anchor),
         ('''        else
            out[i] = parser.field251(prop->getStaticType(), xmlreader::Span(xml.data()+start, size),
                                     separator == ';');''', '''        else {
            // Only Type and PreferredFilter are references to the other registry.
            if (i == 0 && sharedKey251(*part.context->data, keys.getLength() == 4,
                                       xml.substr(start, size), out[i]))
                continue;
            if (i == 3 && keys.getLength() == 4) {
                out[i] = flagList251(parser, xml.substr(start, size));
                continue;
            }
            out[i] = parser.field251(prop->getStaticType(), xmlreader::Span(xml.data()+start, size),
                                     separator == ';');
        }'''))
    runpy.run_path(str(here/'url-fields251.py'))['apply'](root)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
