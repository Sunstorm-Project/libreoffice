"""Specialize framework layout for the dedicated native Motif panel build."""
from pathlib import Path
import re
import shlex
import subprocess
import sys


def change(s, old, new='', count=1):
    if s.count(old) != count:
        raise ValueError(('Review toolbar ownership', old, s.count(old)))
    return s.replace(old, new)


def edit(s):
    # Only an embedded object's merged menu consumes this reference.
    if s.count('m_xURLTransformer') != 2:
        raise ValueError('review layout URL transformer consumers')
    s = change(s, '        , m_xURLTransformer( URLTransformer::create(xContext) )\n')
    menu = '        VclPtr<MenuBar> pMenuBar = VclPtr<MenuBar>::Create();'
    s = change(s, menu, '''        if (!m_xURLTransformer.is())
            m_xURLTransformer = URLTransformer::create(m_xContext);
''' + menu)
    s = change(s, '''    if (!comphelper::LibreOfficeKit::isActive())
    {
        m_xToolbarManager = new ToolbarLayoutManager( xContext, Reference<XUIElementFactory>(m_xUIElementFactoryManager, UNO_QUERY_THROW), this );
    }
''')
    # The toolbar manager also guarded teardown of non-toolbar elements.
    s = change(s, '''        // reset/notify toolbar layout manager
        if ( xToolbarManager.is() )
        {
            if ( bAttached )
            {
                xToolbarManager->attach( xFrame, xModCfgMgr, xDokCfgMgr, xPersistentWindowState );
                uno::Reference< awt::XVclWindowPeer > xParent( xContainerWindow, UNO_QUERY );
                xToolbarManager->setParentWindow( xParent );
                if ( bAutomaticToolbars )
                    xToolbarManager->createStaticToolbars();
            }
            else
            {
                xToolbarManager->reset();
                implts_destroyElements();
            }
        }''', '''        if (!bAttached && !comphelper::LibreOfficeKit::isActive())
            implts_destroyElements();''')
    s = change(s, '''    if ( pToolbarManager && xDockingAreaAcceptor.is() )
    {
        if ( bAutomaticToolbars )
        {
            lock();
            pToolbarManager->createStaticToolbars();
            unlock();
        }
        implts_doLayout( true, false );
    }''', '''    if (xDockingAreaAcceptor.is() && !comphelper::LibreOfficeKit::isActive())
        implts_doLayout( true, false );''')
    s = change(s, '    bool bAutomaticToolbars( m_bAutomaticToolbars );\n', '', 3)
    s = change(s, '                pToolbarManager->refreshToolbarsVisibility( bAutomaticToolbars );',
               '                pToolbarManager->refreshToolbarsVisibility( m_bAutomaticToolbars );')
    s = change(s, '''        VclPtr<vcl::Window> pContainerWindow = VCLUnoHelper::GetWindow( xWindow );
        if ( pContainerWindow )
            pContainerWindow->RemoveChildEventListener( LINK( this, LayoutManager, WindowEventListener ) );''')
    s = change(s, '''        // Add layout manager as listener to get notifications about toolbar button activities
        VclPtr<vcl::Window> pContainerWindow = VCLUnoHelper::GetWindow( m_xContainerWindow );
        if ( pContainerWindow )
            pContainerWindow->AddChildEventListener( LINK( this, LayoutManager, WindowEventListener ) );''')
    # Keep the class layout for other translation units. Fold every guarded
    # toolbar branch, including the alternative preview-model query.
    s = change(s, 'm_xToolbarManager.get()', 'nullptr', 28)
    s = change(s, 'm_xToolbarManager.is()', 'false', 9)
    s, n = re.subn(r'rtl::Reference< *ToolbarLayoutManager *> +xToolbarManager\( m_xToolbarManager \);',
                   '', s)
    if n != 4:
        raise ValueError('Review toolbar listener copies')
    for event in ('Inserted', 'Removed', 'Replaced'):
        s = change(s, """        if ( xToolbarManager.is() )
        {
            xToolbarManager->element""" + event + """( Event );
            bRefreshLayout = xToolbarManager->isLayoutDirty();
        }""", "        return;")
    # Motif creates bars on show/request. The separate createElement
    # phase must not instantiate a UNO wrapper or query a preview model.
    start = s.index('void SAL_CALL LayoutManager::createElement(')
    end = s.index('void SAL_CALL LayoutManager::destroyElement(', start)
    body = s[start:end]
    parser = """        OUString aElementType;
        OUString aElementName;

        parseResourceURL( aName, aElementType, aElementName );"""
    body = change(body, parser)
    enter = '    SolarMutexClearableGuard aReadLock;'
    body = change(body, enter, """    OUString aElementType;
    OUString aElementName;
    parseResourceURL( aName, aElementType, aElementName );
    if (aElementType.equalsIgnoreAsciiCase(UIRESOURCETYPE_TOOLBAR))
        return;

""" + enter)
    s = s[:start] + body + s[end:]
    return route_bars(s)


