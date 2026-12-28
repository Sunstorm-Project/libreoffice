# SPDX-License-Identifier: MPL-2.0
"""Leave the UNO projection inactive until a real standard row is requested."""
from pathlib import Path
import sys


def replace(text, old, new, count=1):
    if text.count(old)!=count:
        raise ValueError(('review record lifetime',old))
    return text.replace(old,new)


def state(header):
    original = Path(__file__).with_name('record-context251.inc').read_text()
    h = replace(original,'struct FilterPart251 {','''struct FilterPart251 {
    // The base part is inline. Only later layer records use these pages.
    static void* operator new(std::size_t size) {
        if (size != sizeof(FilterPart251)) throw std::bad_alloc();
        return Pages251<FilterPart251>::pool().get();
    }
    static void operator delete(void* p) noexcept {
        Pages251<FilterPart251>::pool().put(p);
    }''')
    h = replace(h,'    css::uno::Sequence<css::uno::Any> standard;', '''private:
    friend class GroupState251;
    using Values = css::uno::Sequence<css::uno::Any>;
    // GroupState251 tracks the active union member in its flag byte.
    // An inline optional here would widen every group on SPARC.
    union { Values standard; };
    ~FilterRecord251() {}
    FilterRecord251(FilterRecord251 const&) = delete;''')
    h = replace(h,'    bool pending = false;', '''    bool pending : 1 = false;
    bool cached : 1 = false;
    void destroyRecord251() noexcept {
        clearStandard251();
        record.~FilterRecord251();
    }''')
    h = replace(h,'        if (pending) record.~FilterRecord251();',
                '        if (pending) destroyRecord251();')
    h = replace(h,'''        assert(pending);
        record.~FilterRecord251();''', '''        assert(pending);
        destroyRecord251();''')
    h = replace(h,'    NodeMap& directory() noexcept {','''    auto const* standard251() const noexcept {
        return cached ? &record.standard : nullptr;
    }
    void remember251(FilterRecord251::Values const& values) {
        assert(pending && !cached && values.hasElements());
        ::new (static_cast<void*>(&record.standard)) FilterRecord251::Values(values);
        cached = true;
    }
    void clearStandard251() noexcept {
        if (cached) {
            cached = false;
            std::destroy_at(&record.standard);
        }
    }
    NodeMap& directory() noexcept {''')
    h += '''#if defined(SPARC)
static_assert(sizeof(FilterPart251)==16 && sizeof(GroupState251)==24);
#endif
'''
    return replace(header,original,h)


def access(text):
    text = replace(text,'''        if (pending->standard.hasElements())
            return css::uno::Sequence<css::uno::Any>(pending->standard.getConstArray()+first, names.getLength());''',
                   '''        if (auto cached = state251_.standard251())
            return css::uno::Sequence<css::uno::Any>(cached->getConstArray()+first, names.getLength());''')
    text = replace(text,'    if (pending->standard.hasElements())','    if (state251_.standard251())')
    text = replace(text,'''    pending = pending251();
    if (!pending) return {};
    if (names.getLength() == 6 && state251_.fields && !state251_.scanned
        && pending->standard.hasElements()) {
        auto result = pending->standard;
        pending->standard = css::uno::Sequence<css::uno::Any>();''','''    auto cached = state251_.standard251();
    if (!cached) return {};
    if (names.getLength() == 6 && state251_.fields && !state251_.scanned) {
        auto result = *cached;
        state251_.clearStandard251();''')
    text = replace(text,'    return pending->standard;', '    return *cached;')
    text = replace(text,'    record->standard = css::uno::Sequence<css::uno::Any>();',
                         '    group.state251_.clearStandard251();')
    text = replace(text,'if (record.standard.hasElements()) ++stats.expanded;',
                        'if (state251_.standard251()) ++stats.expanded;')
    text = replace(text,'                record.standard = std::move(values);',
                        '                state251_.remember251(values);')
    # Return the owned sequence directly. Never create an empty UNO
    # sequence as the output parameter of a successful projection.
    begin = text.index('static bool standardFields251(')
    end = text.index('\n}',begin)+2
    body = text[begin:end]
    body = replace(body,'static bool standardFields251(', 'static css::uno::Sequence<css::uno::Any> standardFields251(')
    body = replace(body,'css::uno::Sequence<css::uno::Any>* projection = nullptr, ', '')
    body = replace(body,'return false;', 'return {};',3)
    body = replace(body,'    auto const& part = record.first;',
                   '    const bool projection = count != 0;\n    auto const& part = record.first;')
    body = replace(body,'        *projection = std::move(values);\n','')
    body = replace(body,'    record.standard = std::move(values);\n','')
    body = replace(body,'return true;', 'return values;',2)
    text = text[:begin]+body+text[end:]
    text = replace(text,'''    css::uno::Sequence<css::uno::Any> result;
    standardFields251(record, all, &result, first, count);
    return result;''','''    return standardFields251(record, all, first, count);''')
    text = replace(text,'''        if (names && state251_.fields && standardFields251(record, *names)) {
            state251_.loading = false;
            auto& stats = record.first.context->data->discovery251;
            if (names->getLength() == 4) ++stats.filters;
            else ++stats.types;
            return;
        }''','''        if (names && state251_.fields) {
            auto values = standardFields251(record, *names);
            if (values.hasElements()) {
                state251_.remember251(values);
                state251_.loading = false;
                auto& stats = record.first.context->data->discovery251;
                if (names->getLength() == 4) ++stats.filters;
                else ++stats.types;
                return;
            }
        }''')
    if '->standard' in text or '.standard ' in text:
        raise ValueError('unconverted cache access')
    return text


def apply(root):
    h = root/'groupnode.hxx'
    c = root/'xcuparser.cxx'
    header, code = state(h.read_text()),access(c.read_text())
    h.write_text(header)
    c.write_text(code)


if __name__=='__main__':
    apply(Path(sys.argv[1]))
