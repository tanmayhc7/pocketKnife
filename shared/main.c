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

static id str(const char *s) { id r = M1(id, C("NSString"), "stringWithUTF8String:", const char *, s); return r ? r : M1(id, C("NSString"), "stringWithUTF8String:", const char *, "?"); }
static const char *cstr(id s) { return M0(const char *, s, "UTF8String"); }

/* native -> page. Data is percent-encoded so it can never be read as code. */
static void js(const char *kind, const char *data) {
    size_t n = strlen(data);
    char *out = malloc(n * 3 + strlen(kind) + 64), *p = out;
    p += sprintf(p, "PK.native('%s','", kind);
    for (size_t i = 0; i < n; i++) {
        unsigned char c = data[i];
        if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')) *p++ = c;
        else p += sprintf(p, "%%%02X", c);
    }
    strcpy(p, "')");
    M2(void, webview, "evaluateJavaScript:completionHandler:", id, str(out), void *, NULL);
    free(out);
}

/* Messages are "<job id>|<text>". Ids come from the page and are numbers. */
typedef struct { char kind[8]; char *data; } Event;
static void deliver(void *v) { Event *e = v; js(e->kind, e->data); free(e->data); free(e); }
static void send(const char *kind, const char *id_, const char *text) {
    Event *e = malloc(sizeof *e);
    snprintf(e->kind, sizeof e->kind, "%s", kind);
    e->data = malloc(strlen(id_) + strlen(text) + 2);
    sprintf(e->data, "%s|%s", id_, text);
    dispatch_async_f(&_dispatch_main_q, e, deliver);
}

#define SLOTS 8
typedef struct { volatile pid_t pid; int fd; char id[16]; } Job;
static Job jobs[SLOTS];

static void *pump(void *v) {
    Job *job = v;
    char buf[4096], *line = malloc(8192);
    size_t len = 0, cap = 8192;
    ssize_t n;
    while ((n = read(job->fd, buf, sizeof buf)) > 0)
        for (ssize_t i = 0; i < n; i++) {
            if (buf[i] == '\n') { line[len] = 0; if (len) send("line", job->id, line); len = 0; continue; }
            if (len + 2 > cap) line = realloc(line, cap *= 2);
            line[len++] = buf[i];
        }
    if (len) { line[len] = 0; send("line", job->id, line); }
    free(line);
    close(job->fd);
    int st = 0;
    waitpid(job->pid, &st, 0);
    char code[16];
    snprintf(code, sizeof code, "%d", WIFEXITED(st) ? WEXITSTATUS(st) : 130);
    send("done", job->id, code);
    job->pid = 0;
    return NULL;
}

static void finish(const char *id_, const char *error, int code) {
    char c[16];
    if (error) send("line", id_, error);
    snprintf(c, sizeof c, "%d", code);
    send("done", id_, c);
}

/* The only program the page can start is this app's own backend.py. */
static void run(const char *id_, const char *action, const char *json) {
    const char *pythons[] = {"/opt/homebrew/bin/python3", "/usr/local/bin/python3", "/usr/bin/python3"};
    const char *py = NULL;
    for (int i = 0; i < 3 && !py; i++) if (!access(pythons[i], X_OK)) py = pythons[i];
    Job *job = NULL;
    for (int i = 0; i < SLOTS && !job; i++) if (!jobs[i].pid) job = &jobs[i];
    if (!py) { finish(id_, "{\"type\":\"error\",\"text\":\"Python 3 not found. In Terminal run: brew install python\"}", 1); return; }
    if (!job) { finish(id_, "{\"type\":\"error\",\"text\":\"Too many tasks are running\"}", 1); return; }
    char script[2048];
    snprintf(script, sizeof script, "%s/backend.py", cstr(M0(id, M0(id, C("NSBundle"), "mainBundle"), "resourcePath")));
    int fd[2];
    if (pipe(fd)) { finish(id_, NULL, 1); return; }
    fcntl(fd[0], F_SETFD, FD_CLOEXEC);
    posix_spawn_file_actions_t fa;
    posix_spawn_file_actions_init(&fa);
    posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0);
    posix_spawn_file_actions_adddup2(&fa, fd[1], 1);
    posix_spawn_file_actions_adddup2(&fa, fd[1], 2);
    posix_spawn_file_actions_addclose(&fa, fd[1]);
    posix_spawnattr_t at;
    posix_spawnattr_init(&at);
    posix_spawnattr_setflags(&at, POSIX_SPAWN_SETPGROUP);
    posix_spawnattr_setpgroup(&at, 0);
    char *argv[] = {(char *)py, "-u", "-B", script, (char *)action, (char *)json, NULL};
    pid_t pid;
    int err = posix_spawn(&pid, py, &fa, &at, argv, environ);
    posix_spawn_file_actions_destroy(&fa);
    posix_spawnattr_destroy(&at);
    close(fd[1]);
    if (err) { close(fd[0]); finish(id_, strerror(err), 1); return; }
    job->pid = pid;
    job->fd = fd[0];
    snprintf(job->id, sizeof job->id, "%s", id_);
    pthread_t t;
    pthread_create(&t, NULL, pump, job);
    pthread_detach(t);
}

static void stopAll(void) { for (int i = 0; i < SLOTS; i++) if (jobs[i].pid > 0) kill(-jobs[i].pid, SIGTERM); }

