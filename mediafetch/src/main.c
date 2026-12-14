/* MediaFetch: a WKWebView window plus a small process runner, using the ObjC runtime through dlopen. */
#include <dlfcn.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

typedef void *id, *SEL, *Class;
typedef signed char BOOL;
typedef struct { double x, y, w, h; } Rect;
typedef struct { double w, h; } Size;
extern char **environ;
extern struct dispatch_queue_s _dispatch_main_q;
void dispatch_async_f(struct dispatch_queue_s *, void *, void (*)(void *));

static Class (*getClass)(const char *);
static SEL (*sel)(const char *);
static void *msg;
static Class (*allocPair)(Class, const char *, size_t);
static void (*regPair)(Class);
static BOOL (*addMethod)(Class, SEL, void *, const char *);

#define C(n) ((id)getClass(n))
#define M0(r, o, s) ((r (*)(id, SEL))msg)((o), sel(s))
#define M1(r, o, s, t1, a) ((r (*)(id, SEL, t1))msg)((o), sel(s), (a))
#define M2(r, o, s, t1, a, t2, b) ((r (*)(id, SEL, t1, t2))msg)((o), sel(s), (a), (b))
#define M3(r, o, s, t1, a, t2, b, t3, c) ((r (*)(id, SEL, t1, t2, t3))msg)((o), sel(s), (a), (b), (c))

static id webview;
static volatile pid_t child = 0;
static volatile int cancelled = 0;
static volatile pid_t probe = 0; /* preview / version lookups run beside a download */

static id str(const char *s) { id r = M1(id, C("NSString"), "stringWithUTF8String:", const char *, s); return r ? r : M1(id, C("NSString"), "stringWithUTF8String:", const char *, "?"); }
static const char *cstr(id s) { return M0(const char *, s, "UTF8String"); }

/* native -> page. Data is percent-encoded so it can never be read as code. */
static void js(const char *kind, const char *data) {
    size_t n = strlen(data);
    char *out = malloc(n * 3 + strlen(kind) + 32), *p = out;
    p += sprintf(p, "onNative('%s','", kind);
    for (size_t i = 0; i < n; i++) {
        unsigned char c = data[i];
        if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')) *p++ = c;
        else p += sprintf(p, "%%%02X", c);
    }
    strcpy(p, "')");
    M2(void, webview, "evaluateJavaScript:completionHandler:", id, str(out), void *, NULL);
    free(out);
}

typedef struct { char kind[8]; char *data; } Event;
static void deliver(void *v) { Event *e = v; js(e->kind, e->data); free(e->data); free(e); }
static void post(const char *kind, const char *data) {
    Event *e = malloc(sizeof *e);
    snprintf(e->kind, sizeof e->kind, "%s", kind);
    e->data = strdup(data);
    dispatch_async_f(&_dispatch_main_q, e, deliver);
}

static const char *home(void) { const char *h = getenv("HOME"); return h ? h : "/tmp"; }
static void support(char *b, size_t n) { snprintf(b, n, "%s/Library/Application Support/MediaFetch", home()); }

static int find(const char *tool, char *out, size_t n) {
    const char *dirs[] = {"/opt/homebrew/bin", "/usr/local/bin", "~/.local/bin", "~/.deno/bin", "/opt/local/bin", "@", "/usr/bin"};
    for (int i = 0; i < 7; i++) {
        char d[900];
        if (dirs[i][0] == '~') snprintf(d, sizeof d, "%s%s", home(), dirs[i] + 1);
        else if (dirs[i][0] == '@') support(d, sizeof d);
        else snprintf(d, sizeof d, "%s", dirs[i]);
        snprintf(out, n, "%s/%s", d, tool);
        if (access(out, X_OK) == 0) return 1;
    }
    return 0;
}

static void status(void) {
    char p[1024], s[16];
    int y = find("yt-dlp", p, sizeof p), f = find("ffmpeg", p, sizeof p);
    int j = find("deno", p, sizeof p);
    snprintf(s, sizeof s, "%d|%d|%d", y, f, j);
    js("status", s);
}