def route_bars(s):
    helper = Path(__file__).with_name('toolbar-visibility251.inc').read_text()
    anchor = 'IMPLEMENT_FORWARD_XTYPEPROVIDER2( LayoutManager,'
    s = change(s,anchor,helper+'\n'+anchor)
    s = '#include <vector>\n#include <vcl/menu.hxx>\n#include <vcl/syswin.hxx>\n'+s
    for anchor in ('LayoutManager::~LayoutManager()\n{',
                   'void LayoutManager::implts_destroyElements()\n{'):
        s = change(s,anchor,anchor+'\n    forgetBars251(this);')
    s = change(s,'    m_xFrame = xFrame;',
               '    if(m_xFrame!=xFrame) forgetBars251(this);\n    m_xFrame = xFrame;')
    # The old manager and its UNO toolbar wrappers stay unlinked.
    for fn,op,action in (
        ('destroyElement','Destroy','bNotify = changed;'),
        ('requestElement','Request','bResult = bNotify = changed;'),
        ('showElement','Show','bResult = bNotify = changed;'),
        ('hideElement','Hide','bNotify = changed;'),
        ('isElementVisible','Query','return changed;')):
        start = s.index('SAL_CALL LayoutManager::'+fn+'(')
        end = s.index('\n}',start)
        body = s[start:end]
        match, = re.finditer(r'else if \( *aElementType.equalsIgnoreAsciiCase\( *UIRESOURCETYPE_TOOLBAR *\)',body)
        i = match.start()
        indent = body[body.rfind('\n',0,i)+1:i]
        stop = '\n'+indent+'}'
        j = body.index(stop,i)+len(stop)
        guard = ' && m_bVisible' if op=='Request' else ''
        replacement = ('else if (aElementType.equalsIgnoreAsciiCase(UIRESOURCETYPE_TOOLBAR)'+guard+')\n'
                       +indent+'{\n'+indent+'    SolarMutexGuard barLock;\n'
                       +indent+'    bool changed = changeBar251(this,m_xFrame,m_xContainerWindow,\n'
                       +indent+'        m_xPersistentWindowState,m_aModuleIdentifier,aElementName,BarOp251::'+op+');\n'
                       +indent+'    '+action+stop)
        body = body[:i]+replacement+body[j:]
        if op=='Hide':
            k = body.rindex('    return false;')
            body = body[:k]+'    return bNotify && aElementType.equalsIgnoreAsciiCase(UIRESOURCETYPE_TOOLBAR);'+body[k+len('    return false;'):]
        s = s[:start]+body+s[end:]
    return s


def build(base, commands):
    unit = 'framework/source/layoutmanager/layoutmanager'
    items = (base/'inputs').read_text().split()
    old, = [x for x in items if x.endswith('/'+unit+'.o')]
    toolbar, = [x for x in items if x.endswith('/toolbarlayoutmanager251.o')]
    src = Path('/src')/(unit+'.cxx')
    line, = [s for s in commands.read_text().splitlines() if ' -c $S/'+unit+'.cxx ' in s]
    cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
    for key, val in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                     ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
        cmd = cmd.replace(key, val)
    args = shlex.split(cmd)
    if '-fPIC' not in args or set(args) & {'&&', '-MF', '-MD', '-MMD'}:
        raise ValueError('Review layout compile command')
    out = Path.cwd()
    new = out/'layoutmanager.o'
    args[args.index('-o')+1] = str(out/'control.o')
    args += ['-ffunction-sections', '-Os']
    subprocess.run(args, cwd='/src', check=True)
    subprocess.run(['cmp', old, out/'control.o'], check=True)
    target = out/'layoutmanager.cxx'
    target.write_text(edit(src.read_text()))
    args[args.index(str(src))] = str(target)
    args[args.index('-o')+1] = str(new)
    subprocess.run(args+['-I'+str(src.parent)], cwd='/src', check=True)
    symbols = subprocess.check_output(['sparc-sun-solaris2.7-nm','-Cu',new], text=True)
    if 'ToolbarLayoutManager::' in symbols:
        raise ValueError('Remaining toolbar manager references')
    items.remove(toolbar)
    items[items.index(old)] = str(new)
    order = (base/'order.ld').read_text()
    if old+'(' not in order or toolbar+'(' not in order:
        raise ValueError('Missing layout order inputs')
    order = ''.join(row for row in order.splitlines(True) if toolbar+'(' not in row)
    (out/'order.ld').write_text(order.replace(old+'(',str(new)+'('))
    (out/'inputs').write_text('\n'.join(items)+'\n')
    for name in ('libsclo.so.list','libsclo.so.order','desktop251.py','language-link251.py'):
        (out/name).write_bytes((base/name).read_bytes())


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:]))
