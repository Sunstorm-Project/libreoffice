"""Pack private configuration flags into the common SPARC node header."""
from pathlib import Path
import sys


def patch(root):
    edits = {}

    def change(file, old, new):
        path = root/file
        text = edits.setdefault(path, path.read_text())
        if text.count(old) != 1:
            raise ValueError((file, old))
        edits[path] = text.replace(old, new)

    change('node.hxx', '#include <memory>', '#include <memory>\n#include <climits>\n#include "type.hxx"')
    change('node.hxx', 'int getLayer() const { return layer_;}', '''int getLayer() const {
        if (layer_ == User251) return INT_MAX;
        if (layer_ == Wide251) return metadata_->wideLayer;
        return layer_;
    }''')
    change('node.hxx', '    int layer_;', '''    static constexpr sal_uInt16 User251 = 65535, Wide251 = 65534;
    sal_uInt16 layer_ = 0;
protected:
    static_assert(TYPE_HEXBINARY_LIST <= 255);
    Type staticType_ : 8 = TYPE_ERROR;
    bool nillable_ : 1 = false;
    bool extension_ : 1 = false;
    bool modified_ : 1 = false;
    bool extensible_ : 1 = false;
private:
    void storeLayer251(int layer);''')
    change('node.hxx', '        OUString external;', '''        OUString external;
        int wideLayer = 0;''')
    change('node.cxx', '''    assert(layer >= layer_);
    layer_ = layer;''', '''    assert(layer >= getLayer());
    storeLayer251(layer);
}

void Node::storeLayer251(int layer) {
    static_assert(Data::NO_LAYER == INT_MAX);
    if (layer != INT_MAX && (layer < 0 || layer >= Wide251)) {
        ensureMetadata().wideLayer = layer;
        layer_ = Wide251;
    } else {
        layer_ = layer == INT_MAX ? User251 : static_cast<sal_uInt16>(layer);
        if (metadata_) releaseEmptyMetadata();
    }''')
    change('node.cxx', '    if (metadata_->finalized == Data::NO_LAYER',
           '    if (layer_ != Wide251 && metadata_->finalized == Data::NO_LAYER')
    change('node.cxx', 'Node::Node(int layer): layer_(layer)\n{',
           'Node::Node(int layer)\n{\n    storeLayer251(layer);')
    change('node.cxx', '    SimpleReferenceObject(), layer_(other.layer_)\n{',
           '''    SimpleReferenceObject(), staticType_(other.staticType_), nillable_(other.nillable_),
    extension_(other.extension_), modified_(other.modified_), extensible_(other.extensible_)
{
    storeLayer251(other.getLayer());''')
    for file, end in [('propertynode.hxx','    css::uno::Any value_;'),
                      ('localizedpropertynode.hxx','    NodeMap members_;')]:
        text = (root/file).read_text()
        start = text.index('    static_assert(TYPE_HEXBINARY_LIST')
        change(file, text[start:text.index(end,start)], '')
    change('propertynode.cxx', '''    Node(layer), staticType_(staticType), nillable_(nillable),
    extension_(extension), modified_(false), value_(std::move(value))
{}''', '''    Node(layer), value_(std::move(value))
{
    staticType_ = staticType;
    nillable_ = nillable;
    extension_ = extension;
}''')
    change('localizedpropertynode.cxx', '''    Node(layer), staticType_(staticType), nillable_(nillable)
{}''', '''    Node(layer)
{
    staticType_ = staticType;
    nillable_ = nillable;
}''')
    change('localizedpropertynode.cxx', 'Node(other), staticType_(other.staticType_), nillable_(other.nillable_)',
           'Node(other)')
    change('localizedvaluenode.hxx', '    bool modified_;\n', '')
    for init in ('Node(layer), value_(std::move(value))', 'Node(layer)'):
        change('localizedvaluenode.cxx', init+', modified_(false)', init)
    change('groupnode.hxx', '    bool extensible_;\n', '')
    change('groupnode.cxx', 'Node(layer), extensible_(extensible), templateName_', 'Node(layer), templateName_')
    change('groupnode.cxx', 'Node(other), extensible_(other.extensible_), mandatory_', 'Node(other), mandatory_')
    change('groupnode.cxx', 'mandatory_(Data::NO_LAYER)\n{}',
           'mandatory_(Data::NO_LAYER)\n{\n    extensible_ = extensible;\n}')
    for path, text in edits.items():
        path.write_text(text)


if __name__ == '__main__':
    patch(Path(sys.argv[1]))
