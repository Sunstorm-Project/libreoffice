from pathlib import Path
import re
import runpy
root=Path('/src/vcl/unx/generic')
dest=Path(__file__).resolve().parent
old=Path('/tmp/check/workdir/LinkTarget/Library/libvclplug_genlo.so.objectlist').read_text().split()
replacements={}
def load(stem):
    name=stem.split('/')[-1]
    target=dest/(name+'.o')
    orig='/tmp/check/workdir/CxxObject/vcl/unx/generic/'+stem+'.o'
    assert old.count(orig)==1
    replacements[orig]=str(target)
    return (root/(stem+'.cxx')).read_text()
def save(stem,src):
    (dest/(stem+'.cxx')).write_text(src)
s=load('app/sm')
s=s[:s.index('namespace {')]+"""
// Use the SalInstance default when XSMP/ICE is absent.
std::unique_ptr<SalSession> X11SalInstance::CreateSalSession() { return nullptr; }
bool SessionManagerClient::checkDocumentsSaved() { return false; }
void SessionManagerClient::close() {}
"""+s[s.index('OUString SessionManagerClient::getExecName()'):s.index('OString SessionManagerClient::getPreviousSessionID()')]
save('sm',s)
s=load('app/i18n_xkb')
s=s[:s.index('SalI18N_KeyboardExtension::SalI18N_KeyboardExtension')]+"""
SalI18N_KeyboardExtension::SalI18N_KeyboardExtension(Display*)
    : mbUseExtension(false), mnEventBase(0) {}
void SalI18N_KeyboardExtension::Dispatch(XEvent*) {}
"""
save('i18n_xkb',s)
s=load('app/i18n_im')
pos=s.rindex('    maDestroyCallback.callback')
end=s.index('\n}',s.index('XSetIMValues(maMethod',pos))
s=s[:pos]+'    // X11R5 has no XSetIMValues destroy callback.'+s[end:]
s=s.replace('extern "C" char *XSetIMValues(XIM, ...);','')
save('i18n_im',s)
s=load('app/saldisp')
pos=s.index('namespace {',s.index('// Keyboard\n'))
end=s.index('OUString SalX11Display::GetKeyNameFromKeySym',pos)
s=s[:pos]+"""
// No XKB lock simulation or LED query on the core X11 keyboard path.
void SalX11Display::SimulateKeyPress(sal_uInt16) {}
KeyIndicatorState SalX11Display::GetIndicatorState() const { return KeyIndicatorState::NONE; }

"""+s[end:]
def selection_shutdown(src):
    # Solaris STREAMS pipes can block a writer while the worker closes the
    # pipe. The worker polls without consuming data, so one byte suffices.
    start=src.index('    if( m_aThread )\n        osl_resumeThread( m_aThread );')
    pipe=src.index('    if (pipe(m_EndThreadPipe)',start)
    end=src.index('\n}',pipe)
    src=src[:start]+src[pipe:end].replace('if (pipe(', 'if (m_aThread && pipe(')+'\n'+src[start:pipe]+src[end:]
    start=src.index('    // close write end on exit')
    end=src.index('#if OSL_DEBUG_LEVEL',start)
    assert src[start:end].count('close(This->m_EndThreadPipe[')==2
    src=src[:start]+src[end:]
    start=src.index('            // trigger poll()')
    end=src.index('\n        }',start)
    assert 'write(m_EndThreadPipe[1]' in src[start:end]
    src=src[:start]+src[end:]
    stop='        osl_terminateThread( m_aThread );'
    join='        osl_joinWithThread( m_aThread );'
    assert src.count(stop)==src.count(join)==2
    src=src.replace(stop,stop+'''
        if (m_EndThreadPipe[0] != m_EndThreadPipe[1])
        {
            char wake = 0;
            ssize_t n;
            do { n = write(m_EndThreadPipe[1], &wake, 1); }
            while (n < 0 && errno == EINTR);
            SAL_WARN_IF(n != 1, "vcl.unx.dtrans", "Selection wakeup failed");
        }''')
    return '#include <cerrno>\n'+src.replace(join,join+'''
        if (m_EndThreadPipe[0] != m_EndThreadPipe[1])
        {
            close(m_EndThreadPipe[1]);
            close(m_EndThreadPipe[0]);
            m_EndThreadPipe[0] = m_EndThreadPipe[1] = 0;
        }''')

for stem,src,count in [('saldisp',s,2),('X11_selection',selection_shutdown(load('dtrans/X11_selection')),1)]:
    src,n=re.subn(r'XkbKeycodeToKeysym\(([^;]+?),\s*0,\s*0\s*\)',r'XKeycodeToKeysym(\1, 0)',src)
    assert n==count
    save(stem,src)
s=load('app/wmadaptor')
key='if( XGetAtomNames( m_pDisplay, pAtoms, nItems, pAtomNames ) )'
assert s.count(key)==2
s=s.replace(key,'''for (unsigned long j=0; j<nItems; ++j)
                pAtomNames[j] = XGetAtomName(m_pDisplay, pAtoms[j]);''')
s=runpy.run_path(str(dest/'maximize251.py'))['apply'](s)
save('wmadaptor',s)
assert len(replacements)==6
(dest/'originals.list').write_text(''.join(n+'\n' for n in replacements))
(dest/'planned.list').write_text(''.join(replacements.get(n,n)+'\n' for n in old))
