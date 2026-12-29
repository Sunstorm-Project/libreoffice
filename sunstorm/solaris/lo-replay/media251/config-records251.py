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
    # Keep offsets in the existing flag word. Never store pointers to
    # XML or values outside the owner of the immutable base span.
    for flag in ('loading', 'fields', 'scanned'):
        h = replace(h, f'bool {flag} = false;', f'bool {flag} : 1 = false;')
    h = replace(h, '    GroupState251() noexcept', '''    struct Positions {
        unsigned char body, extensions, clipboard;
    } positions{};
    GroupState251() noexcept''')
    h = replace(h, '            fields = indexed;', '''            positions = {};
            fields = indexed;''')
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
    text = replace(text,'    auto& indexed = group.state251_.fields;',
                   '    bool indexed = group.state251_.fields;')
    text = replace(text,'    group.state251_.clearStandard251();',
                   '''    group.state251_.fields = indexed;
    group.state251_.positions = {};
    group.state251_.clearStandard251();''')
    text = replace(text,'projectType251(FilterRecord251&, sal_Int32, sal_Int32);',
                   'projectType251(FilterRecord251&, GroupState251::Positions&, sal_Int32, sal_Int32);')
    text = replace(text,'projectType251(FilterRecord251& record, sal_Int32 first,',
                   'projectType251(FilterRecord251& record, GroupState251::Positions& positions, sal_Int32 first,')
    text = replace(text,'projectType251(*pending, first,','projectType251(*pending, state251_.positions, first,')
    text = replace(text,'standardFields251(record, all, first, count);',
                   'standardFields251(record, all, first, count, &positions);')
    text = replace(text,'sal_Int32 first = 0, sal_Int32 count = 0)',
                   'sal_Int32 first = 0, sal_Int32 count = 0, GroupState251::Positions* positions = nullptr)')
    start = text.index('    constexpr std::string_view tag = ', text.index('static css::uno::Sequence<css::uno::Any> standardFields251('))
    end = text.index('    auto& pool = ', start)
    scan = text[start:end]
    scan = replace(scan,'auto fields = xml.substr', 'fields = xml.substr')
    scan = replace(scan,'auto length = fieldNumber251(fields);', 'length = fieldNumber251(fields);')
    text = text[:start] + r'''    // The URL pass validates every column of the immutable type row.
    // Subsequent single-property predicates only need one descriptor.
    // Always check the requested value and apply live layer visibility.
    const bool single = positions && positions->body && count == 1
        && (first == 3 || first == 5);
    std::string_view fields;
    size_t length;
    if (single) {
        size_t start = first == 3 ? positions->extensions : positions->clipboard;
        size_t body = positions->body;
        if (body < start + 3 || xml.size() < body + 7
            || xml.substr(body-2, 2) != "\">" || !xml.ends_with("</node>")) badFields251();
        fields = xml.substr(start, body-2-start);
        xml.remove_prefix(body);
        xml.remove_suffix(7);
        length = xml.size();
    } else {
''' + ''.join('    '+line+'\n' for line in scan.strip('\n').splitlines()) + '''    }
    size_t extensions = 0, clipboard = 0;
''' + text[end:]
    text = replace(text,'''    for (sal_Int32 i = 0; i < keys.getLength(); ++i) {
        if (fields.empty()''','''    for (sal_Int32 i = single ? first : 0; i < (single ? first+1 : keys.getLength()); ++i) {
        if (positions && !single) {
            if (i == 3) extensions = fields.data() - part.span.begin;
            if (i == 5) clipboard = fields.data() - part.span.begin;
        }
        if (fields.empty()''')
    text = replace(text,'    if (!fields.empty()) badFields251();',
                   '''    if (single && first == 3) {
        if (fields.empty() || fields.front() != ':') badFields251();
    } else if (!fields.empty()) badFields251();
    if (positions && !single) {
        size_t body = xml.data() - part.span.begin;
        if (extensions && extensions < clipboard && clipboard < body && body <= 255)
            *positions = {static_cast<unsigned char>(body), static_cast<unsigned char>(extensions),
                          static_cast<unsigned char>(clipboard)};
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
