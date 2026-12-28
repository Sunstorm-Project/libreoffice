# SPDX-License-Identifier: MPL-2.0
"""Keep the first weak child inline. Materialize transaction storage only on write."""
from pathlib import Path
import sys


def replace(text, before, after, n=1):
    if text.count(before)!=n:
        raise ValueError(('review configuration child access',before,n,text.count(before)))
    return text.replace(before,after)


storage = '''    // The parent lock protects both directories. Hold the key independently
    // of the weak child. Only child251 can acquire a reference to that child.
    struct WeakChildren251 {
        OUString name;
        ChildAccess* first = nullptr;
        std::unique_ptr<WeakChildMap> more;

        ChildAccess* find(OUString const& key) const {
            if (first && name == key)
                return first;
            if (!more)
                return nullptr;
            auto i = more->find(key);
            return i == more->end() ? nullptr : i->second;
        }

        void put(OUString const& key, ChildAccess* child) {
            if (!first || name == key) {
                name = key;
                first = child;
            } else {
                if (!more)
                    more = std::make_unique<WeakChildMap>();
                (*more)[key] = child;
            }
        }

        void erase(OUString const& key, ChildAccess* expected) {
            if (first && name == key) {
                if (expected && expected != first)
                    return;
                if (!more || more->empty()) {
                    name.clear();
                    first = nullptr;
                } else {
                    auto i = more->begin();
                    name = i->first;
                    first = i->second;
                    more->erase(i);
                }
            } else if (more) {
                auto i = more->find(key);
                if (i != more->end() && (!expected || expected == i->second))
                    more->erase(i);
            }
            if (more && more->empty())
                more.reset();
        }
    };
    WeakChildren251 cachedChildren_;
    std::unique_ptr<ModifiedChildren> modifiedChildren_;

    ModifiedChildren& editChildren251();
    ModifiedChildren::value_type const* change251(OUString const& key) const;'''


