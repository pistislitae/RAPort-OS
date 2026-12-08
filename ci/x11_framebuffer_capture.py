"""Decode actual Xvfb shared framebuffer XWD pixels, never compose/recreate a scene."""
from pathlib import Path
import hashlib,struct
from PIL import Image

def read_framebuffer(path):
    raw=Path(path).read_bytes()
    if len(raw)<100:raise ValueError('Truncated XWD framebuffer')
    h=struct.unpack('>25I',raw[:100])
    header,version,fmt,depth,width,height,xoffset,order,unit,bitorder,pad,bpp,stride,visual,red,green,blue,bits,entries,ncolors,ww,wh,wx,wy,border=h
    if not (100<=header<=65536 and version==7 and fmt==2 and 0<width<=8192 and 0<height<=8192 and xoffset==0 and ncolors<=4096):raise ValueError('Unsupported XWD geometry/header')
    if (red,green,blue)!=(0xff0000,0xff00,0xff) or bpp not in [24,32] or order not in [0,1]:raise ValueError('Unsupported XWD color masks/layout')
    if not width*bpp//8<=stride<=width*bpp//8+4096:raise ValueError('Invalid XWD stride')
    offset=header+ncolors*12;size=stride*height
    if offset+size>len(raw):raise ValueError('Truncated XWD pixels')
    mode={24:{0:'BGR',1:'RGB'},32:{0:'BGRX',1:'XRGB'}}[bpp][order]
    image=Image.frombytes('RGB',(width,height),raw[offset:offset+size],'raw',mode,stride,1)
    return image,{'source':'actual-Xvfb-shared-framebuffer-XWD','resolution':[width,height],'xwd_sha256':hashlib.sha256(raw).hexdigest(),'image_reconstruction':False,'reference_substitution':False,'pixel_operation':'decode native full-frame channel/stride layout only'}
