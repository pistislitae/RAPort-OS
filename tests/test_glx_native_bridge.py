"""Mock native ABI lifecycle tests; NOT runtime UI/GPU evidence."""
from pathlib import Path
import os,shutil,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
@unittest.skipUnless(shutil.which('gcc'),'C compiler required for native bridge mock ABI checks')
class NativeGLXBridgeLifecycle(unittest.TestCase):
    def test_native_import_refresh_scope_and_cleanup(self):
        header='''#pragma once
#include <stddef.h>
typedef unsigned int GLenum;typedef unsigned int GLuint;typedef int GLint;typedef int GLsizei;typedef unsigned char GLubyte;
typedef void Display;typedef void *GLXContext;typedef unsigned long GLXDrawable;typedef unsigned long GLXPixmap;typedef void (*__GLXextFuncPtr)(void);
#define GL_TEXTURE_2D 3553
#define GL_TEXTURE_BINDING_2D 32873
#define GL_RENDERER 7937
#define False 0
extern void (*epoxy_glBindTexture)(GLenum,GLuint);
extern void (*epoxy_glXBindTexImageEXT)(Display*,GLXDrawable,int,const int*);
extern void (*epoxy_glXReleaseTexImageEXT)(Display*,GLXDrawable,int);
extern void (*epoxy_glXDestroyPixmap)(Display*,GLXPixmap);
extern void (*epoxy_glDeleteTextures)(GLsizei,const GLuint*);
int XSync(Display*,int);
'''
        driver=r'''
#include <assert.h>
#include <stdint.h>
#include <epoxy/gl.h>
void (*epoxy_glBindTexture)(GLenum,GLuint);
void (*epoxy_glXBindTexImageEXT)(Display*,GLXDrawable,int,const int*);
void (*epoxy_glXReleaseTexImageEXT)(Display*,GLXDrawable,int);
void (*epoxy_glXDestroyPixmap)(Display*,GLXPixmap);
void (*epoxy_glDeleteTextures)(GLsizei,const GLuint*);
#include "BRIDGE_PATH"
static int binds,releases,syncs,deletes,destroys;
static GLint bound;
static GLXContext ctx=(GLXContext)(uintptr_t)9;
int XSync(Display*d,int b){(void)d;(void)b;syncs++;return 0;}
static GLXContext getctx(void){return ctx;}
static void bind(GLenum t,GLuint id){(void)t;bound=(GLint)id;}
static void integer(GLenum e,GLint*v){(void)e;*v=bound;}
static void import(Display*d,GLXDrawable p,int b,const int*a){(void)d;(void)p;(void)b;(void)a;binds++;}
static void release(Display*d,GLXDrawable p,int b){(void)d;(void)p;(void)b;releases++;}
static void destroy(Display*d,GLXPixmap p){(void)d;(void)p;destroys++;}
static void del(GLsizei c,const GLuint*p){(void)c;(void)p;deletes++;}
int main(void){
  assert(epoxy_glBindTexture==NULL); /* constructor inactive by default */
  setenv("DESERT_GLX_SOFTWARE_REBIND","1",1);enable_native_bridge();
  assert(epoxy_glBindTexture==NULL); /* executable not original picom */
  native_context=getctx;native_bind_texture=bind;native_get_integer=integer;
  native_bind_pixmap=import;native_release_pixmap=release;
  native_destroy_pixmap=destroy;native_delete_textures=del;
  software=1;Display*d=(Display*)(uintptr_t)4;
  bind(GL_TEXTURE_2D,7);register_bind_pixmap(d,23,1,NULL);
  assert(registered_count==1&&binds==1);
  refresh_bind_texture(GL_TEXTURE_2D,7);
  assert(refresh_count==1&&releases==1&&binds==2&&syncs==1);
  refresh_bind_texture(GL_TEXTURE_2D,8);refresh_bind_texture(1,7);
  assert(refresh_count==1); /* never refresh unrelated/non-2D textures */
  ctx=(GLXContext)(uintptr_t)10;refresh_bind_texture(GL_TEXTURE_2D,7);
  assert(refresh_count==1);ctx=(GLXContext)(uintptr_t)9;
  software=0;refresh_bind_texture(GL_TEXTURE_2D,7);assert(refresh_count==1);
  software=1;release_bind_pixmap(d,23,1);refresh_bind_texture(GL_TEXTURE_2D,7);
  assert(refresh_count==1&&removed_count==1);
  bind(GL_TEXTURE_2D,7);register_bind_pixmap(d,24,1,NULL);destroy_bind_pixmap(d,24);
  refresh_bind_texture(GL_TEXTURE_2D,7);assert(refresh_count==1&&destroys==1);
  bind(GL_TEXTURE_2D,7);register_bind_pixmap(d,25,1,NULL);
  GLuint texture=7;delete_imported_textures(1,&texture);
  refresh_bind_texture(GL_TEXTURE_2D,7);assert(refresh_count==1&&deletes==1&&removed_count==3);
  assert(!overflow_count);return 0;
}
'''.replace('BRIDGE_PATH',str(ROOT/'ci/glx_software_rebind.c'))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'epoxy').mkdir();(p/'epoxy/gl.h').write_text(header);(p/'epoxy/glx.h').write_text('#include "gl.h"\n');(p/'test.c').write_text(driver)
            subprocess.run(['gcc','-std=gnu11','-Wall','-Wextra','-Werror','-I',str(p),str(p/'test.c'),'-ldl','-o',str(p/'mock-native-bridge')],check=True,capture_output=True,text=True)
            env=dict(os.environ);env.pop('DESERT_GLX_SOFTWARE_REBIND',None)
            subprocess.run([str(p/'mock-native-bridge')],check=True,env=env,capture_output=True,text=True)
