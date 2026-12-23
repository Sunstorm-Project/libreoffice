"""Keep logical recursion in SolarMutex on the merged Solaris desktop."""
from pathlib import Path


def rewrite(text):
    changes = [
        (', m_aBeforeReleaseHandler( nullptr )',
         ', m_nThreadId( std::thread::id() )\n    , m_aBeforeReleaseHandler( nullptr )'),
        ('''    for ( sal_uInt32 n = nLockCount; n ; --n )
        m_aMutex.acquire();
    m_nThreadId = std::this_thread::get_id();''',
         '''    // The headless yield path can already hold its first level.
    if (!nLockCount)
        return;
    // Only the actual owner may inspect depth without the native mutex.
    // A release callback runs at depth zero under the native lock.
    if (!SolarMutex::IsCurrentThread() || !m_nCount)
    {
        m_aMutex.acquire();
        m_nThreadId = std::this_thread::get_id();
    }'''),
        ('''        m_nThreadId = std::thread::id();
    }

    for ( sal_uInt32 n = nCount ; n ; --n )
        m_aMutex.release();''',
         '''        m_nThreadId = std::thread::id();
        m_aMutex.release();
    }'''),
        ('''    if ( m_aMutex.tryToAcquire() )
    {
        m_nThreadId = std::this_thread::get_id();''',
         '''    if (SolarMutex::IsCurrentThread() && m_nCount)
    {
        ++m_nCount;
        return true;
    }
    if ( m_aMutex.tryToAcquire() )
    {
        m_nThreadId = std::this_thread::get_id();''')]
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError(('SolarMutex source drift', old))
        text = text.replace(old, new)
    return text


edits = {'comphelper/source/misc/solarmutex': rewrite}


def apply(src, changed):
    for stem, edit in edits.items():
        rel = Path(stem + '.cxx')
        target = changed / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as stream:
            stream.write(edit((src / rel).read_text()))
