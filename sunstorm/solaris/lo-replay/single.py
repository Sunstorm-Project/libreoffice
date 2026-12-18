from pathlib import Path
def change(f,a,b):
 p=Path('/src')/f;s=p.read_text()
 if b in s:return
 assert s.count(a)==1
 p.write_text(s.replace(a,b))
a='AC_MSG_CHECKING([whether and how to use Xinerama])\nif test "$USING_X11" = TRUE'
change('configure.ac',a,a+' && test "$SST_SOLARIS7" != yes')
change('vcl/Library_vclplug_gen.mk','## handle Xinerama\nifneq ($(USING_X11),)','## handle Xinerama\nifneq ($(filter-out none,$(XINERAMA_LINK)),)')
f='vcl/unx/generic/app/saldisp.cxx'
change(f,'#include <X11/extensions/Xinerama.h>','#ifndef SST_SOLARIS7\n#include <X11/extensions/Xinerama.h>\n#endif')
p=Path('/src')/f;s=p.read_text();a=s.index('void SalX11Display::InitXinerama()\n{')+len('void SalX11Display::InitXinerama()\n{');b=s.index('\n}',a)
if 'SST_SOLARIS7' not in s[a:b]:p.write_text(s[:a]+'\n#ifdef SST_SOLARIS7\n    m_bXinerama = false;\n#else'+s[a:b]+'\n#endif'+s[b:])
# Pin Xsun's default 8-bit visual and shared colormap before upstream ranks visuals.
# The original ranking considers only 32-bit TrueColor usable.
needle='    VisualID nDefVID = XVisualIDFromVisual( DefaultVisual( pDisplay, nScreen ) );'
change(f,needle,needle+'''
#ifdef SST_SOLARIS7
    if (DefaultDepth(pDisplay, nScreen) == 8 &&
        sal_GetVisualInfo(pDisplay, nDefVID, rVI) && rVI.depth == 8)
        return true;
#endif''')
