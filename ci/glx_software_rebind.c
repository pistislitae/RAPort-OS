/* SPDX-License-Identifier: MIT
 * Opt-in, per-process native GLX compatibility experiment for the ORIGINAL picom.
 * Mesa llvmpipe does not keep modern picom's initially imported X pixmaps current.
 * Refresh only pixmaps already imported by picom, using native GLX release/rebind.
 * No XGetImage, software composition, replacement windows, scene synthesis,
 * altered effects/shaders or changes to the original compositor ELF.
 * Test-only until authenticated dynamic-frame acceptance succeeds.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <epoxy/gl.h>
#include <epoxy/glx.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define MAX_IMPORTS 4096
struct imported_pixmap {
    GLXContext context;
    Display *display;
    GLXDrawable drawable;
    GLuint texture;
    int buffer;
};
static struct imported_pixmap imports[MAX_IMPORTS];
static void (*native_bind_texture)(GLenum, GLuint);
static void (*native_get_integer)(GLenum, GLint *);
static const GLubyte *(*native_get_string)(GLenum);
static GLXContext (*native_context)(void);
static void (*native_bind_pixmap)(Display *, GLXDrawable, int, const int *);
static void (*native_release_pixmap)(Display *, GLXDrawable, int);
static void (*native_destroy_pixmap)(Display *, GLXPixmap);
static void (*native_delete_textures)(GLsizei, const GLuint *);
static unsigned long registered_count, refresh_count, removed_count, overflow_count;
static int software = -1;
static __thread int inside;

static int is_software_context(void) {
    if (!native_context()) return 0;
    if (software < 0) {
        const char *renderer = (const char *)native_get_string(GL_RENDERER);
        software = renderer && strstr(renderer, "llvmpipe") != NULL;
        fprintf(stderr, "desert-native-glx-rebind: renderer=%s active=%d\n",
                renderer ? renderer : "unavailable", software);
    }
    return software;
}
static void forget_drawable(Display *display, GLXDrawable drawable) {
    for (size_t i = 0; i < MAX_IMPORTS; i++) {
        if (imports[i].texture && imports[i].display == display &&
            imports[i].drawable == drawable) {
            memset(&imports[i], 0, sizeof(imports[i]));
            removed_count++;
        }
    }
}
static void refresh_bind_texture(GLenum target, GLuint texture) {
    native_bind_texture(target, texture);
    if (inside || target != GL_TEXTURE_2D || !texture || !is_software_context()) return;
    GLXContext context = native_context();
    for (size_t i = 0; i < MAX_IMPORTS; i++) {
        struct imported_pixmap *p = &imports[i];
        if (p->texture != texture || p->context != context) continue;
        inside = 1;
        XSync(p->display, False);
        native_release_pixmap(p->display, p->drawable, p->buffer);
        native_bind_pixmap(p->display, p->drawable, p->buffer, NULL);
        refresh_count++;
        inside = 0;
        return;
    }
}
static void register_bind_pixmap(Display *display, GLXDrawable drawable,
                                 int buffer, const int *attributes) {
    native_bind_pixmap(display, drawable, buffer, attributes);
    if (inside || !is_software_context()) return;
    GLint texture = 0;
    native_get_integer(GL_TEXTURE_BINDING_2D, &texture);
    if (!texture) return;
    GLXContext context = native_context();
    forget_drawable(display, drawable);
    for (size_t i = 0; i < MAX_IMPORTS; i++) {
        if (imports[i].texture) continue;
        imports[i] = (struct imported_pixmap){context, display, drawable, (GLuint)texture, buffer};
        registered_count++;
        return;
    }
    overflow_count++;
}
static void release_bind_pixmap(Display *display, GLXDrawable drawable, int buffer) {
    forget_drawable(display, drawable);
    native_release_pixmap(display, drawable, buffer);
}
static void destroy_bind_pixmap(Display *display, GLXPixmap drawable) {
    forget_drawable(display, drawable);
    native_destroy_pixmap(display, drawable);
}
static void delete_imported_textures(GLsizei count, const GLuint *textures) {
    GLXContext context = native_context();
    for (GLsizei j = 0; j < count; j++) {
        for (size_t i = 0; i < MAX_IMPORTS; i++) {
            if (imports[i].texture == textures[j] && imports[i].context == context) {
                memset(&imports[i], 0, sizeof(imports[i]));
                removed_count++;
            }
        }
    }
    native_delete_textures(count, textures);
}
__attribute__((constructor)) static void enable_native_bridge(void) {
    const char *enabled = getenv("DESERT_GLX_SOFTWARE_REBIND");
    if (!enabled || strcmp(enabled, "1")) return;
    char executable[4096];
    ssize_t n = readlink("/proc/self/exe", executable, sizeof(executable)-1);
    if (n <= 0) return;
    executable[n] = 0;
    const char *name = strrchr(executable, '/');
    if (!name || strcmp(name+1, "picom")) return;
    void *lib = dlopen("libGL.so.1", RTLD_NOW | RTLD_LOCAL);
    if (!lib) { fprintf(stderr, "desert-native-glx-rebind: no native libGL\n"); return; }
    __GLXextFuncPtr (*getproc)(const GLubyte *) = dlsym(lib, "glXGetProcAddressARB");
    if (!getproc) return;
#define LOAD(variable, symbol) variable = (__typeof__(variable))getproc((const GLubyte *)symbol)
    LOAD(native_bind_texture, "glBindTexture");
    LOAD(native_get_integer, "glGetIntegerv");
    LOAD(native_get_string, "glGetString");
    LOAD(native_context, "glXGetCurrentContext");
    LOAD(native_bind_pixmap, "glXBindTexImageEXT");
    LOAD(native_release_pixmap, "glXReleaseTexImageEXT");
    LOAD(native_destroy_pixmap, "glXDestroyPixmap");
    LOAD(native_delete_textures, "glDeleteTextures");
#undef LOAD
    if (!native_bind_texture || !native_get_integer || !native_get_string || !native_context ||
        !native_bind_pixmap || !native_release_pixmap || !native_destroy_pixmap || !native_delete_textures) return;
    /* libepoxy uses exported dispatch POINTERS, not ordinary GL function PLT calls.
     * Calling real native GL addresses avoids epoxy's lazy resolver overwriting hooks.
     */
    epoxy_glBindTexture = refresh_bind_texture;
    epoxy_glXBindTexImageEXT = register_bind_pixmap;
    epoxy_glXReleaseTexImageEXT = release_bind_pixmap;
    epoxy_glXDestroyPixmap = destroy_bind_pixmap;
    epoxy_glDeleteTextures = delete_imported_textures;
    fprintf(stderr, "desert-native-glx-rebind: installed native per-process compatibility dispatch\n");
}
__attribute__((destructor)) static void bridge_receipt(void) {
    if (registered_count || refresh_count || overflow_count)
        fprintf(stderr, "desert-native-glx-rebind: imports=%lu refreshes=%lu removed=%lu overflow=%lu\n",
                registered_count, refresh_count, removed_count, overflow_count);
}
