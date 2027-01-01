# SPDX-License-Identifier: MPL-2.0
"""Bound Writer's direct-window damage clip to the paint callback."""
stem = 'sw/source/uibase/docvw/edtwin2'
control = '8719f1fe48dc1a03e85b660c7a6828aaa5b75a642488181ffe937904dcd46725'
call = '        pWrtShell->Paint(rRenderContext, rRect);'
guard = '''        // DLPrePaint2 installs a temporary clip on the unbuffered output.
        // Restore the caller's device clip before VCL resumes the caret.
        auto restoreClip = rRenderContext.ScopedPush(vcl::PushFlags::CLIPREGION);
'''


def transform(text):
    start = text.index('void SwEditWin::Paint(')
    if (text.count(call) != 1 or guard in text or
            not start < text.index('pWrtShell->setOutputToWindow(true);', start)
            < text.index(call) < text.index('pWrtShell->setOutputToWindow(false);', start)):
        raise ValueError('review Writer paint boundary')
    return text.replace(call, guard+call)
