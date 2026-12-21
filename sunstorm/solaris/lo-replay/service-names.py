"""Reduce service discovery allocations without changing registration order."""
from pathlib import Path
import sys

names = '''        class Names {
            using Many = std::vector<OUString>;
            OUString first_;
            std::unique_ptr<Many> list_;

        public:
            using value_type = OUString;
            void push_back(OUString const& name) {
                if (list_) {
                    list_->push_back(name);
                } else if (first_.isEmpty() && !name.isEmpty()) {
                    first_ = name;
                } else {
                    // An empty legacy name must remain distinguishable from
                    // no registration. Publish only after both copies succeed.
                    auto expanded = std::make_unique<Many>();
                    expanded->reserve(2);
                    if (!first_.isEmpty())
                        expanded->push_back(first_);
                    expanded->push_back(name);
                    list_ = std::move(expanded);
                    first_.clear();
                }
            }
            bool empty() const noexcept { return !list_ && first_.isEmpty(); }
            std::size_t size() const noexcept {
                return list_ ? list_->size() : (first_.isEmpty() ? 0 : 1);
            }
            const OUString* begin() const noexcept {
                return list_ ? list_->data() : &first_;
            }
            const OUString* end() const noexcept {
                auto first = begin();
                return first + size();
            }
        };

'''


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


symbols = r'''            enum class Form : unsigned char { Explicit, Stem, Suffixed };
            static Form classify(std::u16string_view id, std::string_view symbol) {
                if (id.empty() || symbol.size() < id.size())
                    return Form::Explicit;
                auto tail = symbol.substr(id.size());
                if (!tail.empty() && tail != "_get_implementation")
                    return Form::Explicit;
                for (std::size_t i = 0; i < id.size(); ++i) {
                    auto c = id[i];
                    if (!c || c >= 128 || symbol[i] != (c == u'.' ? '_' : c))
                        return Form::Explicit;
                }
                return tail.empty() ? Form::Stem : Form::Suffixed;
            }
            Form form = Form::Explicit;
            bool hasConstructor() const {
                return form != Form::Explicit || !constructorName.isEmpty();
            }
            OString constructorBytes() const {
                if (form == Form::Explicit)
                    return constructorName;
                auto stem = OUStringToOString(name, RTL_TEXTENCODING_ASCII_US).replace('.', '_');
                if (form == Form::Suffixed)
                    stem += "_get_implementation";
                return stem;
            }
'''


def compact(h, s):
    h = replace(h, '#include <memory>', '#include <memory>\n#include <string_view>')
    h = replace(h, '            bool isSingleInstance;', symbols+'            bool isSingleInstance;')
    h = replace(h, 'constructorName(std::move(symbol)), isSingleInstance(single), status(STATUS_NEW)\n            {}',
                '''form(classify(name, symbol)), isSingleInstance(single), status(STATUS_NEW)
            {
                if (form == Form::Explicit)
                    constructorName = std::move(symbol);
            }''')
    h = replace(h, 'OStringToOUString(constructorName,', 'OStringToOUString(constructorBytes(),')
    s = replace(s, '!implementation->constructorName.isEmpty()', 'implementation->hasConstructor()')
    s = replace(s, 'implementation->constructorName, loaded', 'implementation->constructorBytes(), loaded')
    s = replace(s, '!rEntry.second->constructorName.isEmpty()', 'rEntry.second->hasConstructor()')
    s = replace(s, 'rEntry.second->constructorName.isEmpty()', '!rEntry.second->hasConstructor()')
    if 'constructorName' in s:
        raise ValueError('review direct constructor symbol use')
    return h, s


