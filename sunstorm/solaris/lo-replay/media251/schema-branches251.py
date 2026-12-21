# SPDX-License-Identifier: MPL-2.0
"""Keep the original registry mapping alive across nested schema replays."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
edit = runpy.run_path(str(here/'schema-parser251.py'))['edit']


def reader(root):
    # Do not retain the temporary slice reader in a child. The mapped source
    # owns all bytes, even when the immediately enclosing group is released.
    edit(root, 'xmlreader/xmlreader.hxx',
         ('    SAL_DLLPRIVATE Span schema251(sal_Int32 size)',
          '''    SAL_DLLPRIVATE Span schema251(sal_Int32 size, XmlReader const& owner)'''),
         ('''if (size <= 0 || size > 65535 || !fileHandle_ || elements_.empty()
            || state_ != State::Content || end_ - pos_ < size + 8''',
          '''if (!owner.fileHandle_ || !owner.fileAddress_ ||
            (fileHandle_ && this != &owner) || fileUrl_ != owner.fileUrl_)
            return {};
        auto base = static_cast<char const*>(owner.fileAddress_);
        if (size <= 0 || size > 65535 || elements_.empty() || pos_ < base
            || end_ > owner.end_ || end_ - pos_ < size + 8 || state_ != State::Content'''),
         ('if (pos_ - start < 7 || pos_ - start > 65535',
          'if (start < base || pos_ - start < 7 || pos_ - start > 65535'))


def apply(root):
    reader(root)
    edit(root, 'xcsparser.cxx',
         ('    parser->replay251 = true;', '''    parser->replay251 = true;
    parser->sourceFile251 = part.source.get();'''),
         ('    sal_Int32 size251 = 0;', '''    sal_Int32 size251 = 0;
    bool branch251 = false;'''),
         ('''if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE && attrLn == "sst-schema251") {''',
          '''if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE
            && (attrLn == "sst-schema251" || attrLn == "sst-branch251")) {
            branch251 = attrLn == "sst-branch251";'''),
         ('''    if (isTemplate || state_ != STATE_COMPONENT || elements_.size() != 2 || size251 > 65535)
        throw css::uno::RuntimeException(u"unexpected schema marker"_ustr);''',
          '''    // Only the outer node carries a qualified template name. Its
    // members are plain groups and properties. No node-ref or set can be
    // indexed because they require the original component context.
    bool top = !isTemplate && state_ == STATE_COMPONENT && elements_.size() == 2;
    bool child = !isTemplate && elements_.size() > 1
        && (state_ == STATE_COMPONENT || state_ == STATE_TEMPLATES);
    bool seed = isTemplate && state_ == STATE_TEMPLATES && elements_.size() == 1;
    if (size251 > 65535 || !(top || (branch251 && (child || seed))) || (replay251 && !top))
        throw css::uno::RuntimeException(u"unexpected schema marker"_ustr);'''),
         ('if (!sourceFile251 || &sourceFile251->reader != &reader',
          'if (!sourceFile251 || (!branch251 && &sourceFile251->reader != &reader)'),
         ('auto span = reader.schema251(size251);',
          'auto span = reader.schema251(size251, sourceFile251->reader);'))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
