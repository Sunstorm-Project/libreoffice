"""Exercise both Writer export call sites with a counting table exporter."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
recipe = runpy.run_path(str(here.parent/'writer-table-demand.py'))
harness = r'''
#include <cassert>
#include <stdexcept>
struct Styles { int count; int size() const { return count; } };
struct SwDoc {
    bool catalog;
    Styles standalone;
    int tables;
    bool HasTableStyles() const { return catalog; }
    const Styles& GetCellStyles() const { return standalone; }
    int GetTableFrameFormatCount(bool used) const { assert(!used); return tables; }
};
struct SvXMLExport { void ExportStyles_(bool) {} };
struct SwXMLExport : SvXMLExport {
    SwDoc* doc = nullptr;
    int defaults = 0, visits = 0, tables = 0, themes = 0, paragraphs = 0;
    bool fail = false;
    SwDoc* getDoc() { return doc; }
    SwXMLExport* GetShapeExport() { return this; }
    SwXMLExport* GetShapeTableExport() { ++visits; return this; }
    SwXMLExport* GetTextParagraphExport() { return this; }
    SwXMLExport* GetPageExport() { return this; }
    bool IsShowProgress() { return true; }
    void ExportGraphicDefaults() {}
    void exportTextStyles(bool, bool) { ++paragraphs; }
    int collected = 0, exported = 0;
    void collectDataStyles(bool used) {
        assert(used);
        ++collected;
        if (doc) doc->catalog = true;
    }
    void exportDataStyles() { ++exported; }
    void exportTableStyles() {
        if (fail) throw std::runtime_error("requested table export");
        ++tables;
    }
    void exportDefaultStyle() { ++defaults; }
    void exportTheme() { ++themes; }
    void ExportStyles_(bool);
};
BODY
int main()
{
    for (int mask=0; mask<8; ++mask) {
        SwDoc d{bool(mask&1), {mask&2}, mask&4};
        SwXMLExport e;
        e.doc = &d;
        e.ExportStyles_(false);
        e.ExportStyles_(true);
        int want = ORIGINAL || mask ? 2 : 0;
        assert(e.tables == want && e.visits == want);
        assert(e.collected == want && e.exported == 2);
        assert(d.catalog == bool(want));
        assert(e.defaults == 2 && e.themes == 2 && e.paragraphs == 2);
    }
    SwDoc d{false,{0},0};
    SwXMLExport e;
    e.doc = &d;
    e.ExportStyles_(false);
    d.tables = 1;
    e.fail = true;
    try { e.ExportStyles_(false); assert(false); }
    catch (const std::runtime_error&) {}
    e.fail = false;
    e.ExportStyles_(true);
    d.tables = 0;
    d.catalog = false;
    d.standalone.count = 1;
    e.ExportStyles_(true);
    d.standalone.count = 0;
    d.catalog = true;
    e.ExportStyles_(true);
    e.doc = nullptr;
    e.ExportStyles_(true);
    assert(e.tables == (ORIGINAL ? 5 : 4));
    assert(e.collected == e.tables + 1 && e.exported == 6);
}
'''


def run(path):
    source = path.read_text()
    patched = recipe['patch'](source)
    try:
        recipe['patch'](patched)
    except ValueError:
        pass
    else:
        raise ValueError('applied twice')
    with tempfile.TemporaryDirectory() as scratch:
        exe = Path(scratch)/'styles'
        for trial, text in enumerate((source, patched)):
            i = text.index('void SwXMLExport::ExportStyles_( bool bUsed )')
            body = text[i:text.index('\n}', i)+2]
            code = harness.replace('BODY', body).replace('ORIGINAL', str(1-trial))
            subprocess.run(['c++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                            '-x', 'c++', '-', '-o', exe], input=code, text=True, check=True)
            subprocess.run([exe], check=True)
            print('plain export calls per save', 1-trial, 'all style combinations and retry passed')


if __name__ == '__main__':
    run(Path(sys.argv[1]))