static void *reap(void *v) { waitpid((pid_t)(long)v, NULL, 0); return NULL; }

/* Notification text is passed as an argument, so it is never read as script. */
static void notify(const char *text) {
    char *argv[] = {"/usr/bin/osascript", "-e", "on run argv",
        "-e", "display notification (item 1 of argv) with title \"pocketKnife\" sound name \"Glass\"",
        "-e", "end run", "--", (char *)text, NULL};
    pid_t pid;
    pthread_t t;
    if (!posix_spawn(&pid, argv[0], NULL, NULL, argv, environ) && !pthread_create(&t, NULL, reap, (void *)(long)pid))
        pthread_detach(t);
}

static void pick(const char *id_, int dir) {
    id p = M0(id, C("NSOpenPanel"), "openPanel");
    M1(void, p, "setCanChooseDirectories:", BOOL, dir);
    M1(void, p, "setCanChooseFiles:", BOOL, !dir);
    M1(void, p, "setAllowsMultipleSelection:", BOOL, 1);
    M1(void, p, "setCanCreateDirectories:", BOOL, 1);
    if (M0(long, p, "runModal") != 1) { finish(id_, NULL, 1); return; }
    id urls = M0(id, p, "URLs");
    for (unsigned long i = 0, n = M0(unsigned long, urls, "count"); i < n; i++)
        send("line", id_, cstr(M0(id, M1(id, urls, "objectAtIndex:", unsigned long, i), "path")));
    finish(id_, NULL, 0);
}

static void onMessage(id self, SEL _c, id ucc, id message) {
    id body = M0(id, message, "body");
    unsigned long n = M0(unsigned long, body, "count");
    if (!n) return;
    #define ARG(i) cstr(M1(id, body, "objectAtIndex:", unsigned long, (unsigned long)(i)))
    const char *cmd = ARG(0);
    if (!strcmp(cmd, "run") && n > 3) run(ARG(1), ARG(2), ARG(3));
    else if (!strcmp(cmd, "cancel") && n > 1) {
        const char *want = ARG(1);
        for (int i = 0; i < SLOTS; i++) if (jobs[i].pid > 0 && !strcmp(jobs[i].id, want)) kill(-jobs[i].pid, SIGTERM);
    } else if (!strcmp(cmd, "pick") && n > 2) pick(ARG(1), !strcmp(ARG(2), "dir"));
    else if (!strcmp(cmd, "notify") && n > 1) notify(ARG(1));
    else if (!strcmp(cmd, "reveal") && n > 1) {
        const char *p = ARG(1);
        if (access(p, F_OK)) return;
        id url = M1(id, C("NSURL"), "fileURLWithPath:", id, str(p)); /* selects in Finder, never opens */
        M1(void, M0(id, C("NSWorkspace"), "sharedWorkspace"), "activateFileViewerSelectingURLs:", id, M1(id, C("NSArray"), "arrayWithObject:", id, url));
    } else if (!strcmp(cmd, "copy") && n > 1) {
        id pb = M0(id, C("NSPasteboard"), "generalPasteboard");
        M0(long, pb, "clearContents");
        M2(BOOL, pb, "setString:forType:", id, str(ARG(1)), id, str("public.utf8-plain-text"));
    }
}

static BOOL closeQuits(id self, SEL _c, id app) { return 1; }
static void willQuit(id self, SEL _c, id note) { stopAll(); }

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
    char path[3000];
    snprintf(path, sizeof path, "/opt/homebrew/bin:/usr/local/bin:%s/.local/bin:/opt/local/bin:/usr/bin:/bin:/usr/sbin:/sbin", getenv("HOME") ? getenv("HOME") : "/tmp");
    setenv("PATH", path, 1);
    setenv("PYTHONUNBUFFERED", "1", 1);
    setenv("PYTHONIOENCODING", "utf-8", 1);
    chdir(getenv("HOME") ? getenv("HOME") : "/tmp");

    M0(id, M0(id, C("NSAutoreleasePool"), "alloc"), "init");
    id app = M0(id, C("NSApplication"), "sharedApplication");
    M1(BOOL, app, "setActivationPolicy:", long, 0);

    Class cls = allocPair(getClass("NSObject"), "PKDelegate", 0);
    addMethod(cls, sel("userContentController:didReceiveScriptMessage:"), (void *)onMessage, "v@:@@");
    addMethod(cls, sel("applicationShouldTerminateAfterLastWindowClosed:"), (void *)closeQuits, "c@:@");
    addMethod(cls, sel("applicationWillTerminate:"), (void *)willQuit, "v@:@");
    regPair(cls);
    id delegate = M0(id, M0(id, (id)cls, "alloc"), "init");
    M1(void, app, "setDelegate:", id, delegate);

    const char *name = cstr(M1(id, M0(id, M0(id, C("NSBundle"), "mainBundle"), "infoDictionary"), "objectForKey:", id, str("CFBundleName")));
    id bar = M0(id, M0(id, C("NSMenu"), "alloc"), "init");
    id m = submenu(bar, name);
    item(m, "Hide", "hide:", "h");
    item(m, "Quit", "terminate:", "q");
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
    M1(void, win, "setTitle:", id, str(name));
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
