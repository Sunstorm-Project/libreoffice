"""Keep both ends of the X selection wake pipe alive until the worker joins."""
from pathlib import Path
source=Path('gen251/X11_selection.cxx').read_text()
def replace(a,b):
    global source
    assert source.count(a)==1,a
    source=source.replace(a,b)
replace('#include <unistd.h>','#include <unistd.h>\n#include <cerrno>')
start=source.index('    if (pipe(m_EndThreadPipe) != 0)')
end=source.index('\n}',start)
block=source[start:end]
replace(block,'')
replace('        osl_resumeThread( m_aThread );','''    {
'''+''.join('    '+line+'\n' for line in block.splitlines())+'''        osl_resumeThread( m_aThread );
    }''')
replace('''    // close write end on exit so write() fails and other thread does not block
    // forever
    close(This->m_EndThreadPipe[1]);
    close(This->m_EndThreadPipe[0]);''','''    // The owner releases the pipe after join. Solaris close can wait
    // for an outstanding write on the same descriptor.''')
replace('SelectionManager::~SelectionManager()', '''// There is a single writer. A byte sent before poll stays readable
// until the worker observes termination. No repeated writes to a full pipe.
static void wakeSelection251(const int* fd) noexcept
{
    if (fd[0]==fd[1]) return; // pipe creation failed, using timed poll
    const char wake=0;
    ssize_t n;
    do { n=write(fd[1], &wake, 1); } while (n<0 && errno==EINTR);
    SAL_WARN_IF(n!=1,"vcl.unx.dtrans","selection wake failed");
}
static void closeSelection251(int* fd) noexcept
{
    if (fd[0]==fd[1]) return;
    close(fd[1]);
    close(fd[0]);
    fd[0]=fd[1]=0;
}

SelectionManager::~SelectionManager()''')
replace('''        osl_terminateThread( m_aThread );
        osl_joinWithThread( m_aThread );''','''        osl_terminateThread( m_aThread );
        wakeSelection251(m_EndThreadPipe);
        osl_joinWithThread( m_aThread );
        closeSelection251(m_EndThreadPipe);''')
replace('''        aGuard.clear();
        while (osl_isThreadRunning(m_aThread))''','''        aGuard.clear();
        wakeSelection251(m_EndThreadPipe);
        while (osl_isThreadRunning(m_aThread))''')
replace('''            // trigger poll()'s wait end by writing a dummy value
            char dummy=0;
            dummy = write(m_EndThreadPipe[1], &dummy, 1);
        }
        osl_joinWithThread( m_aThread );''','''            // Let the worker run on a single CPU between UI callbacks.
            if (osl_isThreadRunning(m_aThread)) poll(nullptr,0,10);
        }
        osl_joinWithThread( m_aThread );
        closeSelection251(m_EndThreadPipe);''')
Path('selection-stop251.cxx').write_text(source)
s=Path('dialog-plugin251.list').read_text()
a='/out/media251/gen251/X11_selection.o'
assert s.count(a)==1
Path('selection-stop251.list').write_text(s.replace(a,'/out/media251/selection-stop251.o'))
