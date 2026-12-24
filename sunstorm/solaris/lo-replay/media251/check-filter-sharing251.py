# SPDX-License-Identifier: MPL-2.0
"""Measure real stored rows against the same native configuration provider."""
from pathlib import Path
import os
import statistics
import subprocess
import sys


def fixture(tree):
    # Use the generated implementations, including the actual flag mask table,
    # without linking the rest of the filter factory into the provider test.
    source = (tree/'filtercache.cxx').read_text()
    template = Path(__file__).with_name('check-filter-discovery251.cxx').read_text()
    names = source.index('} flagFilterSwitcher[] = {')
    table = source[source.rindex('namespace {', 0, names):source.index('\n}', names)+2]
    start = source.index('SfxFilterFlags FilterCache::impl_convertFlagNames2FlagField(')
    convert = source[start:source.index('\n}', start)+2].replace('FilterCache::', '')
    start = source.index('StoredItem251 FilterCache::impl_standard251(')
    start = source.index('    auto values = props->getPropertyValues(keys);', start)
    read = source[start:source.index('\n}', start)+2]
    if read.count('return StoredItem251(') != 1:
        raise ValueError('review standard row construction')
    head = template[:template.index('int main(')]
    setup = template[template.index('    rtl::Reference<MissingProvider> missing'):template.index('    if (argc == 3)')]
    return head + '''
#include "cacheitem.hxx"
#include "constant.hxx"
#include <comphelper/documentconstants.hxx>
using filter::config::StoredItem251;
''' + table + '\n' + convert + '''
static StoredItem251 readRow(Collection& group, const OUString& sItem, bool filter)
{
    auto props = group.open(sItem);
    auto const& keys = group.names;
''' + read + '''
int main()
{
''' + setup


def render(tree, target):
    target.write_text(fixture(tree) + r'''
    for (Collection* group : {&filters, &types}) {
        bool filter = group == &filters;
        auto keys = group->root->getElementNames();
        assert(keys.getLength() == (filter ? 243 : 185));
        std::map<OUString, StoredItem251> rows;
        auto before = __sanitizer_get_current_allocated_bytes();
        for (unsigned pass = 0; pass != 3; ++pass) {
            auto initial = requests;
            auto start = std::clock();
            for (auto const& key : keys) {
                auto row = readRow(*group, key, filter);
                if (!pass)
                    assert(rows.emplace(key, std::move(row)).second);
                else {
                    auto const& old = rows.at(key);
                    for (auto const& field : group->names)
                        assert(old.getValue(field) == row.getValue(field));
                }
            }
            auto ticks = std::clock() - start;
            auto calls = requests - initial;
            auto retained = __sanitizer_get_current_allocated_bytes() - before;
            std::printf("%s %u %u %zu %.6f\n", filter ? "filter" : "type", pass,
                        calls, retained, 1000.0*ticks/CLOCKS_PER_SEC);
        }
        for (auto const& key : keys) {
            auto const& row = rows.at(key);
            auto original = group->open(key)->getPropertyValues(group->names);
            assert(row.getValue(PROPNAME_NAME) == (filter ? Any() : Any(key)));
            for (sal_Int32 i = 0; i != original.getLength(); ++i) {
                auto const& value = original.getConstArray()[i];
                auto const& field = group->names[i];
                if (field == PROPNAME_FLAGS) {
                    Sequence<OUString> raw;
                    assert(value >>= raw);
                    assert(row.getValue(field) == Any(sal_Int32(impl_convertFlagNames2FlagField(raw))));
                } else
                    assert(row.getValue(field) == value);
            }
        }
    }
}
''')


def compare(compact=False):
    runs = {}
    cases = ['original', 'shared']
    for _ in range(10):
        for name in cases:
            report = subprocess.check_output(['./test-'+name], text=True,
                env=dict(os.environ, UBSAN_OPTIONS='halt_on_error=1'))
            if len(report.splitlines()) != 6:
                raise ValueError(report)
            for row in report.splitlines():
                group, n, calls, live, ms = row.split()
                runs.setdefault((name, group, int(n)), []).append((int(calls), int(live), float(ms)))
        cases.reverse()
    for group in ('filter', 'type'):
        for n in range(3):
            a, b = (runs[key, group, n] for key in cases)
            for name, values in zip(cases, (a, b)):
                if len(values) != 10:
                    raise ValueError(values)
                print(name, group, n+1, *(statistics.median(col) for col in zip(*values)))
            if compact:
                # Both consumers see the same provider. Charge the new
                # filter row size against the first type scan savings.
                if group == 'type' and n == 0:
                    for case in cases:
                        totals = [x[1]+y[1] for x, y in zip(runs[case,'filter',0],
                                                           runs[case,'type',0], strict=True)]
                        if case == 'original':
                            control = min(totals)
                        elif max(totals) >= control:
                            raise ValueError('no first-scan working set reduction')
                continue
            if group == 'filter':
                if max(row[1] for row in b) >= min(row[1] for row in a):
                    raise ValueError('retained filter cost')
                if any(old[0]-new[0] != 243 for old, new in zip(a, b)):
                    raise ValueError('expected one less allocation per filter')
            elif any(old[:2] != new[:2] for old, new in zip(a, b)):
                raise ValueError('type entry cost changed')


if __name__ == '__main__':
    if sys.argv[1:] == ['--compact']:
        compare(True)
    elif sys.argv[1:] == ['--compare']:
        compare()
    else:
        render(*map(Path, sys.argv[1:]))
