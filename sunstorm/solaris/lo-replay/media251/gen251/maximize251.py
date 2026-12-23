# SPDX-License-Identifier: MPL-2.0
"""Apply the legacy Motif manager's frame coordinates on maximize."""


def apply(text):
    before = '''        AbsoluteScreenPixelRectangle aTarget( aTL,
                           AbsoluteScreenPixelSize( aScreenSize.Width() - aGeom.leftDecoration() - aGeom.topDecoration(),'''
    after = '''        // dtwm places the outer frame at the requested coordinates.
        // Preserve the chosen monitor, without adding the title bar twice.
        if (aGeom.leftDecoration() || aGeom.topDecoration())
        {
            Atom info = XInternAtom(m_pDisplay, "_MOTIF_WM_INFO", True);
            if (info != None)
            {
                Atom type = None;
                int format = 0;
                unsigned long items = 0, left = 0;
                unsigned char* value = nullptr;
                int status = XGetWindowProperty(m_pDisplay,
                    m_pSalDisplay->GetRootWindow(pFrame->GetScreenNumber()),
                    info, 0, 0, False, info, &type, &format, &items, &left, &value);
                if (value)
                    XFree(value);
                // _MOTIF_WM_INFO holds two 32-bit values. An interned
                // name alone is no evidence of an active Motif manager.
                if (status == Success && type == info && format == 32 && left == 8)
                    aTL -= AbsoluteScreenPixelPoint(aGeom.leftDecoration(), aGeom.topDecoration());
            }
        }
        AbsoluteScreenPixelRectangle aTarget( aTL,
                           AbsoluteScreenPixelSize( aScreenSize.Width() - aGeom.leftDecoration() - aGeom.rightDecoration(),'''
    if text.count(before) != 1 or not (text.index('void WMAdaptor::maximizeFrame(')
        < text.index(before) < text.index('void NetWMAdaptor::maximizeFrame(')):
        raise ValueError('review legacy X11 maximize geometry')
    return text.replace(before, after)
