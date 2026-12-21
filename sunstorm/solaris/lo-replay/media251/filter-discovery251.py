# SPDX-License-Identifier: MPL-2.0
"""Keep the standard TypeDetection projection without retaining its property tree."""
from pathlib import Path
import sys


def apply(root):
    def edit(file, *changes):
        path = root / file
        text = path.read_text()
        for before, after in changes:
            if text.count(before) != 1:
                raise ValueError((file, before))
            text = text.replace(before, after)
        path.write_text(text)

    edit('groupnode.hxx',
         ('#include "recordsource251.hxx"', '''#include "recordsource251.hxx"
#include <com/sun/star/uno/Any.hxx>
#include <com/sun/star/uno/Sequence.hxx>'''),
         ('    bool loading;', '''    bool loading;
    css::uno::Sequence<css::uno::Any> standard = {};'''),
         ('    void loadFont251();', '''    void loadFont251();
    css::uno::Sequence<css::uno::Any> discovery251(
        css::uno::Sequence<OUString> const& names);'''),
         ('    void loadRecord251();', '''    void loadRecord251(
        css::uno::Sequence<OUString> const* names = nullptr);'''))
    edit('propertynode.hxx',
         ('    css::uno::Any const & getValue(Components & components);',
          '''    css::uno::Any const & getValue(Components & components);
    css::uno::Any const* localValue251() const {
        return hasDescriptor() ? nullptr : &value_;
    }'''))
    edit('access.cxx',
         ('    css::uno::Sequence< css::uno::Any > vals(aPropertyNames.getLength());',
          '''    // A pending transaction always needs getByNameFast's child semantics.
    if ((aPropertyNames.getLength() == 4 || aPropertyNames.getLength() == 6)
        && modifiedChildren_.empty()) {
        auto const& current = getNode();
        if (current->kind() == Node::KIND_GROUP) {
            auto values = static_cast<GroupNode*>(current.get())->discovery251(aPropertyNames);
            if (values.hasElements()) return values;
        }
    }
    css::uno::Sequence< css::uno::Any > vals(aPropertyNames.getLength());'''))
    edit('data.hxx',
         ('    RecordText251 recordText251;', '''    RecordText251 recordText251;
    struct DiscoveryStats251 {
        unsigned filters = 0, types = 0, reuse = 0, expanded = 0, direct = 0;
        ~DiscoveryStats251();
    } discovery251;'''))
    edit('xcuparser.cxx',
         ('void GroupNode::loadRecord251()',
          (Path(__file__).with_name('filter-discovery251.inc').read_text()
           + '\nvoid GroupNode::loadRecord251(css::uno::Sequence<OUString> const* names)')),
         ('        if (std::getenv("SST251_UI_TRACE"))\n            std::fprintf(stderr, "record251',
          '''        auto& stats = record.data->discovery251;
        if (names) {
            // Only copy immutable UNO values. Never keep a child or parser alive.
            css::uno::Sequence<css::uno::Any> values(names->getLength());
            auto* out = values.getArray();
            sal_Int32 i = 0;
            for (auto const& key : *names) {
                auto child = node->getMember(key);
                if (!child.is() || child->kind() != Node::KIND_PROPERTY) break;
                auto value = static_cast<PropertyNode*>(child.get())->localValue251();
                if (!value) break;
                out[i++] = *value;
            }
            if (i == names->getLength()) {
                record.standard = std::move(values);
                record.loading = false;
                if (i == 4) ++stats.filters;
                else ++stats.types;
                return;
            }
            // External, absent or non-plain properties require normal resolution
            // on the live node, including its provider, notifications and errors.
        }
        if (record.standard.hasElements()) ++stats.expanded;
        else ++stats.direct;
        if (std::getenv("SST251_UI_TRACE"))
            std::fprintf(stderr, "record251'''),
         ('    part->next.reset(new FilterPart251{sourceFile251, span, layer, {}});',
          '''    part->next.reset(new FilterPart251{sourceFile251, span, layer, {}});
    record->standard = css::uno::Sequence<css::uno::Any>();'''))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
