# SPDX-License-Identifier: MPL-2.0
"""Consolidate configuration page handling and store mandatory layers on demand."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
edit = runpy.run_path(str(here/'schema-parser251.py'))['edit']


def apply(root):
    # Replays from a prebuilt access tree also need the canonical allocator.
    (root/'compact251.hxx').write_bytes((here/'compact251.hxx').read_bytes())
    edit(root, 'node.hxx',
         ('static_assert(TYPE_HEXBINARY_LIST <= 255);', 'static_assert(TYPE_HEXBINARY_LIST < 32);'),
         ('Type staticType_ : 8 = TYPE_ERROR;', 'Type staticType_ : 5 = TYPE_ERROR;'),
         ('    bool branch251_ : 1 = false;', '''    bool branch251_ : 1 = false;
private:
    // Five type bits and six flags leave five bits for ordinary layers.
    static constexpr unsigned NoMandatory251 = 31, WideMandatory251 = 30;
    unsigned mandatory251_ : 5 = NoMandatory251;
protected:'''),
         ('// layer or a deferred subtree needs auxiliary storage.',
          '// layer, wide mandatory constraint or deferred subtree needs extra storage.'),
         ('int wideLayer = 0;', 'int wideLayer = 0;\n            int mandatory = INT_MAX;'))
    edit(root, 'node.cxx',
         ('''    (void) layer; // avoid warnings
    assert(layer == Data::NO_LAYER);''','''    if (layer != Data::NO_LAYER && kind() != KIND_GROUP && kind() != KIND_SET) {
        assert(false && "mandatory layer on a non-container");
        return;
    }
    if (layer != Data::NO_LAYER && static_cast<unsigned>(layer) >= WideMandatory251) {
        ensureMetadata().ensureExtra().mandatory = layer;
        mandatory251_ = WideMandatory251;
    } else {
        const bool wasWide = mandatory251_ == WideMandatory251;
        mandatory251_ = layer == Data::NO_LAYER ? NoMandatory251 : static_cast<unsigned>(layer);
        if (wasWide) releaseEmptyMetadata();
    }'''),
         ('''int Node::getMandatory() const {
    return Data::NO_LAYER;''','''int Node::getMandatory() const {
    if (mandatory251_ == WideMandatory251) return metadata_->extra->mandatory;
    return mandatory251_ == NoMandatory251 ? Data::NO_LAYER : int(mandatory251_);'''),
         ('metadata_->extra && !metadata_->extra->branch)',
          'mandatory251_ != WideMandatory251\n        && metadata_->extra && !metadata_->extra->branch)'))
    for kind in ('GroupNode', 'SetNode'):
        edit(root, kind.lower()+'.hxx',
             ('''    virtual void setMandatory(int layer) override;

    virtual int getMandatory() const override;

''', ''),
             ('    int mandatory_;\n', ''))
        wrap = '\n    ' if kind == 'GroupNode' else ' '
        edit(root, kind.lower()+'.cxx',
             (','+wrap+'mandatory_(Data::NO_LAYER)', ''),
             ('''void @::setMandatory(int layer) {
    mandatory_ = layer;
}

int @::getMandatory() const {
    return mandatory_;
}

'''.replace('@',kind), ''),
             (',\n    mandatory_(other.mandatory_)\n{' if kind == 'SetNode'
              else ', mandatory_(other.mandatory_)\n{',
              '\n{\n    setMandatory(other.getMandatory());'))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