typedef struct { int fd; pid_t pid; char tag[24]; } Job; /* empty tag = the main job */
static void emit(const Job *job, const char *line) {
    if (!job->tag[0]) { post("log", line); return; }
    char *m = malloc(strlen(line) + sizeof job->tag + 2);
    sprintf(m, "%s|%s", job->tag, line);
    post("pline", m);
    free(m);
}

/* Reads whole lines of any length: preview JSON is one very long line. */
static void *pump(void *v) {
    Job *job = v;
    char buf[4096], *line = malloc(8192);
    size_t len = 0, cap = 8192;
    ssize_t n;
    while ((n = read(job->fd, buf, sizeof buf)) > 0)
        for (ssize_t i = 0; i < n; i++) {
            if (buf[i] == '\n' || buf[i] == '\r') {
                if (len) { line[len] = 0; emit(job, line); len = 0; }
                continue;
            }
            if (len + 2 > cap) line = realloc(line, cap *= 2);
            line[len++] = buf[i];
        }
    if (len) { line[len] = 0; emit(job, line); }
    free(line);
    close(job->fd);
    int st = 0;
    waitpid(job->pid, &st, 0);
    char code[64];
    int rc = WIFEXITED(st) ? WEXITSTATUS(st) : 1;
    if (job->tag[0]) {
        if (probe == job->pid) probe = 0;
        snprintf(code, sizeof code, "%s|%d", job->tag, rc);
        post("pdone", code);
    } else {
        child = 0;
        snprintf(code, sizeof code, "%d", rc);
        post("done", cancelled ? "cancel" : code);
    }
    free(job);
    return NULL;
}

static void failed(const char *tag, const char *why) {
    char b[300];
    if (tag) {
        snprintf(b, sizeof b, "%s|ERROR: %s", tag, why); js("pline", b);
        snprintf(b, sizeof b, "%s|1", tag); js("pdone", b);
    } else { js("log", why); js("done", "1"); }
}

static void launch(const char *path, char **argv, const char *tag) {
    int fd[2];
    if (!tag && child) return;
    if (pipe(fd)) { failed(tag, "could not start"); return; }
    fcntl(fd[0], F_SETFD, FD_CLOEXEC);
    posix_spawn_file_actions_t fa;
    posix_spawn_file_actions_init(&fa);
    posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0);
    posix_spawn_file_actions_adddup2(&fa, fd[1], 1);
    posix_spawn_file_actions_adddup2(&fa, fd[1], 2);
    posix_spawn_file_actions_addclose(&fa, fd[1]);
    posix_spawnattr_t at;
    posix_spawnattr_init(&at);
    posix_spawnattr_setflags(&at, POSIX_SPAWN_SETPGROUP); /* own group, so Cancel also stops ffmpeg */
    posix_spawnattr_setpgroup(&at, 0);
    pid_t pid;
    if (!tag) cancelled = 0;
    int err = posix_spawn(&pid, path, &fa, &at, argv, environ);
    posix_spawn_file_actions_destroy(&fa);
    posix_spawnattr_destroy(&at);
    close(fd[1]);
    if (err) { close(fd[0]); failed(tag, strerror(err)); return; }
    if (tag) probe = pid; else child = pid;
    Job *job = calloc(1, sizeof *job);
    job->fd = fd[0]; job->pid = pid;
    if (tag) snprintf(job->tag, sizeof job->tag, "%s", tag);
    pthread_t t;
    pthread_create(&t, NULL, pump, job);
    pthread_detach(t);
}

static void *reap(void *v) { waitpid((pid_t)(long)v, NULL, 0); return NULL; }

