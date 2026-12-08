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


def read_direct_root(width, height):
    """Read a fresh XImage from X11, bypassing GDK/Cairo surface readback caches."""
    from PIL import Image
    import hashlib
    if not (0<width<=8192 and 0<height<=8192):raise ValueError('Invalid native capture geometry')
    class XImage(ctypes.Structure):
        _fields_=[('width',ctypes.c_int),('height',ctypes.c_int),('xoffset',ctypes.c_int),('format',ctypes.c_int),('data',ctypes.c_void_p),('byte_order',ctypes.c_int),('bitmap_unit',ctypes.c_int),('bitmap_bit_order',ctypes.c_int),('bitmap_pad',ctypes.c_int),('depth',ctypes.c_int),('bytes_per_line',ctypes.c_int),('bits_per_pixel',ctypes.c_int),('red_mask',ctypes.c_ulong),('green_mask',ctypes.c_ulong),('blue_mask',ctypes.c_ulong),('obdata',ctypes.c_void_p)]
    x=ctypes.CDLL(ctypes.util.find_library('X11'))
    x.XOpenDisplay.argtypes=[ctypes.c_char_p];x.XOpenDisplay.restype=ctypes.c_void_p
    x.XDefaultRootWindow.argtypes=[ctypes.c_void_p];x.XDefaultRootWindow.restype=ctypes.c_ulong
    x.XGetImage.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_int,ctypes.c_int,ctypes.c_uint,ctypes.c_uint,ctypes.c_ulong,ctypes.c_int];x.XGetImage.restype=ctypes.POINTER(XImage)
    x.XDestroyImage.argtypes=[ctypes.POINTER(XImage)];x.XCloseDisplay.argtypes=[ctypes.c_void_p]
    d=x.XOpenDisplay(None)
    if not d:raise RuntimeError('No X11 display')
    pixels=None
    try:
        root=x.XDefaultRootWindow(d);pixels=x.XGetImage(d,root,0,0,width,height,ctypes.c_ulong(-1).value,2)
        if not pixels:raise RuntimeError('Native XGetImage returned no pixels')
        p=pixels.contents
        if p.width!=width or p.height!=height or p.xoffset or not p.data or p.byte_order not in [0,1] or p.bits_per_pixel not in [24,32] or (p.red_mask,p.green_mask,p.blue_mask)!=(0xff0000,0xff00,0xff):raise RuntimeError('Unsupported native XImage layout')
        if not width*p.bits_per_pixel//8<=p.bytes_per_line<=width*p.bits_per_pixel//8+4096:raise RuntimeError('Invalid native XImage stride')
        raw=ctypes.string_at(p.data,p.bytes_per_line*height)
        mode={24:{0:'BGR',1:'RGB'},32:{0:'BGRX',1:'XRGB'}}[p.bits_per_pixel][p.byte_order]
        image=Image.frombytes('RGB',(width,height),raw,'raw',mode,p.bytes_per_line,1)
        return image,{'source':'actual-X11-XGetImage-fresh-server-read','xid':int(root),'resolution':[width,height],'raw_pixels_sha256':hashlib.sha256(raw).hexdigest(),'bypasses_GDK_Cairo_surface_cache':True,'image_reconstruction':False,'reference_substitution':False}
    finally:
        if pixels:x.XDestroyImage(pixels)
        x.XCloseDisplay(d)
