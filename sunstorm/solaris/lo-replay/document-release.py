"""Drop transient rendering data once the last document is gone."""
from pathlib import Path
import sys

header = 'include/vcl/dropcache.hxx'
app = 'vcl/source/app/svdata.cxx'
shell = 'sfx2/source/doc/objxtor.cxx'

release = '''
void CacheOwner::ReleaseDocumentCaches()
{
    auto* data = ImplGetSVData();
    if (!data)
        return;
    // A scale entry can remove other entries as it releases its bitmap.
    data->maGDIData.maScaleCache.remove_if([](const lru_scale_cache::key_value_pair_t&)
                                          { return true; });
    data->mpBlendFrameCache.reset();
    // Leave the desktop theme, graphic swap manager and OLE owners alone.
    // Never construct a cache just to clear it.
    const auto owners = data->maCacheOwners;
    for (auto* owner : owners)
    {
        if (!data->maCacheOwners.count(owner))
            continue;
        auto name = owner->getCacheName();
        if (name == "SalLayoutGlyphsCache" || name == "TextLayoutCache")
            owner->dropCaches();
    }
}

'''

idle = '''
namespace
{
class LastDocumentIdle final : public Idle
{
public:
    LastDocumentIdle() : Idle("Release closed document rendering caches")
    {
        SetStatic();
        SetPriority(TaskPriority::DEFAULT_IDLE);
    }

    void Invoke() override
    {
        if (Application::IsQuit() || !Application::IsInExecute() || Application::IsInModalMode())
            return;
        auto* app = SfxApplication::Get();
        if (app && app->GetObjectShells_Impl().empty())
            CacheOwner::ReleaseDocumentCaches();
    }
};
}

'''

remove = '''                {
                    rDocs.erase( it );
                    if (rDocs.empty() && Application::IsMainThread()
                        && Application::IsInExecute() && !Application::IsQuit())
                    {
                        static LastDocumentIdle release;
                        if (!release.IsActive())
                            release.Start();
                    }
                }'''


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def adapt(root):
    h, a, s = (root / p for p in (header, app, shell))
    decl = '    virtual bool dropCaches() = 0;'
    ht = once(h.read_text(), decl, decl + '\n    static void ReleaseDocumentCaches();')
    marker = 'void ImplSVData::dropCaches()'
    at = once(a.read_text(), marker, release + marker)
    marker = '#include <vcl/svapp.hxx>'
    st = once(s.read_text(), marker, marker + '\n#include <vcl/dropcache.hxx>\n#include <vcl/idle.hxx>')
    marker = 'bool SfxObjectShell::CloseInternal()'
    st = once(st, marker, idle + marker)
    st = once(st, '                    rDocs.erase( it );', remove)
    h.write_text(ht)
    a.write_text(at)
    s.write_text(st)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