/* Notification text is passed as an argument, so it is never read as script. */
static void notify(const char *text) {
    char *argv[] = {"/usr/bin/osascript", "-e", "on run argv",
        "-e", "display notification (item 1 of argv) with title \"MediaFetch\" sound name \"Glass\"",
        "-e", "end run", "--", (char *)text, NULL};
    pid_t pid;
    pthread_t t;
    if (!posix_spawn(&pid, argv[0], NULL, NULL, argv, environ) && !pthread_create(&t, NULL, reap, (void *)(long)pid))
        pthread_detach(t);
}

/* yt-dlp does not expand "~" in every option, so expand it here. */
static char *expand(const char *a) {
    const char *t = a, *eq;
    if (a[0] == '-' && (eq = strchr(a, '='))) {
        char flag[64];
        snprintf(flag, sizeof flag, "%.*s", (int)(eq - a), a);
        if (strstr(flag, "password") || !strcmp(flag, "--twofactor")) return strdup(a); /* never rewrite a secret */
        t = eq + 1;
    }
    if (t[0] == '~' && t[1] == '/') {
        char *r = malloc(strlen(a) + strlen(home()) + 1);
        sprintf(r, "%.*s%s%s", (int)(t - a), a, home(), t + 1);
        return r;
    }
    return strdup(a);
}

static id panel(int dir) {
    id p = M0(id, C("NSOpenPanel"), "openPanel");
    M1(void, p, "setCanChooseDirectories:", BOOL, dir);
    M1(void, p, "setCanChooseFiles:", BOOL, !dir);
    M1(void, p, "setCanCreateDirectories:", BOOL, 1);
    M1(void, p, "setShowsHiddenFiles:", BOOL, 1);
    if (M0(long, p, "runModal") != 1) return NULL;
    return M0(id, M0(id, p, "URL"), "path");
}

