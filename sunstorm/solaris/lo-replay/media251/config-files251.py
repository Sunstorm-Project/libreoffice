# SPDX-License-Identifier: MPL-2.0
"""Collect deferred registry files in the XCD scan and share exact URL prefixes."""
from pathlib import Path
import sys
import re


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(('review registry file routing', old, text.count(old)))
    return text.replace(old, new)


pending = '''// Absolute OSL file URLs cannot start with a colon. Keep the extension
// at the end so schema checks need not construct a URL to identify trees.
static OUString resolveFile251(const OUString& path, const OUString& key)
{
    std::u16string_view pattern = path;
    if (!pattern.starts_with(u':')) return path;
    auto slash = pattern.rfind(u'/');
    auto suffix = pattern.substr(slash+1);
    std::u16string_view name = key;
    if (suffix == u".lazy" || suffix == u".panels251") {
        constexpr std::u16string_view ui = u"org.openoffice.Office.UI.";
        name.remove_prefix(ui.size());
    }
    return OUString::Concat(pattern.substr(1,slash)) + name + suffix;
}

'''


entry = '''    struct RegistryFile251 {
        OUString name;
        OUString path;
        bool relative;

        static void collect(std::vector<RegistryFile251>& files, const OUString& prefix,
                            const OUString& name, const OUString& absolute) {
            // Keep the exact OSL URL when it contains escaping, normalization
            // or an alternate spelling. Only share byte-identical prefixes.
            std::u16string_view full = absolute;
            std::u16string_view base = prefix;
            bool relative = full.starts_with(base) && full.substr(base.size()) == std::u16string_view(name);
            files.push_back({name, relative ? prefix : absolute, relative});
        }
        OUString fileURL() const {
            if (relative) return OUString::Concat(path) + name;
            return path;
        }
        OUString pending(OUString& pattern, const OUString& suffix) const {
            if (!relative) return path;
            if (pattern.isEmpty()) pattern = OUString::Concat(":") + path + suffix;
            return pattern;
        }
    };
'''


def consolidate(block):
    # Read the two allowlists from the guarded overlay. Preserve names that
    # are legal in both layers. No pointer table or static constructors.
    keys = {}
    for kind, count, start, end in (
            (1,43,'                if (!(',') ||\n                    !data_.editPending251()'),
            (2,14,'else if (st.name.endsWith(".optional",&key) &&\n                     (',')) {')):
        a = block.index(start)+len(start)
        expr = block[a:block.index(end,a)]
        names = re.split(r'\s*\|\|\s*',expr)
        if len(names)!=count or len(set(names))!=count:
            raise ValueError('review registry keys')
        for term in names:
            matched = re.fullmatch(r'key=="org\.openoffice\.([a-zA-Z0-9.]+)"',term)
            if not matched:
                raise ValueError(term)
            key = matched[1]
            keys[key] = keys.get(key,0) | kind
        block = replace(block,expr,f'registered251(key,{kind})')
    rows = sorted(keys,key=lambda k:(len(k),k))
    data = ''.join(f'        "{k}"\n' for k in rows)
    offset = 0
    table = ''
    for key in rows:
        table += f'        {{{offset},{len(key)},{keys[key]}}},\n'
        offset += len(key)
    if offset>65535 or len(rows[-1])>255:
        raise ValueError('review registry index size')
    helper = '''static bool registered251(std::u16string_view key, unsigned kind)
{
    constexpr std::u16string_view prefix = u"org.openoffice.";
    if (!key.starts_with(prefix)) return false;
    key.remove_prefix(prefix.size());
    static constexpr char text[] =
''' + data + '''        ;
    struct Row { unsigned short offset; unsigned char length, kinds; };
    static constexpr Row rows[] = {
''' + table + '''    };
    for (const auto& row : rows) {
        if (row.length > key.size()) break;
        if (row.length == key.size() && (row.kinds & kind)) {
            unsigned i = 0;
            while (i < row.length && key[i] == text[row.offset+i]) ++i;
            if (i == row.length) return true;
        }
    }
    return false;
}

'''
    unit = (r'                auto node=data_\.resolvePathRepresentation\(\s*'
            r'(u"/[a-zA-Z./]+"_ustr),nullptr,nullptr,nullptr\);\n'
            r'                if \(!node\.is\(\) \|\| node->kind\(\)!=Node::KIND_SET\)\s*'
            r'throw css::uno::RuntimeException\("missing set "\+st.name\);\n'
            r'                static_cast<SetNode\*>\(node.get\(\)\)->deferKeys251\(&data_,st.fileURL\(\),layer\+1\);')
    block, n = re.subn(unit,r'                deferSet251(st,\1);',block)
    if n!=9:
        raise ValueError(('review deferred set registration',n))
    marker = '        for (auto& row : files) {'
    block = replace(block,marker,'''        auto deferSet251 = [&](const RegistryFile251& st, const OUString& path) {
            auto node = data_.resolvePathRepresentation(path,nullptr,nullptr,nullptr);
            if (!node.is() || node->kind()!=Node::KIND_SET)
                throw css::uno::RuntimeException("missing set "+st.name);
            static_cast<SetNode*>(node.get())->deferKeys251(&data_,st.fileURL(),layer+1);
        };
''' + marker)
    return block, helper


