"""Remove GL context creation and GLX dispatch from the 8-bit Solaris build."""
from pathlib import Path
import sys


def once(text, key, replacement=''):
    if text.count(key) != 1:
        raise ValueError(key)
    return text.replace(key, replacement)


def frame(text):
    text = once(text, '#include <vcl/opengl/OpenGLContext.hxx>\n')
    text = once(text, '#include <opengl/zone.hxx>\n')
    return once(text, '''    // reset all OpenGL contexts using this window
    const std::list<OpenGLContext*>& rContexts = ImplGetSVData()->maGDIData.maOpenGLContexts;
    for (auto aContextIt = rContexts.rbegin(); aContextIt != rContexts.rend(); ++aContextIt)
    {
        if (static_cast<const GLX11Window&>((*aContextIt)->getOpenGLWindow()).win == mhWindow)
            (*aContextIt)->reset();
    }

''')


def instance(text):
    return once(text, '    m_bSupportsOpenGL = true;\n', '''#if HAVE_FEATURE_OPENGL || HAVE_FEATURE_SKIA
#error Solaris indexed display requires the X11-only configuration
#endif
''')


def header(text):
    return once(text, '    virtual OpenGLContext*      CreateOpenGLContext() override;\n')


def display(text):
    text = once(text, '#include <epoxy/glx.h>\n')
    text = once(text, '#include <vcl/opengl/OpenGLContext.hxx>\n')
    start = text.index('class GLX11Window final : public GLWindow')
    end = text.index('};\n', start) + 3
    if 'virtual ~GLX11Window() override;' not in text[start:end]:
        raise ValueError('GLX window declaration changed')
    return text[:start] + text[end:]


def makefile(text, units):
    for unit in units:
        text = once(text, '    vcl/source/opengl/' + unit + ' ' + chr(92) + '\n')
    indent = '    ' if len(units) == 2 else '\t'
    return once(text, indent + 'epoxy ' + chr(92) + '\n')


def adapt(root):
    vcl = root/'vcl'
    edits = {'unx/generic/app/salinst.cxx': instance, 'inc/unx/salinst.h': header,
             'inc/unx/saldisp.hxx': display,
             'unx/generic/window/salframe.cxx': frame,
             'Library_vcl.mk': lambda s: makefile(s, ['OpenGLContext', 'OpenGLHelper']),
             'Library_vclplug_gen.mk': lambda s: makefile(s, ['x11/context'])}
    files = {vcl/name: edit((vcl/name).read_text()) for name, edit in edits.items()}
    for path, text in files.items():
        path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
