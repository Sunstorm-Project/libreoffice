# SPDX-License-Identifier: MPL-2.0
"""Share set defaults and avoid repeated schema probes within a registry layer."""
from pathlib import Path
import sys


def change(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(('review schema resolution', old))
    return text.replace(old, new)


def apply(root):
    files = {name: (root/name).read_text() for name in
             ('data.hxx', 'data.cxx', 'components.cxx', 'xcsparser.cxx', 'xcuparser.cxx')}
    h = change(files['data.hxx'], '    std::map<OUString,std::pair<OUString,int>> pending251;',
               '''private:
    std::map<OUString,std::pair<OUString,int>> pendingTrees251;
    mutable OUString checkedTemplate251;
public:
    auto const& pending251() const { return pendingTrees251; }
    auto& editPending251() {
        checkedTemplate251.clear();
        return pendingTrees251;
    }''')
    files['data.hxx'] = h
    for name, count in [('components.cxx', 10), ('xcsparser.cxx', 2)]:
        code = change(files[name], 'pending251.', 'pending251().', count)
        if name == 'components.cxx':
            for op, n in [('extract', 1), ('insert', 1), ('emplace', 3)]:
                code = change(code, 'pending251().'+op+'(', 'editPending251().'+op+'(', n)
        files[name] = code
    files['data.cxx'] = change(files['data.cxx'], """    auto colon = fullName.indexOf(':');
    if (colon > 0 && !pending251.empty()) {
        OUString component = name251(std::u16string_view(fullName).substr(0, colon));
        auto pending = pending251.find(component);
        if (pending != pending251.end() && pending->second.first.endsWith(".tree251"))
            const_cast<Data*>(this)->ensure251(&component);
    }
    return templates.findNode(layer, fullName);""", """    // Only remember absence of a deferred schema. Even consecutive
    // records must observe layer visibility and replacement of templates.
    if (!pending251().empty() && fullName != checkedTemplate251) {
        auto colon = fullName.indexOf(':');
        if (colon > 0) {
            OUString component = name251(std::u16string_view(fullName).substr(0, colon));
            auto pending = pending251().find(component);
            if (pending != pending251().end() && pending->second.first.endsWith(".tree251"))
                const_cast<Data*>(this)->ensure251(&component);
            else if (fullName.getLength() <= 128)
                checkedTemplate251 = fullName;
        }
    }
    return templates.findNode(layer, fullName);""")
    x = change(files['xcuparser.cxx'], '#include <cassert>', '#include <cassert>\n#include <optional>')
    x = change(x, '    OUString component(componentName_);', '    std::optional<OUString> component;')
    files['xcuparser.cxx'] = change(x, '''    OUString templateName(
        xmldata::parseTemplateReference(
            component, hasNodeType, nodeType, &set->getDefaultTemplateName()));
    if (!set->isValidTemplate(templateName)) {''', '''    OUString explicitTemplate251;
    if (hasNodeType)
        explicitTemplate251 = xmldata::parseTemplateReference(
            component ? *component : componentName_, true, nodeType, &set->getDefaultTemplateName());
    auto const& templateName = hasNodeType ? explicitTemplate251 : set->getDefaultTemplateName();
    if (hasNodeType && !set->isValidTemplate(templateName)) {''')
    for name, code in files.items():
        (root/name).write_text(code)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
