# SPDX-License-Identifier: MPL-2.0
"""Share set defaults and avoid repeated schema probes within a registry layer."""
from pathlib import Path
import sys


def change(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(('review schema resolution', old))
    return text.replace(old, new)


def parser_storage(files):
    # Both parsers consume a stack entry before pushing a sibling. References
    # to its Node point to a separately allocated object. No frame address
    # survives a push. Reserve common depths without imposing a depth limit.
    for parser, stack, counts, decl in (
            ('xcsparser', 'elements_', (8,1,6,1), 'typedef std::stack< Element > ElementStack;'),
            ('xcuparser', 'state_', (11,1,46,0), 'std::stack< State > state_;')):
        h, c = parser+'.hxx', parser+'.cxx'
        header = change(files[h], '#include <stack>', '#include <vector>')
        files[h] = change(header, decl, decl.replace('std::stack', 'std::vector'))
        s = files[c]
        methods = [('top()', 'back()'), ('pop()', 'pop_back()'),
                   ('push(', 'push_back('), ('emplace(', 'emplace_back(')]
        for (old, new), count in zip(methods, counts, strict=True):
            s = change(s, stack+'.'+old, stack+'.'+new, count)
        if parser == 'xcsparser':
            s = change(s, 'bIsParsingInfo_(false)\n{}',
                       'bIsParsingInfo_(false)\n{ elements_.reserve(8); }')
        else:
            s = change(s, '        recordModifications_)\n{}',
                       '        recordModifications_)\n{ state_.reserve(8); }')
        files[c] = s


def insertion_positions(files):
    # Keep a lower bound even on a miss. Equality and traversal of end()
    # use item and owner, never slot. The byte is a hint, never an iterator
    # across callbacks, and fits in the parser frame's trailing padding.
    h = files['member-directory251.hxx']
    h = change(h, '        iterator() = default;', '''        iterator() = default;
        unsigned char hint251() const noexcept {
            return slot < 255 ? static_cast<unsigned char>(slot) : 255;
        }''')
    h = change(h, '        return matches(i,key) ? iterator(this,i) : end();',
               '''        iterator result(this,i);
        if (!matches(i,key)) result.item = nullptr;
        return result;''')
    files['member-directory251.hxx'] = change(h, '''    Value& operator[](const Key& key) {
        size_t i = lower(key);''', '''    Value& operator[](const Key& key) { return at251(key,255); }
    Value& at251(const Key& key, unsigned char hint) {
        size_t i = hint;
        // A sibling insertion, removal, or transfer can change the rank.
        // Prove that this is still lower_bound before using it.
        if (i == 255 || i > rows.size()
            || (i && !Less{}(rows[i-1]->first,key))
            || (i < rows.size() && Less{}(rows[i]->first,key)))
            i = lower(key);''')
    h = change(files['nodemap.hxx'], '        Cursor251() = default;', '''        Cursor251() = default;
        unsigned char hint251() const noexcept { return pos.hint251(); }''')
    files['nodemap.hxx'] = change(h, '    rtl::Reference<Node> &operator[](const OUString &aStr) { clearCache(); auto& ref = maImpl[aStr]; own251(ref); return ref; }',
        '''    rtl::Reference<Node>& at251(const OUString& name, unsigned char hint) {
        clearCache();
        auto& ref = maImpl.at251(name,hint);
        own251(ref);
        return ref;
    }
    rtl::Reference<Node>& operator[](const OUString& name) { return at251(name,255); }''')
    h = change(files['xcuparser.hxx'], '        bool pop;', '''        bool pop;
        unsigned char rank251 = 255;''')
    files['xcuparser.hxx'] = change(h, '''            rtl::Reference< Node > const & theNode, OUString const & theName)
        { return State(theNode, theName); }''', '''            rtl::Reference< Node > const & theNode, OUString const & theName,
            unsigned char hint = 255)
        {
            State state(theNode, theName);
            state.rank251 = hint;
            return state;
        }''')
    s = change(files['xcuparser.cxx'], 'State::Insert(group, name)', 'State::Insert(group, name, i.hint251())')
    s = change(s, 'State::Insert(member, name)', 'State::Insert(member, name, i.hint251())', 2)
    files['xcuparser.cxx'] = change(s, '''    bool pop = state_.top().pop;
    rtl::Reference< Node > insert;
    OUString name;
    if (state_.top().insert) {
        insert = state_.top().node;
        assert(insert.is());
        name = state_.top().name;
    }
    state_.pop();
    if (insert.is()) {
        assert(!state_.empty() && state_.top().node.is());
        state_.top().node->getMembers()[name] = std::move(insert);
    }
    if (pop && !path_.empty()) {
''', '''    State frame(std::move(state_.top()));
    state_.pop();
    if (frame.insert) {
        assert(frame.node.is() && !state_.empty() && state_.top().node.is());
        state_.top().node->getMembers().at251(frame.name, frame.rank251) = std::move(frame.node);
    }
    if (frame.pop && !path_.empty()) {
''')


def sibling_templates(files):
    # A successful mapped row consumes the entire body, with no child
    # parser, schema change or layer change between it and the next row.
    # Keep one reference per parser, never one per directory or stack slot.
    files['xcuparser.hxx'] = change(files['xcuparser.hxx'], '    rtl::Reference<Node> source251_, seed251_;',
        '''    rtl::Reference<Node> source251_, seed251_;
    SetNode* siblingSet251_ = nullptr;
    rtl::Reference<Node> siblingTemplate251_;''')
    x = change(files['xcuparser.cxx'], '''    rtl::Reference< Node > tmpl(
        data_.getTemplate(valueParser_.getLayer(), templateName));''',
        '''    // Only adjacent implicit records in this exact set share a lookup.
    // Consume the reference now. An ignored, live or explicit row ends the run.
    bool const mapped251 = size251 && !hasNodeType && !trackPath_;
    rtl::Reference<Node> tmpl;
    if (mapped251 && siblingSet251_ == set)
        tmpl = std::move(siblingTemplate251_);
    else {
        siblingTemplate251_.clear();
        tmpl = data_.getTemplate(valueParser_.getLayer(), templateName);
    }
    siblingSet251_ = nullptr;''')
    x = change(x, '''                                    op, finalizedLayer, mandatoryLayer))
        return;''', '''                                    op, finalizedLayer, mandatoryLayer)) {
        if (mapped251) {
            siblingSet251_ = set;
            siblingTemplate251_ = std::move(tmpl);
        }
        return;
    }''')
    files['xcuparser.cxx'] = change(x, '    if (frame.insert) {', '''    if (siblingSet251_ && frame.node.get() == siblingSet251_) {
        siblingSet251_ = nullptr;
        siblingTemplate251_.clear();
    }
    if (frame.insert) {''')


def directories(files):
    # Each directory has unique keys. Stop at equality, including on
    # borrowed leaf names. Unrelated comparators retain lower_bound.
    files['config_map.hxx'] = change(files['config_map.hxx'], '''        if (a.size() == b.size())
            return a < b;
        else
            return a.size() < b.size();''', '''        return compare251(a,b) < 0;
    }
    static int compare251(std::u16string_view a, std::u16string_view b)
    {
        if (a.size() == b.size()) return a.compare(b);
        return a.size() < b.size() ? -1 : 1;''')
    h = files['member-directory251.hxx']
    h = change(h, '    template<class Query> size_t lower(const Query& key) const {', '''    struct Position { size_t slot; bool found; };
    template<class Query> Position locate(const Query& key) const {
        if constexpr (requires { Less::compare251(rows[0]->first,key); }) {
            size_t first = 0, last = rows.size();
            while (first < last) {
                const auto mid = first + (last-first)/2;
                const auto order = Less::compare251(rows[mid]->first,key);
                if (!order) return {mid,true};
                if (order < 0) first = mid+1;
                else last = mid;
            }
            return {first,false};
        } else {
            const auto i = lower(key);
            return {i,matches(i,key)};
        }
    }
    template<class Query> size_t lower(const Query& key) const {''')
    h = change(h, 'owner->lower(item->first)', 'owner->locate(item->first).slot')
    h = change(h, '''        size_t i = lower(key);
        return matches(i,key) ? rows[i] : nullptr;''', '''        auto [i,found] = locate(key);
        return found ? rows[i] : nullptr;''')
    h = change(h, '''        size_t i = lower(key);
        iterator result(this,i);
        if (!matches(i,key)) result.item = nullptr;''', '''        auto [i,found] = locate(key);
        iterator result(this,i);
        if (!found) result.item = nullptr;''')
    h = change(h, '''        size_t i = lower(value.first);
        bool added = !matches(i,value.first);''', '''        auto [i,found] = locate(value.first);
        bool added = !found;''')
    files['member-directory251.hxx'] = change(h, '''            i = lower(key);
        return (matches(i,key) ? rows[i] : add(i,Item(key,Value{})))->second;''', '''        {
            auto [slot,found] = locate(key);
            return (found ? rows[slot] : add(slot,Item(key,Value{})))->second;
        }
        return (matches(i,key) ? rows[i] : add(i,Item(key,Value{})))->second;''')
    # The map already caches a stable entry. Resolve deferred branches
    # before consulting it. Never retain a borrowed view or cache a miss.
    files['nodemap.hxx'] = change(files['nodemap.hxx'],
        '    mutable NodeMapImpl::value_type* maCache;', '''    NodeMapImpl::value_type* cached251(std::u16string_view name) const;
    mutable NodeMapImpl::value_type* maCache;''')
    files['nodemap.cxx'] = change(files['nodemap.cxx'], '''    if (!maCache || maCache->first != name)
    {
        auto it = maImpl.find(name);
        maCache = it == maImpl.end() ? nullptr : &*it;
    }
    if (!maCache) return {};
    auto& ref = maCache->second;''', '''    auto entry = cached251(name);
    if (!entry) return {};
    auto& ref = entry->second;''')
    files['nodemap.cxx'] = change(files['nodemap.cxx'], 'void NodeMap::cloneInto', '''NodeMap::value_type* NodeMap::cached251(std::u16string_view name) const
{
    if (!maCache || std::u16string_view(maCache->first) != name) {
        auto it = maImpl.find(name);
        maCache = it == maImpl.end() ? nullptr : &*it;
    }
    return maCache;
}

void NodeMap::cloneInto''')
    files['node.cxx'] = change(files['node.cxx'], '''    auto i = members.maImpl.find(name);
    if (i == members.maImpl.end()) return {};''', '''    auto i = members.cached251(name);
    if (!i) return {};''')


def apply(root):
    files = {name: (root/name).read_text() for name in
             ('data.hxx', 'data.cxx', 'components.cxx', 'xcsparser.cxx', 'xcuparser.cxx',
              'xcsparser.hxx', 'xcuparser.hxx', 'nodemap.hxx', 'member-directory251.hxx',
              'config_map.hxx', 'node.cxx', 'nodemap.cxx')}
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
    insertion_positions(files)
    directories(files)
    parser_storage(files)
    sibling_templates(files)
    for name, code in files.items():
        (root/name).write_text(code)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
