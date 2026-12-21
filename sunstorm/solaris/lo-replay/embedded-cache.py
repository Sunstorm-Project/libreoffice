"""Bound inactive embedded objects without starting a timer for ordinary edits."""
from pathlib import Path
import sys


def adapt(root):
    path = root/'svx/source/svdraw/svdetc.cxx'
    text = path.read_text()

    def change(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError(old)
        text = text.replace(old, new)

    include = '#include <officecfg/Office/Common.hxx>'
    change('#if defined _WIN32 && !defined _WIN64\n' + include + '\n#endif', include)
    begin = text.index('OLEObjCache::OLEObjCache()')
    end = text.index('IMPL_LINK_NOARG(OLEObjCache, UnloadCheckHdl', begin)
    constructor = text[begin:end]
    if constructor.count('DrawingEngine::OLE_Objects::get()') != 1 or constructor.count('mpTimer->SetStatic();') != 1:
        raise ValueError('Unexpected embedded object constructor')
    change(constructor, """OLEObjCache::OLEObjCache() : mnSize(0) {}

OLEObjCache::~OLEObjCache()
{
    if (mpTimer)
        mpTimer->Stop();
}

""")
    change('    if (mnSize >= maObjs.size())\n        return;', """    if (mnSize >= maObjs.size())
    {
        mpTimer->Stop();
        return;
    }
    // Retry protected objects at the normal interval after the first pass.
    mpTimer->SetTimeout(20000);""")
    change('    while( nIndex && nCount2 > mnSize )\n    {', '''    while (nIndex && nCount2 > mnSize && maObjs.size() > mnSize)
    {
        // Component callbacks may remove further entries during unloading.
        nIndex = std::min(nIndex, maObjs.size() - 1);
        if (!nIndex)
            break;
        // Keep the newest entry pinned.''')
    change('    // if a new object was inserted, recalculate the cache\n    if (!bFound)\n        mpTimer->Invoke();\n\n    if (!bFound || !mpTimer->IsActive())\n        mpTimer->Start();',
           """    if (!mnSize)
        mnSize = comphelper::IsFuzzing() ? 100 : std::max<sal_Int32>(
            1, officecfg::Office::Common::Cache::DrawingEngine::OLE_Objects::get());
    if (maObjs.size() <= mnSize)
        return;

    // Defer component calls until the insertion stack has unwound.
    if (!mpTimer)
    {
        mpTimer.reset(new AutoTimer("svx OLEObjCache pTimer UnloadCheck"));
        mpTimer->SetInvokeHandler(LINK(this, OLEObjCache, UnloadCheckHdl));
        mpTimer->SetStatic();
    }
    if (!mpTimer->IsActive())
    {
        mpTimer->SetTimeout(2000);
        mpTimer->Start();
    }""")
    change('    if (maObjs.empty())\n        mpTimer->Stop();',
           '    if (mpTimer && maObjs.size() <= mnSize)\n        mpTimer->Stop();')
    path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
