"""Move sparse configuration metadata off the common node allocation."""
from pathlib import Path
import sys


def adapt(folder):
    updates = {}

    def change(unit, old, new, count=1):
        path = folder / unit
        text = updates.setdefault(path, path.read_text())
        if text.count(old) != count:
            raise ValueError((unit, old))
        updates[path] = text.replace(old, new)

    change('node.hxx', '#include <rtl/ref.hxx>', '#include <memory>\n#include <rtl/ref.hxx>')
    change('node.hxx', '''    int getFinalized() const { return finalized_;}

    void setDescription(OUString const& description) { description_ = description; };
    const OUString & getDescription() { return description_; }''',
           '''    int getFinalized() const;
    void setDescription(OUString const& description);
    OUString getDescription() const;''')
    change('node.hxx', '    virtual ~Node() override;', '''    virtual ~Node() override;

    bool hasDescriptor() const {
        return metadata_ && !metadata_->external.isEmpty();
    }
    OUString externalDescriptor() const {
        return metadata_->external;
    }
    void setDescriptor(OUString const& value);
    void clearDescriptor() noexcept {
        if (metadata_) {
            metadata_->external.clear();
            releaseEmptyMetadata();
        }
    }''')
    change('node.hxx', '''    int finalized_;
    OUString description_;''', '''    struct Metadata {
        int finalized;
        OUString description;
        OUString external;
    };
    std::unique_ptr<Metadata> metadata_;
    Metadata& ensureMetadata();
    void releaseEmptyMetadata() noexcept;''')
    change('node.cxx', '''void Node::setFinalized(int layer) {
    finalized_ = layer;
}''', '''Node::Metadata& Node::ensureMetadata() {
    if (!metadata_)
        metadata_.reset(new Metadata{Data::NO_LAYER, {}, {}});
    return *metadata_;
}

void Node::releaseEmptyMetadata() noexcept {
    if (metadata_->finalized == Data::NO_LAYER && metadata_->description.isEmpty()
        && metadata_->external.isEmpty())
        metadata_.reset();
}

void Node::setFinalized(int layer) {
    if (layer != Data::NO_LAYER)
        ensureMetadata().finalized = layer;
    else if (metadata_) {
        metadata_->finalized = layer;
        releaseEmptyMetadata();
    }
}

int Node::getFinalized() const {
    return metadata_ ? metadata_->finalized : Data::NO_LAYER;
}

void Node::setDescription(OUString const& value) {
    if (!value.isEmpty())
        ensureMetadata().description = value;
    else if (metadata_) {
        metadata_->description.clear();
        releaseEmptyMetadata();
    }
}

OUString Node::getDescription() const {
    return metadata_ ? metadata_->description : OUString();
}

void Node::setDescriptor(OUString const& value) {
    if (value.isEmpty())
        clearDescriptor();
    else
        ensureMetadata().external = value;
}''')
    change('node.cxx', 'layer_(layer), finalized_(Data::NO_LAYER)', 'layer_(layer)')
    change('node.cxx', '''layer_(other.layer_), finalized_(other.finalized_)
{''', '''layer_(other.layer_)
{
    // The original Node copy omits descriptions. PropertyNode copies
    // pending external lookups, which must remain independent on first use.
    if (other.metadata_) {
        setFinalized(other.metadata_->finalized);
        setDescriptor(other.metadata_->external);
    }''')
    change('propertynode.hxx', '    OUString externalDescriptor_;\n', '')
    change('propertynode.cxx', 'if (!externalDescriptor_.isEmpty()) {',
           'if (hasDescriptor()) {')
    change('propertynode.cxx', 'getExternalValue(externalDescriptor_)', 'getExternalValue(externalDescriptor())')
    change('propertynode.cxx', 'externalDescriptor_.clear();', 'clearDescriptor();', 3)
    change('propertynode.cxx', 'externalDescriptor_ = descriptor;', 'setDescriptor(descriptor);')
    for file in ('propertynode.hxx', 'localizedpropertynode.hxx'):
        change(file, '    Type staticType_;',
               '    static_assert(TYPE_HEXBINARY_LIST <= 255);\n    Type staticType_ : 8;')
        change(file, '    bool nillable_;', '    bool nillable_ : 1;')
    for flag in ('extension_', 'modified_'):
        change('propertynode.hxx', '    bool '+flag+';', '    bool '+flag+' : 1;')
    for path, text in updates.items():
        path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]) / 'configmgr/source')
