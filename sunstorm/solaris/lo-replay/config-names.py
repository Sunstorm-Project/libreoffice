"""Share repeated schema and update keys only for the lifetime of a parser."""
from pathlib import Path
import sys


def adapt(folder):
    header = folder / 'valueparser.hxx'
    text = header.read_text()
    anchor = '    int getLayer() const { return layer_;}'
    field = '    int layer_;'
    if text.count(anchor) != 1 or text.count(field) != 1:
        raise ValueError(header)
    text = text.replace(anchor, anchor + '''

    // Exact matches only. Map entries keep their own reference on eviction.
    OUString shareName(OUString name) {
        if (!name.isEmpty() && name.getLength() <= 128) {
            auto & prior = recentNames_[static_cast<unsigned>(name.hashCode()) & 63];
            if (prior == name)
                return prior;
            prior = name;
        }
        return name;
    }''').replace(field, '    OUString recentNames_[64];\n' + field)
    updates = {header: text}
    for file in ('xcsparser.cxx', 'xcuparser.cxx'):
        path = folder / file
        text = path.read_text()
        expr = 'reader.getAttributeValue(false).convertFromUtf8()'
        old = '            name = ' + expr + ';'
        if text.count(old) != 4:
            raise ValueError(file)
        updates[path] = text.replace(old, '            name = valueParser_.shareName(' + expr + ');')
    for path, text in updates.items():
        path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]) / 'configmgr/source')