static void onMessage(id self, SEL _c, id ucc, id message) {
    id body = M0(id, message, "body");
    unsigned long n = M0(unsigned long, body, "count");
    if (!n) return;
    #define ARG(i) cstr(M1(id, body, "objectAtIndex:", unsigned long, (unsigned long)(i)))
    const char *cmd = ARG(0);
    if (!strcmp(cmd, "status")) status();
    else if (!strcmp(cmd, "run") || (!strcmp(cmd, "probe") && n > 1)) {
        int isProbe = cmd[0] == 'p';
        const char *tag = isProbe ? ARG(1) : NULL;
        unsigned long first = isProbe ? 2 : 1;
        char exe[1024];
        if (!find("yt-dlp", exe, sizeof exe)) { failed(tag, "yt-dlp not found. Use the download button above."); status(); return; }
        char **argv = calloc(n + 1, sizeof *argv);
        argv[0] = exe;
        unsigned long k = 1;
        for (unsigned long i = first; i < n; i++) {
            const char *prev = i > first ? ARG(i - 1) : "";
            int secret = !strcmp(prev, "-p") || !strcmp(prev, "-2") || !strcmp(prev, "--twofactor") || (prev[0] == '-' && strstr(prev, "password") && !strchr(prev, '='));
            argv[k++] = secret ? strdup(ARG(i)) : expand(ARG(i));
        }
        launch(exe, argv, tag);
        while (--k) free(argv[k]);
        free(argv);
    } else if (!strcmp(cmd, "update")) {
        char exe[1024], real[4096];
        if (!find("yt-dlp", exe, sizeof exe)) { failed(NULL, "yt-dlp not found."); status(); return; }
        if (realpath(exe, real) && strstr(real, "/Cellar/")) { /* Homebrew owns this copy */
            char brew[1024];
            if (!find("brew", brew, sizeof brew)) { failed(NULL, "brew not found."); return; }
            char *argv[] = {brew, "upgrade", "yt-dlp", NULL};
            launch(brew, argv, NULL);
        } else {
            char *argv[] = {exe, "-U", NULL};
            launch(exe, argv, NULL);
        }
    } else if (!strcmp(cmd, "notify") && n > 1) {
        notify(ARG(1));
        M1(long, M0(id, C("NSApplication"), "sharedApplication"), "requestUserAttention:", long, 10);
    } else if (!strcmp(cmd, "reveal") && n > 1) {
        const char *p = ARG(1);
        if (access(p, F_OK)) { js("note", "That file has been moved or deleted."); return; }
        id url = M1(id, C("NSURL"), "fileURLWithPath:", id, str(p)); /* selects it in Finder, never opens it */
        M1(void, M0(id, C("NSWorkspace"), "sharedWorkspace"), "activateFileViewerSelectingURLs:", id, M1(id, C("NSArray"), "arrayWithObject:", id, url));
    } else if (!strcmp(cmd, "install")) {
        char *argv[] = {"/bin/sh", "-c",
            "set -e; d=\"$HOME/Library/Application Support/MediaFetch\"; mkdir -p \"$d\"; "
            "echo 'Downloading the official yt-dlp release...'; "
            "/usr/bin/curl -fL --no-progress-meter -o \"$d/yt-dlp.part\" https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp_macos; "
            "chmod +x \"$d/yt-dlp.part\"; mv \"$d/yt-dlp.part\" \"$d/yt-dlp\"; echo 'yt-dlp installed.'", NULL};
        launch("/bin/sh", argv, NULL);
    } else if (!strcmp(cmd, "cancel")) {
        if (child > 0) { cancelled = 1; kill(-child, SIGTERM); }
    } else if (!strcmp(cmd, "folder")) {
        id p = panel(1);
        if (p) js("folder", cstr(p));
    } else if (!strcmp(cmd, "pick") && n > 2) {
        id p = panel(!strcmp(ARG(1), "dir"));
        if (p) { char b[2048]; snprintf(b, sizeof b, "%s|%s", ARG(2), cstr(p)); js("pick", b); }
    } else if (!strcmp(cmd, "open") && n > 1) {
        char *p = expand(ARG(1));
        struct stat sb;
        if (!stat(p, &sb) && S_ISDIR(sb.st_mode)) /* folders only, never launch a file */
            M1(BOOL, M0(id, C("NSWorkspace"), "sharedWorkspace"), "openURL:", id, M2(id, C("NSURL"), "fileURLWithPath:isDirectory:", id, str(p), BOOL, 1));
        free(p);
    } else if (!strcmp(cmd, "copy") && n > 1) {
        id pb = M0(id, C("NSPasteboard"), "generalPasteboard");
        M0(long, pb, "clearContents");
        M2(BOOL, pb, "setString:forType:", id, str(ARG(1)), id, str("public.utf8-plain-text"));
    }
}

static BOOL closeQuits(id self, SEL _c, id app) { return 1; }
static void willQuit(id self, SEL _c, id note) { if (child > 0) kill(-child, SIGTERM); if (probe > 0) kill(-probe, SIGTERM); }

static id submenu(id bar, const char *title) {
    id item = M0(id, M0(id, C("NSMenuItem"), "alloc"), "init");
    id menu = M1(id, M0(id, C("NSMenu"), "alloc"), "initWithTitle:", id, str(title));
    M1(void, item, "setSubmenu:", id, menu);
    M1(void, bar, "addItem:", id, item);
    return menu;
}
static void item(id menu, const char *title, const char *action, const char *key) {
    M3(id, menu, "addItemWithTitle:action:keyEquivalent:", id, str(title), SEL, sel(action), id, str(key));
}