providers = '''        class Providers {
            using Entry = std::shared_ptr<Implementation>;
            using Many = boost::container::vector<Entry>;
            Entry first_;
            std::unique_ptr<Many> many_;
        public:
            Providers() = default;
            Providers(Providers const& other): first_(other.first_) {
                if (other.many_)
                    many_ = std::make_unique<Many>(*other.many_);
            }
            Providers& operator=(Providers other) noexcept {
                first_.swap(other.first_);
                many_.swap(other.many_);
                return *this;
            }
            std::size_t size() const noexcept {
                return many_ ? many_->size() : (first_ ? 1 : 0);
            }
            bool empty() const noexcept { return size() == 0; }
            Entry const* begin() const noexcept {
                return many_ ? many_->data() : &first_;
            }
            Entry const* end() const noexcept { return begin() + size(); }
            Entry const& operator[](std::size_t i) const noexcept { return begin()[i]; }
            void append(Entry const* start, Entry const* finish) {
                if (start == finish)
                    return;
                if (many_) {
                    many_->insert(many_->end(), start, finish);
                } else if (!first_ && finish - start == 1) {
                    first_ = *start;
                } else {
                    auto entries = std::make_unique<Many>();
                    entries->reserve(size() + (finish - start));
                    if (first_)
                        entries->push_back(first_);
                    entries->insert(entries->end(), start, finish);
                    many_ = std::move(entries);
                    first_.reset();
                }
            }
            void push_back(Entry const& item) {
                assert(item);
                append(&item, &item + 1);
            }
            void erase(Entry const* pos) {
                if (!many_) {
                    first_.reset();
                    return;
                }
                many_->erase(many_->begin() + (pos - begin()));
                if (many_->size() == 1) {
                    first_ = std::move(many_->front());
                    many_.reset();
                }
            }
        };

'''


def adapt(folder):
    header = folder/'servicemanager.hxx'
    source = folder/'servicemanager.cxx'
    h, s = header.read_text(), source.read_text()
    anchor = '        struct Implementation {'
    h = replace(h, anchor, names+anchor)
    for field in ('services', 'singletons'):
        h = replace(h, 'std::vector< OUString > '+field+';', 'Names '+field+';')
    h = replace(h, 'std::vector< OUString > * strings', 'Data::Names * strings')
    s = replace(s, 'std::vector< OUString > * strings', 'Data::Names * strings')
    s = replace(s, 'std::vector< OUString > const & elements',
                'cppuhelper::ServiceManager::Data::Names const & elements')
    anchor = '        typedef std::unordered_map< OUString, std::shared_ptr< Implementation > >'
    h = replace(h, anchor, providers+anchor)
    h = replace(h, 'boost::container::small_vector< std::shared_ptr< Implementation >, 2 >',
                'Providers')
    h = replace(h, '#include <boost/container/small_vector.hpp>',
                '#include <boost/container/vector.hpp>\n#include <cassert>')
    s = replace(s, 'impls.insert(impls.end(), rImpls.begin(), rImpls.end());',
                'impls.append(rImpls.begin(), rImpls.end());')
    s = replace(s, 'boost::container::small_vector< std::shared_ptr< Data::Implementation >, 2 > impls;',
                'Data::ImplementationMap::mapped_type impls;')
    # A name equal to the current implementation already has owned storage.
    # Keep the original decoder for every other case, including non-ASCII.
    start = s.index('OUString Parser::getNameAttribute() {')
    pre, body = s[:start], s[start:]
    repeated = '''    if (name == implementation_->name)
        name = implementation_->name;
'''
    if pre.count(repeated) != 2:
        raise ValueError('review service and singleton reuse')
    pre = pre.replace(repeated, '')
    body = replace(body, '        attrName = reader_.getAttributeValue(false).convertFromUtf8();',
                   '''        auto const bytes = reader_.getAttributeValue(false);
        auto const& id = implementation_->name;
        sal_Int32 i = 0;
        if (bytes.length == id.getLength()) {
            while (i < bytes.length && static_cast<unsigned char>(bytes.begin[i]) < 128
                   && bytes.begin[i] == id[i])
                ++i;
        }
        attrName = i > 0 && i == bytes.length ? id : bytes.convertFromUtf8();''')
    h, s = compact(h, pre + body)
    header.write_text(h)
    source.write_text(s)


if __name__ == '__main__':
    adapt(Path(sys.argv[1])/'cppuhelper/source')
