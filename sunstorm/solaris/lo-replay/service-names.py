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
    h = replace(h, 'small_vector< std::shared_ptr< Implementation >, 2 >',
                'small_vector< std::shared_ptr< Implementation >, 1 >')
    s = replace(s, 'boost::container::small_vector< std::shared_ptr< Data::Implementation >, 2 > impls;',
                'Data::ImplementationMap::mapped_type impls;')
    h, s = compact(h, s)
    header.write_text(h)
    source.write_text(s)


if __name__ == '__main__':
    adapt(Path(sys.argv[1])/'cppuhelper/source')
