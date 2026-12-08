"""Read the actual X11 compositor overlay; never reconstruct or synthesize a scene.

Diagnostic helper only until tested on the original GLX compositor. A root-window
read can be black when a compositor draws into the Composite Overlay Window.
This is NOT permission to accept a black image or to replace it with reference art.
"""
import ctypes
import ctypes.util


def read_compositor_overlay(width, height):
    import gi
    gi.require_version('Gdk', '3.0')
    gi.require_version('GdkX11', '3.0')
    from gi.repository import Gdk, GdkX11
    x = ctypes.CDLL(ctypes.util.find_library('X11'))
    c = ctypes.CDLL(ctypes.util.find_library('Xcomposite'))
    x.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x.XOpenDisplay.restype = ctypes.c_void_p
    x.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    x.XDefaultRootWindow.restype = ctypes.c_ulong
    x.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
    x.XCloseDisplay.argtypes = [ctypes.c_void_p]
    c.XCompositeGetOverlayWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    c.XCompositeGetOverlayWindow.restype = ctypes.c_ulong
    c.XCompositeReleaseOverlayWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    d = x.XOpenDisplay(None)
    if not d:
        raise RuntimeError('No X11 display for authentic overlay capture')
    root = x.XDefaultRootWindow(d)
    overlay = 0
    try:
        overlay = c.XCompositeGetOverlayWindow(d, root)
        if not overlay:
            raise RuntimeError('X11 compositor overlay is unavailable')
        x.XSync(d, 0)
        window = GdkX11.X11Window.foreign_new_for_display(Gdk.Display.get_default(), overlay)
        if window is None:
            raise RuntimeError('Cannot wrap actual compositor overlay')
        pixels = Gdk.pixbuf_get_from_window(window, 0, 0, width, height)
        if pixels is None:
            raise RuntimeError('Compositor overlay did not return pixels')
        return pixels, {'source': 'actual-XComposite-overlay', 'xid': int(overlay),
                        'image_reconstruction': False, 'reference_substitution': False}
    finally:
        if overlay:
            c.XCompositeReleaseOverlayWindow(d, root)
            x.XSync(d, 0)
        x.XCloseDisplay(d)
