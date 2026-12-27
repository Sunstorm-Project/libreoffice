# SPDX-License-Identifier: MPL-2.0
"""Compare registration and access on identical decoded registry input."""
from pathlib import Path
from statistics import median
import subprocess
import tempfile

body = r'''
#include <ctime>
int main(){
    using D = cppuhelper::ServiceManager::Data;
    using C = D::Catalog251;
    struct Input {char kind; OUString id; std::string symbol; bool single; unsigned origin;};
    std::vector<Input> input;
    std::string kind, name, symbol, single;
    while(std::getline(std::cin,kind)){
        assert(std::getline(std::cin,name) && std::getline(std::cin,symbol) && std::getline(std::cin,single));
        std::string component;
        assert(std::getline(std::cin,component));
        input.push_back({kind[0],OUString(name.data(),name.size(),0),symbol,single=="true",
                         static_cast<unsigned>(std::stoul(component))});
    }
    assert(input.size()==1963);
    for(int r=0; r<100; ++r){
        D data;
        auto begin=std::clock();
        auto& cat=*(data.catalog251=std::make_shared<C>());
        for (auto const& row:input) {
            if(row.kind=='N'){
                if(!cat.insert(row.id,row.origin,row.symbol,row.single)) return 1;
            } else cat.append(row.id,row.kind=='T'?C::Singleton:C::Service);
        }
        // ORDER_REGISTRATIONS
        auto indexed=std::clock();
        assert(cat.rows.size()==871 && data.namedImplementations.empty());
        cat.singletons(data);
        auto init=std::clock();
        auto first=cat.opened;
        auto initialNodes=data.namedImplementations.size();
        assert(first==29);
        // ENUMERATE_NAMES
        auto listed=std::clock();
        assert(cat.opened==first);
        auto probe=[&](){
            for(unsigned n=0; n<100; ++n) {
                auto const& row=input[(n*89)%input.size()];
                if(row.kind!='T') assert(cat.first(data,row.id));
            }
        };
        probe();
        auto opened=std::clock();
        auto count=cat.opened;
        assert(count>first && count<cat.rows.size());
        for(int j=0;j<10;++j)probe();
        auto repeat=std::clock();
        assert(count==cat.opened);
        OUString absent(u"absent.service");
        for(int j=0;j<1000;++j) assert(!cat.first(data,absent));
        auto miss=std::clock();
        assert(count==cat.opened);
        size_t aliases=0,units=0;
        for(auto const& entry:cat.active) for(auto const& alias:entry->services){
            ++aliases;
            if(alias!=entry->name) units+=alias.size();
        }
        const auto finalNodes=data.namedImplementations.size();
        auto providers=[&](){
            size_t total=0;
            for(unsigned n=0;n<100;++n) {
                auto const& row=input[(n*89)%input.size()];
                if(row.kind!='S') continue;
                D::Providers entries;
                cat.enumerate(data,row.id,entries);
                assert(entries.size());
                for(size_t i=0;i<entries.size();++i){
                    auto const& list=entries[i]->services;
                    assert(std::find(list.begin(),list.end(),row.id)!=list.end());
                    total+=list.size();
                }
            }
            return total;
        };
        auto startProviders=std::clock();
        auto advertised=providers();
        auto firstProviders=std::clock();
        auto populated=cat.opened;
        assert(advertised && providers()==advertised && cat.opened==populated);
        auto repeatProviders=std::clock();
        std::cout<<aliases<<" "<<units<<" "<<count<<" "<<initialNodes<<" "<<finalNodes
                 <<" "<<advertised<<" "<<populated<<" "<<indexed-begin<<" "<<init-indexed
                 <<" "<<listed-init<<" "<<opened-listed<<" "<<repeat-opened<<" "<<miss-repeat
                 <<" "<<firstProviders-startProviders<<" "<<repeatProviders-firstProviders
                 <<" "<<CLOCKS_PER_SEC<<'\n';
    }
}
'''


def compare(program, source, original, records, components):
    # The correctness test forces every identifier into the same bucket.
    # Use the normal length-seeded RTL hash for this cost fixture.
    prefix = program[:program.index('int main(){')].replace(
        'int hashCode() const { return 0; }',
        'unsigned hashCode() const { unsigned h=size(); for(auto c:*this) h=37*h+c; return h; }')
    if prefix.count(source) != 1 or '37*h+c' not in prefix:
        raise ValueError('review catalog cost fixture')
    # Preserve the real component boundaries for both catalog implementations.
    data = ''.join('\n'.join((*row, str(components[row[1]] if row[0]=='N' else 0)))+'\n'
                   for row in records)
    with tempfile.TemporaryDirectory() as tmp:
        cases = {}
        for name, code in [('control',original), ('bank',source)]:
            path = Path(tmp)/name
            # The prior catalog reverses its chains at the end of registration.
            order = 'cat.order(true);' if 'void order(bool forward)' in code else ''
            test = body.replace('// ORDER_REGISTRATIONS', order)
            if all('Index keys(Data const& data, OUString* emit)' in c
                   for c in (source, original)):
                test = test.replace('// ENUMERATE_NAMES', '''
        std::vector<OUString> names(cat.keys(data,nullptr));
        assert(!names.empty() && cat.keys(data,names.data())==names.size());''')
            subprocess.run(['c++','-std=c++20','-Os','-x','c++','-','-o',path],
                           text=True, input=prefix.replace(source,code)+test, check=True)
            cases[path] = []
        counts = set()
        nodes = {path:set() for path in cases}
        for n in range(10):
            for path in list(cases)[::1 if n%2==0 else -1]:
                lines = subprocess.check_output([path], text=True, input=data).splitlines()
                if len(lines)!=100:
                    raise ValueError('incomplete runs')
                for line in lines:
                    aliases, units, count, initial, final, advertised, populated, *ticks, scale = map(int, line.split())
                    nodes[path].add((initial,final,aliases,units))
                    counts.add((count,advertised,populated))
                    cases[path].append([v*1000000/scale for v in ticks])
        if len(counts)!=1:
            raise ValueError('first-use count changed')
        count, advertised, populated = counts.pop()
        print('Opened', count, 'of 871, including 29 singleton owners')
        print('After enumeration', populated, 'opened,', advertised, 'aliases returned')
        for path, rows in cases.items():
            (initial, final, aliases, units), = nodes[path]
            print(path.name, 'stored aliases and nonidentity UTF-16 units', aliases, units)
            print(path.name, 'named map entries after singleton and probe', initial, final)
            print(path.name, 'CPU us, register singleton list-if-supported first repeat-x10 absent-x1000 providers repeat-providers',
                  *(median(col) for col in zip(*rows,strict=True)))