int main(void) {
    void *objc = dlopen("/usr/lib/libobjc.A.dylib", RTLD_NOW);
    dlopen("/System/Library/Frameworks/Cocoa.framework/Cocoa", RTLD_NOW);
    dlopen("/System/Library/Frameworks/WebKit.framework/WebKit", RTLD_NOW);
    getClass = dlsym(objc, "objc_getClass");
    sel = dlsym(objc, "sel_registerName");
    msg = dlsym(objc, "objc_msgSend");
    allocPair = dlsym(objc, "objc_allocateClassPair");
    regPair = dlsym(objc, "objc_registerClassPair");
    addMethod = dlsym(objc, "class_addMethod");

    /* Apps started from Finder get a bare PATH; add the places ffmpeg and deno live. */
    char path[3000], sup[900];
    support(sup, sizeof sup);
    snprintf(path, sizeof path, "/opt/homebrew/bin:/usr/local/bin:%s/.deno/bin:%s/.local/bin:/opt/local/bin:%s:/usr/bin:/bin:/usr/sbin:/sbin", home(), home(), sup);
    setenv("PATH", path, 1);
    setenv("PYTHONUNBUFFERED", "1", 1);
    setenv("PYTHONIOENCODING", "utf-8", 1);
    chdir(home());

    M0(id, M0(id, C("NSAutoreleasePool"), "alloc"), "init");
    id app = M0(id, C("NSApplication"), "sharedApplication");
    M1(BOOL, app, "setActivationPolicy:", long, 0);

    Class cls = allocPair(getClass("NSObject"), "MFDelegate", 0);
    addMethod(cls, sel("userContentController:didReceiveScriptMessage:"), (void *)onMessage, "v@:@@");
    addMethod(cls, sel("applicationShouldTerminateAfterLastWindowClosed:"), (void *)closeQuits, "c@:@");
    addMethod(cls, sel("applicationWillTerminate:"), (void *)willQuit, "v@:@");
    regPair(cls);
    id delegate = M0(id, M0(id, (id)cls, "alloc"), "init");
    M1(void, app, "setDelegate:", id, delegate);

    id bar = M0(id, M0(id, C("NSMenu"), "alloc"), "init");
    id m = submenu(bar, "MediaFetch");
    item(m, "Hide MediaFetch", "hide:", "h");
    item(m, "Quit MediaFetch", "terminate:", "q");
    m = submenu(bar, "Edit");
    item(m, "Undo", "undo:", "z");
    item(m, "Redo", "redo:", "Z");
    item(m, "Cut", "cut:", "x");
    item(m, "Copy", "copy:", "c");
    item(m, "Paste", "paste:", "v");
    item(m, "Select All", "selectAll:", "a");
    m = submenu(bar, "Window");
    item(m, "Minimize", "performMiniaturize:", "m");
    item(m, "Close", "performClose:", "w");
    M1(void, app, "setMainMenu:", id, bar);

    Rect r = {0, 0, 820, 760};
    id win = ((id (*)(id, SEL, Rect, unsigned long, unsigned long, BOOL))msg)(M0(id, C("NSWindow"), "alloc"),
        sel("initWithContentRect:styleMask:backing:defer:"), r, 15, 2, 0);
    M1(void, win, "setTitle:", id, str("MediaFetch"));
    Size min = {640, 520};
    M1(void, win, "setMinSize:", Size, min);

    id conf = M0(id, M0(id, C("WKWebViewConfiguration"), "alloc"), "init");
    M2(void, M0(id, conf, "userContentController"), "addScriptMessageHandler:name:", id, delegate, id, str("app"));
    webview = ((id (*)(id, SEL, Rect, id))msg)(M0(id, C("WKWebView"), "alloc"), sel("initWithFrame:configuration:"), r, conf);
    M1(void, win, "setContentView:", id, webview);

    id res = M0(id, M0(id, C("NSBundle"), "mainBundle"), "resourcePath");
    id dir = M2(id, C("NSURL"), "fileURLWithPath:isDirectory:", id, res, BOOL, 1);
    id page = M1(id, dir, "URLByAppendingPathComponent:", id, str("index.html"));
    M2(id, webview, "loadFileURL:allowingReadAccessToURL:", id, page, id, dir);

    M0(void, win, "center");
    M1(void, win, "makeKeyAndOrderFront:", id, NULL);
    M1(void, app, "activateIgnoringOtherApps:", BOOL, 1);
    M0(void, app, "run");
    return 0;
}
