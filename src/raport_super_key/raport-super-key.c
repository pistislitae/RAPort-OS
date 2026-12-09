/* SPDX-License-Identifier: GPL-3.0-or-later */
/*
 * raport-super-key: Lightweight X11/XInput2 tap detector for RAPort OS.
 *
 * Opens/closes the full-screen RAPort App Grid when Super_L or Super_R
 * (Windows key) is tapped on its own, WITHOUT grabbing the Super key via
 * XGrabKey — preserving all <Super>+key and <Super>+mouse shortcuts
 * (<Super>e, <Super>Tab, <Super>r, <Super>d, Cortile tiling, etc.).
 */
#define _POSIX_C_SOURCE 200809L

#include <X11/Xlib.h>
#include <X11/keysym.h>
#include <X11/extensions/XI2.h>
#if defined(__has_include) && __has_include(<X11/extensions/XInput2.h>)
#include <X11/extensions/XInput2.h>
#else
typedef struct {
    int           deviceid;
    int           mask_len;
    unsigned char *mask;
} XIEventMask;

typedef struct {
    int           mask_len;
    unsigned char *mask;
    double        *values;
} XIValuatorState;

typedef struct {
    int           type;
    unsigned long serial;
    Bool          send_event;
    Display       *display;
    int           extension;
    int           evtype;
    Time          time;
    int           deviceid;
    int           sourceid;
    int           detail;
    int           flags;
    XIValuatorState valuators;
    double        *raw_values;
} XIRawEvent;

extern Status XIQueryVersion(Display *dpy, int *major_inout, int *minor_inout);
extern int XISelectEvents(Display *dpy, Window win, XIEventMask *masks, int num_masks);
#endif

#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t keep_running = 1;

static void handle_signal(int sig) {
    (void)sig;
    keep_running = 0;
}

static int64_t monotonic_ms(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) {
        return 0;
    }
    return (int64_t)ts.tv_sec * 1000 + (int64_t)(ts.tv_nsec / 1000000);
}

static void spawn_detached(const char *cmd) {
    pid_t pid = fork();
    if (pid == 0) {
        setsid();
        execl("/bin/sh", "sh", "-c", cmd, (char *)NULL);
        _exit(127);
    }
}

static int x11_ignore_errors(Display *dpy, XErrorEvent *err) {
    (void)dpy;
    (void)err;
    return 0;
}

