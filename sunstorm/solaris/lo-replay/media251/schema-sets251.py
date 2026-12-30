# SPDX-License-Identifier: MPL-2.0
"""Keep set template ownership across detached XCS group replay."""
from pathlib import Path
import runpy
import sys

edit = runpy.run_path(str(Path(__file__).with_name('schema-parser251.py')))['edit']


def apply(root):
    edit(root, 'groupnode.hxx',
         ('    int const layer;',
          '''    int const layer;
    // Set templates without an explicit oor:component inherit this name.
    OUString const component;'''),
         ('file, int n):',
          '''file, int n,
                     OUString const& owner):'''),
         ('layer(n) {}',
          'layer(n), component(owner) {}'),
         ('''file, int n)
''',
          '''file, int n,
        OUString const& owner = {})
'''),
         ('slot->layer != n)',
          'slot->layer != n || slot->component != owner)'),
         ('RecordContext251(d, seed, file, n);',
          'RecordContext251(d, seed, file, n, owner);'))
    edit(root, 'xmlreader/xmlreader.hxx',
         ('schema251(sal_Int32 size, XmlReader const& owner)',
          'schema251(sal_Int32 size, XmlReader const& owner, bool sets251)'),
         ('''            switch (tag[1]) {
            case 'g':''',
          '''            switch (tag[1]) {
            case 's': {
                // Only explicitly closed empty sets, never a nested element.
                if (!sets251 || !tag.starts_with("<set ")) return {};
                size_t end = 5;
                while (end < tag.size() && tag[end] != '>' && tag[end] != '<') ++end;
                if (tag[end-1] == '/' || !tag.substr(end).starts_with("></set>"))
                    return {};
                i += end + 6;
                break;
            }
            case 'g':'''))
    edit(root, 'xcsparser.cxx',
         ('    bool branch251 = false;',
          '''    bool branch251 = false;
    bool sets251 = false;'''),
         ('''|| attrLn == "sst-branch251")) {
            branch251 = attrLn''',
          '''|| attrLn == "sst-branch251" || attrLn == "sst-sets251")) {
            sets251 = attrLn == "sst-sets251";
            branch251 = sets251 || attrLn'''),
         ('''    // Only the outer node carries a qualified template name. Its
    // members are plain groups and properties. No node-ref or set can be
    // indexed because they require the original component context.''',
          '''    // Nested set declarations need the original template namespace.
    if (sets251 && componentName_.isEmpty())
        throw css::uno::RuntimeException(u"missing schema component"_ustr);'''),
         ('reader.schema251(size251, sourceFile251->reader);',
          'reader.schema251(size251, sourceFile251->reader, sets251);'),
         ('|| reader.getUrl().endsWith(".tree251")))',
          '''|| reader.getUrl().endsWith(".tree251")
             || (sets251 && reader.getUrl().endsWith(".xcd"))))'''),
         ('    parser->replay251 = true;', '''    parser->replay251 = true;
    parser->componentName_ = part.context->component;'''),
         ('valueParser_.getLayer()), span, false);',
          'valueParser_.getLayer(), sets251 ? componentName_ : OUString()), span, false);'))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
