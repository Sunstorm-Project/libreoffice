# SPDX-License-Identifier: MPL-2.0
"""Use inline sibling slots and allocate extra template lists on first use."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
edit = runpy.run_path(str(here/'schema-parser251.py'))['edit']


def apply(root):
    slots = 'member-slots251.hxx'
    if (root/slots).exists():
        raise ValueError('unexpected prior inline registry slots')
    edit(root, 'member-directory251.hxx',
         ('#include "compact251.hxx"', '#include "compact251.hxx"\n#include "member-slots251.hxx"'),
         ('std::vector<Item*, Compact251<Item*>> rows;', 'MemberSlots251<Item> rows;'),
         ('Item* add(size_t i,const Item& value)', 'Item* add(size_t i,const Item& value,size_t hint=0)'),
         ('rows.insert(rows.begin()+i,p);', 'rows.insert(i,p,hint);'),
         ('''        rows.reserve(src.rows.size());
        for (auto* e : src.rows) add(rows.size(),*e);''',
          '        for (auto* e : src.rows) add(rows.size(),*e,src.rows.size());'),
         ('rows.erase(rows.begin()+it.index());', 'rows.erase(it.index());'),
         ('        if (rows.empty()) decltype(rows)().swap(rows);\n', ''))
    (root/slots).write_bytes((here/slots).read_bytes())
    edit(root, 'setnode.hxx',
         ('std::vector<OUString> & getAdditionalTemplateNames() { return additionalTemplateNames_;}',
          '''std::vector<OUString> & getAdditionalTemplateNames() {
        if (!additionalTemplateNames_)
            additionalTemplateNames_ = std::make_unique<std::vector<OUString>>();
        return *additionalTemplateNames_;
    }'''),
         ('std::vector<OUString> additionalTemplateNames_;',
          'std::unique_ptr<std::vector<OUString>> additionalTemplateNames_;'))
    edit(root, 'setnode.cxx',
         ('''        std::any_of(
            additionalTemplateNames_.begin(),
            additionalTemplateNames_.end(),
            [&templateName](OUString const & longName) { return Data::equalTemplateNames(templateName, longName); } );''',
          '''        (additionalTemplateNames_ && std::any_of(
            additionalTemplateNames_->begin(),
            additionalTemplateNames_->end(),
            [&templateName](OUString const & longName) { return Data::equalTemplateNames(templateName, longName); } ));'''),
         ('additionalTemplateNames_(other.additionalTemplateNames_)',
          '''additionalTemplateNames_(other.additionalTemplateNames_
        ? std::make_unique<std::vector<OUString>>(*other.additionalTemplateNames_) : nullptr)'''))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