def apply(root):
    names = ('components.hxx','components.cxx')
    files = {k:(root/k).read_text() for k in names}
    decl = 'parseXcdFiles(int layer, OUString const & url'
    extra = ', std::vector<RegistryFile251>* files'
    files['components.hxx'] = replace(files['components.hxx'],'    void '+decl+');',
                                     entry+'    void '+decl+extra+' = nullptr);')
    s = replace(files['components.cxx'],decl+') {',decl+extra+') {')
    s = replace(s,'    UnresolvedVector unres;', '''    OUString prefix251;
    if (files) {
        prefix251 = url;
        if (!prefix251.endsWith("/")) prefix251 = OUString::Concat(url) + "/";
    }
    UnresolvedVector unres;''')
    anchor = '        if (stat.getFileType() != osl::FileStatus::Directory) { //TODO: symlinks\n            OUString file(stat.getFileName());'
    start = s.index(anchor,s.index('void Components::parseXcdFiles('))
    end = s.index('    while (!unres.empty())',start)
    registration = s[s.index('            OUString key;',s.index('void Components::parseXcsXcuLayer(')):
                     s.index('        if ((treeCount251')]
    scan = '''        OUString file(stat.getFileName());
        if (files && (file.endsWith(".tree251") || file.endsWith(".set251")
                      || file.endsWith(".font251") || file.endsWith(".lazy")
                      || file.endsWith(".panels251") || file.endsWith(".optional")
                      || file == "accelerators.keys251"))
            RegistryFile251::collect(*files, prefix251, file, stat.getFileURL());
        if (stat.getFileType() != osl::FileStatus::Directory) { //TODO: symlinks'''
    s = s[:start] + replace(s[start:end],anchor,scan) + s[end:]
    # Process deferred records only after all XCD dependencies resolve.
    # Preserve the original enumeration order and layer checks.
    a = s.index('    parseXcdFiles(layer, url);')
    b = s.index('        if ((treeCount251',a)
    if s[a:b].count('lazy.getNextItem') != 1 or not s[a:b].endswith(registration):
        raise ValueError('review secondary registry scan')
    block = '''    {
        std::vector<RegistryFile251> files;
        parseXcdFiles(layer, url, &files);
        unsigned treeCount251 = 0, sets322 = 0;
        OUString tree251, command251, panel251, optional251;
        for (auto& row : files) {
            // Release the enumerated name as soon as its key is registered.
            const auto st = std::move(row);
''' + registration
    block = replace(block,'std::make_pair(st.getFileURL(),layer)','std::make_pair(st.pending(tree251,u".tree251"_ustr),layer)')
    block = replace(block,'std::make_pair(st.getFileURL(),layer+1)).second)\n                    throw css::uno::RuntimeException("duplicate UI',
                    '''std::make_pair(st.name.endsWith(".lazy") ?
                                                 st.pending(command251,u".lazy"_ustr) :
                                                 st.pending(panel251,u".panels251"_ustr),layer+1)).second)
                    throw css::uno::RuntimeException("duplicate UI''')
    block = replace(block,'std::make_pair(st.getFileURL(),layer+1)','std::make_pair(st.pending(optional251,u".optional"_ustr),layer+1)')
    block = replace(block,'st.getFileURL()','st.fileURL()',9)
    block = replace(block,'st.getFileName()','st.name',24)
    block, helper = consolidate(block)
    s = s[:a]+block+s[b:]
    method = 'void Data::ensure251(const OUString* name) {'
    s = replace(s, method, helper+pending+method)
    s = replace(s,'        auto const& [url,layer] = entry.mapped();\n','')
    marker = s.index('        try {',s.index('void Data::ensure251('))
    end = s.index('            if (url.endsWith(".panels251"))',marker)
    # On any failure including URL reconstruction restore the extracted entry.
    if s[marker:end] != '        try {\n':
        raise ValueError('review retry scope')
    s = s[:marker]+'        try {\n            auto const& [path,layer] = entry.mapped();\n            auto url = resolveFile251(path,entry.key());\n'+s[end:]
    files['components.cxx'] = s
    for name, text in files.items():
        (root/name).write_text(text)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
