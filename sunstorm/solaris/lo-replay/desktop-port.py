from pathlib import Path
def replace(name,before,after):
 p=Path('/src')/name
 s=p.read_text()
 if after in s:return
 assert s.count(before)==1,name
 p.write_text(s.replace(before,after))
# Solaris 7 gettext does not export GNU bind_textdomain_codeset.
# The Xlib backend can use Boost.Locale's message catalog path directly.
a='        bind_textdomain_codeset(aPrefixName.data(), "UTF-8");'
replace('unotools/source/i18n/resmgr.cxx',a,'#ifndef SST_SOLARIS7\n'+a+'\n#endif')
# Avoid instantiating watchdog templates for disabled backends. Keep lock-free
# requirements unchanged for builds that actually use those signal handlers.
for name in ['svmain','watchdog']:
 f='vcl/source/app/'+name+'.cxx'
 for api,header in [('OPENGL','opengl/zone.hxx'),('SKIA','skia/zone.hxx'),('OPENCL','opencl/OpenCLZone.hxx')]:
  if api=='OPENCL' and name=='watchdog':continue
  a='#include <'+header+'>'
  replace(f,a,'#if HAVE_FEATURE_'+api+'\n'+a+'\n#endif')
p=Path('/src/vcl/source/app/watchdog.cxx')
s=p.read_text()
a='template <typename Zone> struct WatchdogHelper'
if '#if HAVE_FEATURE_OPENGL || HAVE_FEATURE_SKIA\n'+a not in s:
 i=s.index(a); j=s.index('\n};',i)+3
 p.write_text(s[:i]+'#if HAVE_FEATURE_OPENGL || HAVE_FEATURE_SKIA\n'+s[i:j]+'\n#endif'+s[j:])
# The Solaris C++ file provides all three functions and already guards DPMS internally.
replace('vcl/inc/unx/sessioninhibitor.hxx','#if USING_X11 && !defined(__sun)','#if USING_X11 && (!defined(__sun) || defined(SST_SOLARIS7))')
# These two helpers are always compiled in graphical builds. No signal handler
# or watchdog references their counters when all three GPU features are off.
f='include/comphelper/crashzone.hxx'
replace(f,'#include <sal/config.h>','#include <sal/config.h>\n#ifdef SST_SOLARIS7\n#include <config_features.h>\n#include <config_feature_opencl.h>\n#endif')
a='    static_assert(AtomicCounter::is_always_lock_free);'
replace(f,a,'#if !defined(SST_SOLARIS7) || HAVE_FEATURE_OPENGL || HAVE_FEATURE_OPENCL || HAVE_FEATURE_SKIA\n'+a+'\n#endif')
# OpenWindows exports XSetIMValues, but the Solaris 7 headers omit its prototype.
for name,callback in [('im','IM_IMDestroyCallback'),('ic','IC_IMDestroyCallback')]:
 f='vcl/unx/generic/app/i18n_'+name+'.cxx'
 a='maDestroyCallback.callback    = '+callback+';'
 replace(f,a,'maDestroyCallback.callback    = reinterpret_cast<XIMProc>('+callback+');')
f='vcl/unx/generic/app/i18n_im.cxx'
p=Path('/src')/f
s=p.read_text()
if 'extern "C" char *XSetIMValues' not in s:
 p.write_text('#include <sal/config.h>\n#include <X11/Xlib.h>\nextern "C" char *XSetIMValues(XIM, ...);\n'+s)
f='vcl/unx/generic/app/i18n_ic.cxx'
p=Path('/src')/f
s=p.read_text()
if 'mnSupportedStatusStyle &=' in s:
 a=s.index('#ifdef __sun\n    static const char* pIIIMPEnable')
 b=s.index('#endif',a)+6
 s=s[:a]+s[b:]
 a=s.index('const XIMStyle g_nSupportedStatusStyle(')
 b=s.index(');',a)+2
 s=s[:a]+'''static XIMStyle supportedStatusStyle()
{
    const char *disable = getenv("SAL_DISABLE_OWN_IM_STATUS");
    return XIMStatusNothing | XIMStatusNone |
        ((disable && *disable) ? 0 : XIMStatusCallbacks);
}'''+s[b:]
 p.write_text(s.replace('g_nSupportedStatusStyle','supportedStatusStyle()'))
# Solaris exposes SEC through sys/time.h. This private parser uses SEC
# exclusively as the RTF seconds keyword, including in rtftokenizer.cxx.
replace('sw/source/writerfilter/rtftok/rtfcontrolwords.hxx','#pragma once','''#pragma once
#if defined(SST_SOLARIS7) && defined(SEC)
#undef SEC
#endif''')
# rtftokenizer includes time headers after the enum header.
replace('sw/source/writerfilter/rtftok/rtfcontrolwords.hxx','    SEC,','    RTF_SEC,')
replace('sw/source/writerfilter/rtftok/rtftokenizer.cxx','RTFKeyword::SEC }','RTFKeyword::RTF_SEC }')
# The common form controls use dbtools even with database drivers disabled.
replace('svx/Library_svxcore.mk','    $(call gb_Helper_optional,DBCONNECTIVITY, '+chr(92)+'\n        dbtools) '+chr(92)+'\n    docmodel', '    dbtools '+chr(92)+'\n    docmodel')
replace('solenv/gbuild/platform/solaris.mk','-rpath-link$(COMMA)$(INSTDIR)/program -lstdc++','-rpath-link$(COMMA)$(INSTDIR)/program:/opt/sysroot-build/opt/sst/lib -lstdc++')
replace('svx/Library_svx.mk','    $(call gb_Helper_optional,DBCONNECTIVITY, '+chr(92)+'\n        dbtools) '+chr(92)+'\n    docmodel', '    dbtools '+chr(92)+'\n    docmodel')
replace('sw/Library_sw.mk','    $(call gb_Helper_optional,DBCONNECTIVITY, '+chr(92)+'\n        dbtools) '+chr(92)+'\n    docmodel', '    dbtools '+chr(92)+'\n    docmodel')
# The two database field dialogs' callers are already gated by HAVE_FEATURE_DBCONNECTIVITY.
dialogs=''.join('    sw/source/ui/fldui/'+name+' '+chr(92)+'\n' for name in ('changedb','flddb'))
replace('sw/Library_swui.mk',dialogs,'    $(call gb_Helper_optional,DBCONNECTIVITY, sw/source/ui/fldui/changedb sw/source/ui/fldui/flddb) '+chr(92)+'\n')