int main(int argc, char **argv) {
    const char *command = "xfce4-panel --plugin-event=desert-app:popup:bool:true";
    int64_t timeout_ms = 650;
    int once_mode = 0;
    int self_test = 0;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--command") == 0 && i + 1 < argc) {
            command = argv[++i];
        } else if (strcmp(argv[i], "--timeout-ms") == 0 && i + 1 < argc) {
            timeout_ms = strtoll(argv[++i], NULL, 10);
            if (timeout_ms <= 0 || timeout_ms > 5000) {
                timeout_ms = 650;
            }
        } else if (strcmp(argv[i], "--once") == 0) {
            once_mode = 1;
        } else if (strcmp(argv[i], "--self-test") == 0) {
            self_test = 1;
        } else if (strcmp(argv[i], "--help") == 0 || strcmp(argv[i], "-h") == 0) {
            printf("Usage: %s [--command CMD] [--timeout-ms MS] [--once] [--self-test]\n", argv[0]);
            return 0;
        }
    }

    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = handle_signal;
    sigaction(SIGINT, &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);

    struct sigaction sa_chld;
    memset(&sa_chld, 0, sizeof(sa_chld));
    sa_chld.sa_handler = SIG_IGN;
    sa_chld.sa_flags = SA_NOCLDWAIT;
    sigaction(SIGCHLD, &sa_chld, NULL);

    Display *dpy = XOpenDisplay(NULL);
    if (!dpy) {
        fprintf(stderr, "raport-super-key: cannot open X11 display\n");
        return 1;
    }
    XSetErrorHandler(x11_ignore_errors);

    int xi_opcode = 0, xi_event = 0, xi_error = 0;
    if (!XQueryExtension(dpy, "XInputExtension", &xi_opcode, &xi_event, &xi_error)) {
        fprintf(stderr, "raport-super-key: XInputExtension unavailable\n");
        XCloseDisplay(dpy);
        return 1;
    }

    int major = 2, minor = 0;
    if (XIQueryVersion(dpy, &major, &minor) != Success) {
        fprintf(stderr, "raport-super-key: XI2 v2.0 unavailable\n");
        XCloseDisplay(dpy);
        return 1;
    }

    unsigned char mask_bytes[(XI_LASTEVENT + 7) / 8];
    memset(mask_bytes, 0, sizeof(mask_bytes));
    XISetMask(mask_bytes, XI_RawKeyPress);
    XISetMask(mask_bytes, XI_RawKeyRelease);
    XISetMask(mask_bytes, XI_RawButtonPress);

    XIEventMask evmask;
    evmask.deviceid = XIAllMasterDevices;
    evmask.mask_len = (int)sizeof(mask_bytes);
    evmask.mask = mask_bytes;

    Window root = DefaultRootWindow(dpy);
    XISelectEvents(dpy, root, &evmask, 1);
    XSelectInput(dpy, root, StructureNotifyMask);
    XFlush(dpy);

    KeyCode super_l = XKeysymToKeycode(dpy, XK_Super_L);
    KeyCode super_r = XKeysymToKeycode(dpy, XK_Super_R);

    if (self_test) {
        printf("raport-super-key: XInput2 v%d.%d ready (Super_L=%u, Super_R=%u)\n",
               major, minor, (unsigned)super_l, (unsigned)super_r);
        fflush(stdout);
        XCloseDisplay(dpy);
        return 0;
    }

    int super_down = 0;
    int tap_armed = 0;
    KeyCode active_super = 0;
    int64_t press_ms = 0;
    int64_t last_fire_ms = 0;

    while (keep_running) {
        XEvent ev;
        XNextEvent(dpy, &ev);

        if (ev.type == MappingNotify) {
            XRefreshKeyboardMapping(&ev.xmapping);
            super_l = XKeysymToKeycode(dpy, XK_Super_L);
            super_r = XKeysymToKeycode(dpy, XK_Super_R);
            continue;
        }

        if (ev.xcookie.type == GenericEvent &&
            ev.xcookie.extension == xi_opcode &&
            XGetEventData(dpy, &ev.xcookie)) {
            XIRawEvent *raw = (XIRawEvent *)ev.xcookie.data;
            int evtype = ev.xcookie.evtype;
            KeyCode kc = (KeyCode)raw->detail;
            int is_super = ((super_l != 0 && kc == super_l) ||
                            (super_r != 0 && kc == super_r));

            if (evtype == XI_RawKeyPress) {
                if (is_super) {
                    if (!super_down) {
                        super_down = 1;
                        tap_armed = 1;
                        active_super = kc;
                        press_ms = monotonic_ms();
                    }
                } else {
                    tap_armed = 0;
                }
            } else if (evtype == XI_RawButtonPress) {
                tap_armed = 0;
            } else if (evtype == XI_RawKeyRelease) {
                if (is_super && super_down && kc == active_super) {
                    int64_t now_ms = monotonic_ms();
                    int should_fire = tap_armed &&
                                      (now_ms - press_ms <= timeout_ms) &&
                                      (now_ms - last_fire_ms >= 120);
                    super_down = 0;
                    tap_armed = 0;
                    active_super = 0;
                    if (should_fire) {
                        last_fire_ms = now_ms;
                        spawn_detached(command);
                        if (once_mode) {
                            XFreeEventData(dpy, &ev.xcookie);
                            break;
                        }
                    }
                }
            }
            XFreeEventData(dpy, &ev.xcookie);
        }
    }

    XCloseDisplay(dpy);
    return 0;
}
