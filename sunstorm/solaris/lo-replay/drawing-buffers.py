"""Solaris direct repaint defaults and bounded drawing scratch retention."""
from pathlib import Path
import sys


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Drawing source changed at {old}')
    return text.replace(old, new)


def viewport(text):
    start = text.index('void SwViewShell::VisPortChgd(')
    end = text.index('bool SwViewShell::SmoothScroll(', start)
    marker = '        GetWin()->SetMapMode( aMapMode );'
    body = replace(text[start:end], marker, marker + """
        // The direct X11 scroll can leave the old page above the copied
        // overlap. Mark the exposed strip in the NEW document coordinates
        // before PaintImmediately, leaving the shared area alone.
        if (bScrolled && !mnLockPaint && VisArea().Left() == aPrevArea.Left()
            && VisArea().Top() < aPrevArea.Top())
        {
            tools::Rectangle exposed(VisArea().SVRect());
            exposed.SetBottom(aPrevArea.Top() - 1);
            GetWin()->Invalidate(exposed);
        }""")
    return text[:start] + body + text[end:]


def adapt(root):
    writer = root/'sw/source/core/view/viewsh.cxx'
    overlay = root/'svx/source/svdraw/sdrpaintwindow.cxx'
    scratch = root/'drawinglayer/source/processor2d/vclhelperbufferdevice.cxx'
    guard = '(bInSizeNotify || bVirDev ) && VisArea().HasArea() && !comphelper::LibreOfficeKit::isActive()'
    view = replace(writer.read_text(), guard, guard + """
             && officecfg::Office::Common::Drawinglayer::PaintBuffer::get()""")
    condition = 'IsBufferedOverlayAllowed() && !pWindow->SupportsDoubleBuffering()'
    paint = replace(overlay.read_text(), f'if ({condition})',
                    f'const bool useBufferedOverlay = {condition};\n        if (useBufferedOverlay)')
    paint = replace(paint, 'if (!comphelper::LibreOfficeKit::isActive())\n        {\n            pWindow->Invalidate();',
                    'if (useBufferedOverlay && !comphelper::LibreOfficeKit::isActive())\n        {\n            pWindow->Invalidate();')
    buf = replace(scratch.read_text(), 'SetTimeout(10L * 1000L); // ten seconds', 'SetTimeout(2000);')
    buf = replace(buf, """        maFreeBuffers.emplace_back(*aUsedFound);
        maUsedBuffers.erase(aUsedFound);
        SAL_WARN_IF(maFreeBuffers.size() > 1000, "drawinglayer",
                    "excessive cached buffers, " << maFreeBuffers.size() << " entries!");
    }
    Start();""", """        // Limit idle pixel storage only. Active masks still get their full size.
        const Size pixels = rDevice.GetOutputSizePixel();
        if (maFreeBuffers.size() < 2 && pixels.Height() > 0 && pixels.Height() <= 1024
            && pixels.Width() > 0 && pixels.Width() <= 16384 / pixels.Height())
        {
            maFreeBuffers.emplace_back(*aUsedFound);
            maUsedBuffers.erase(aUsedFound);
            if (!IsActive())
                Start();
            return;
        }
        auto buffer = aUsedFound->buf;
        maUsedBuffers.erase(aUsedFound);
        maDeviceTemplates.erase(buffer);
        aGuard.unlock();
        buffer.disposeAndClear();
    }""")
    writer.write_text(viewport(view))
    overlay.write_text(paint)
    scratch.write_text(buf)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
