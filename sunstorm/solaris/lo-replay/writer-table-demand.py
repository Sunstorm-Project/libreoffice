"""Skip Writer table-style discovery only when the document has no source for it."""
from pathlib import Path
import sys

unit = Path('sw/source/filter/xml/xmlfmte.cxx')
call = '    collectDataStyles(true);\n    exportDataStyles();\n    GetShapeExport()->GetShapeTableExport()->exportTableStyles();'
guarded = """    // Enumerating Writer's CellStyles creates all built-in table formats.
    // Standalone cell styles and imported or edited templates can survive
    // deleting the last table. Keep exporting them even in a text-only file.
    const SwDoc* pStyleDoc = getDoc();
    const bool bTableStyles = !pStyleDoc || pStyleDoc->HasTableStyles()
                              || pStyleDoc->GetCellStyles().size() != 0
                              || pStyleDoc->GetTableFrameFormatCount(false) != 0;
    if (bTableStyles)
        collectDataStyles(true);
    exportDataStyles();
    if (bTableStyles)
        GetShapeExport()->GetShapeTableExport()->exportTableStyles();"""


def patch(source):
    anchor = '#include <fmtpdsc.hxx>'
    start = source.index('void SwXMLExport::ExportStyles_( bool bUsed )')
    end = source.index('\n}', start)
    if (source.count(anchor) != 1 or source.count(call) != 1
            or call+'\n    //page defaults' not in source[start:end]):
        raise ValueError('review Writer table export sequence')
    return source.replace(anchor, '#include <doc.hxx>\n#include <tblafmt.hxx>\n'+anchor).replace(call, guarded)


def adapt(root):
    path = root/unit
    path.write_text(patch(path.read_text()))


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
