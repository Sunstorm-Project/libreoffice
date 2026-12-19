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
    header.write_text(h)
    source.write_text(s)


if __name__ == '__main__':
    adapt(Path(sys.argv[1])/'cppuhelper/source')