def apply(root):
    header, source = (root/f for f in ('access.hxx','access.cxx'))
    h, s = header.read_text(),source.read_text()
    h = replace(h,'''    ModifiedChildren modifiedChildren_;
    WeakChildMap cachedChildren_;''',storage)
    token = 'ModifiedChildren::iterator const & childIterator'
    h = replace(h,token,'ModifiedChildren::value_type const* childIterator')
    s = replace(s,token,'ModifiedChildren::value_type const* childIterator')
    # A dying weak child must not evict its replacement. Explicit unbind
    # still invalidates the name, including uncached transaction children.
    child = root/'childaccess.cxx'
    c = replace(child.read_text(),'        parent_->releaseChild(name_);',
                '        parent_->releaseChild(name_, this);')
    h = replace(h,'void releaseChild(OUString const & name);',
                'void releaseChild(OUString const & name, ChildAccess* expected = nullptr);')
    s = replace(s,'void Access::releaseChild(OUString const & name) {',
                'void Access::releaseChild(OUString const & name, ChildAccess* expected) {')
    s = replace(s,'    cachedChildren_.erase(name);',
                '    cachedChildren_.erase(name, expected);')
    s = replace(s,'cachedChildren_[name] = child.get();','cachedChildren_.put(name, child.get());')
    s = replace(s,'parent->cachedChildren_.find(name) == parent->cachedChildren_.end()',
                '!parent->cachedChildren_.find(name)')
    s = replace(s,'''    WeakChildMap::iterator i(cachedChildren_.find(name));
    if (i != cachedChildren_.end()) {
        rtl::Reference< ChildAccess > child;
        if (i->second->acquireCounting() > 1) {
            child.set(i->second); // must not throw
        }
        i->second->releaseNondeleting();''','''    if (auto cached = cachedChildren_.find(name)) {
        rtl::Reference< ChildAccess > child;
        if (cached->acquireCounting() > 1)
            child.set(cached);
        cached->releaseNondeleting();''')
    # No child iterator or directory is required to probe for a pending edit.
    s = replace(s,'modifiedChildren_[child->getNameInternal()]','editChildren251()[child->getNameInternal()]')
    s = replace(s,'parent->modifiedChildren_.emplace(', 'parent->editChildren251().emplace(')
    s = replace(s,'auto i = modifiedChildren_.find(name); i != modifiedChildren_.end()', 'auto i = change251(name)')
    s = replace(s,'''    auto i = modifiedChildren_.find(name);
    return i == modifiedChildren_.end() ? parent->contains251(name) : getModifiedChild(i).is();''',
                '''    auto i = change251(name);
    return i ? getModifiedChild(i).is() : parent->contains251(name);''')
    s = replace(s,'''    ModifiedChildren::iterator i(modifiedChildren_.find(name));
    return i == modifiedChildren_.end()
        ? getUnmodifiedChild(name) : getModifiedChild(i);''',
                '''    auto i = change251(name);
    return i ? getModifiedChild(i) : getUnmodifiedChild(name);''')
    s = replace(s,'modifiedChildren_.empty() || modifiedChildren_.find(key) == modifiedChildren_.end()',
                '!change251(key)')
    s = replace(s,'parent->modifiedChildren_.find(name) == parent->modifiedChildren_.end()', '!parent->change251(name)')
    for name in ('key','member.first','name'):
        s = replace(s,f'modifiedChildren_.find({name}) == modifiedChildren_.end()',f'!change251({name})')
    s = replace(s,'&& modifiedChildren_.empty()) {','&& (!modifiedChildren_ || modifiedChildren_->empty())) {')
    s = replace(s,'    if (members.count251() > modifiedChildren_.size()) return false;', '''    if (!modifiedChildren_) return members.count251() == 0;
    if (members.count251() > modifiedChildren_->size()) return false;''')
    # Iterators still refer to the original length-ordered map. Never
    # allocate it to enumerate a clean node or to deliver a notification.
    s = replace(s,'    for (auto i = modifiedChildren_.begin(); i != modifiedChildren_.end(); ++i)',
                '    if (modifiedChildren_) for (auto i = modifiedChildren_->begin(); i != modifiedChildren_->end(); ++i)',2)
    s = replace(s,'''    for (ModifiedChildren::iterator i(modifiedChildren_.begin());
         i != modifiedChildren_.end(); ++i)''',
                '''    if (modifiedChildren_) for (auto i = modifiedChildren_->begin();
         i != modifiedChildren_->end(); ++i)''',5)
    s = replace(s,'    while (!modifiedChildren_.empty()) {','''    if (!modifiedChildren_) return;
    while (!modifiedChildren_->empty()) {''')
    s = replace(s,'ModifiedChildren::iterator i(modifiedChildren_.begin());','auto i = modifiedChildren_->begin();')
    s = replace(s,'        modifiedChildren_.erase(i);\n    }','''        modifiedChildren_->erase(i);
    }
    modifiedChildren_.reset();''')
    s = replace(s,'getModifiedChild(i).is()) ++n;', 'getModifiedChild(&*i).is()) ++n;')
    s = replace(s,'getModifiedChild(i).is()) out[', 'getModifiedChild(&*i).is()) out[')
    s = replace(s,'child(getModifiedChild(i));','child(getModifiedChild(&*i));',6)
    if s.count('modifiedChildren_.')!=1 or s.count('cachedChildren_.')!=4 or s.count('getModifiedChild(i)')!=3:
        raise ValueError('unreviewed child directory consumer')
    # ChildAccess is only forward declared in access.hxx. Instantiate the
    # owning map in the translation unit with its complete definition.
    anchor = 'void Access::releaseChild('
    s = replace(s,anchor,'''Access::ModifiedChildren& Access::editChildren251() {
    if (!modifiedChildren_)
        modifiedChildren_ = std::make_unique<ModifiedChildren>();
    return *modifiedChildren_;
}

Access::ModifiedChildren::value_type const* Access::change251(OUString const& key) const {
    if (!modifiedChildren_)
        return nullptr;
    auto i = modifiedChildren_->find(key);
    return i == modifiedChildren_->end() ? nullptr : &*i;
}

''' + anchor)
    child.write_text(c)
    header.write_text(h)
    source.write_text(s)


if __name__=='__main__':
    apply(Path(sys.argv[1]))
