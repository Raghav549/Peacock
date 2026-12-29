#ifndef _POSIX_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#endif
#include <math.h>
#include <time.h>
#ifndef _WIN32
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#ifdef __linux__
#include <sys/syscall.h>
#ifdef SYS_getrandom
long syscall(long number, ...);
#endif
#endif
#else
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <bcrypt.h>
#include <sddl.h>
#ifndef SDDL_REVISION_1
#define SDDL_REVISION_1 1
#endif
#include <aclapi.h>
#include <wchar.h>
#ifdef _MSC_VER
#pragma comment(lib, "bcrypt.lib")
#pragma comment(lib, "advapi32.lib")
#endif
#endif
#ifdef PEACOCK_FILE_MODE
#include "source.h"
#include "loopback.h"
#endif
/* Runtime support for PEACOCK explicit throws and the virtual stdin file. */
typedef struct {
    jmp_buf target;
    int stack, calls;
} KHandler;

static KHandler handlers[P_MAX_CALL_DEPTH];
static int handler_count;
static PValue thrown;

static inline void protect(void) {
    if (handler_count == P_MAX_CALL_DEPTH) p_fail("PE4003", "too many active handlers");
    KHandler *frame = &handlers[handler_count++];
    frame->stack = operands.length;
    frame->calls = p_call_depth;
}

/* Only language-level throws are catchable. Host and resource faults stay fatal. */
static inline void raise_value(PValue value) {
    if (!handler_count) {
        p_throw(value);
        return;
    }
    KHandler *frame = &handlers[handler_count - 1];
    thrown = value;
    operands.length = frame->stack;
    p_call_depth = frame->calls;
    longjmp(frame->target, 1);
}

static inline PValue trim_text(PString *s) {
    size_t start = s->length, end = start, pos = 0;
    while (pos < s->length) {
        size_t prev = pos;
        decode(s->data, s->length, &pos);
        PString ch = {.length = pos - prev, .data = s->data + prev};
        if (!(classify(&ch) & 8)) {
            if (start == s->length) start = prev;
            end = pos;
        }
    }
    return p_string(s->data + start, end - start);
}

static inline PValue split_lines(PString *s) {
    PValue list = p_list(0, NULL);
    size_t start = 0, pos = 0;
    while (pos < s->length) {
        size_t prev = pos;
        unsigned cp = decode(s->data, s->length, &pos);
        if ((cp >= 10 && cp <= 13) || (cp >= 28 && cp <= 30) ||
            cp == 133 || cp == 0x2028 || cp == 0x2029) {
            PValue pair[] = {list, p_string(s->data + start, prev - start)};
            p_method("push", 2, pair);
            if (cp == 13 && pos < s->length && s->data[pos] == '\n') ++pos;
            start = pos;
        }
    }
    if (start < pos) {
        PValue pair[] = {list, p_string(s->data + start, pos - start)};
        p_method("push", 2, pair);
    }
    return list;
}

static inline PValue kernel_method(const char *name, int count, PValue *args) {
    if (count == 1 && !strcmp(name, "trim"))
        return trim_text(p_require_string(args[0], "expected string"));
    return p_method(name, count, args);
}

#ifndef PEACOCK_FILTER
#define PEACOCK_FILTER 0
#endif

/* A filter may replace its virtual input, but cannot name or open host files.
 * Its final contents go to stdout only on normal completion. */
static PValue replacement;

/* Operating-system random bytes: the only entropy source for secret keys
 * and nonces.  Linux uses getrandom(2) with /dev/urandom as the same-kernel
 * fallback, other POSIX systems open /dev/urandom, and Windows uses the
 * system-preferred BCrypt generator.  Time, counters and home-made PRNGs are
 * never used; failure is fatal (PE5002), mirroring आधार_यादृच्छिकाष्टकाः. */
static int os_random_bytes(unsigned char *buf, size_t n) {
    size_t done = 0;
#ifdef _WIN32
    if (!n) return 1;
    return BCryptGenRandom(NULL, buf, (ULONG)n, BCRYPT_USE_SYSTEM_PREFERRED_RNG) == 0;
#else
#ifdef SYS_getrandom
    while (done < n) {
        long r = syscall(SYS_getrandom, buf + done, n - done, 0);
        if (r > 0) { done += (size_t)r; continue; }
        if (r < 0 && errno == EINTR) continue;
        break;
    }
    if (done == n) return 1;
#endif
    int fd = open("/dev/urandom", O_RDONLY);
    if (fd < 0) return 0;
    while (done < n) {
        ssize_t r = read(fd, buf + done, n - done);
        if (r > 0) { done += (size_t)r; continue; }
        if (r < 0 && errno == EINTR) continue;
        close(fd);
        return 0;
    }
    close(fd);
    return 1;
#endif
}

#ifdef PEACOCK_FILE_MODE
/* Secret-file operations for file-mode guests, mirroring the native runtime
 * (आधार_गुप्तलेखनम्/गुप्तपठनम्/सञ्चिकालोपः/नामान्तरणम्):
 *  - write: new file only (O_EXCL / CREATE_NEW), mode 0600, parents created
 *  - read: regular file owned by the current user, no group/other access;
 *    on Windows the owner check applies and writes install a protected
 *    owner-only DACL (mode bits have no equivalent there)
 *  - remove/rename: plain unlink / atomic rename
 * The seed filter binary never defines PEACOCK_FILE_MODE, so these stay
 * unavailable there, exactly like fs.read_bytes. */
static char *fs_path_dup(PString *s) {
    char *p = p_alloc(s->length + 1);
    memcpy(p, s->data, s->length);
    p[s->length] = 0;
    return p;
}

#ifndef _WIN32
static void fs_make_parents(char *path) {
    for (char *c = path + 1; *c; c++) {
        if (*c == '/') {
            *c = 0;
            mkdir(path, 0777);
            *c = '/';
        }
    }
}
static int fs_secret_write(const char *path, const unsigned char *buf, size_t n) {
    char *copy = p_alloc(strlen(path) + 1);
    strcpy(copy, path);
    fs_make_parents(copy);
    int fd = open(path, O_WRONLY | O_CREAT | O_EXCL
#ifdef O_NOFOLLOW
                  | O_NOFOLLOW
#endif
                  , 0600);
    if (fd < 0) return 0;
    size_t done = 0;
    while (done < n) {
        ssize_t w = write(fd, buf + done, n - done);
        if (w > 0) { done += (size_t)w; continue; }
        if (w < 0 && errno == EINTR) continue;
        close(fd);
        return 0;
    }
    return close(fd) == 0;
}
static PValue fs_secret_read(const char *path) {
    int fd = open(path, O_RDONLY
#ifdef O_NOFOLLOW
                  | O_NOFOLLOW
#endif
                  );
    if (fd < 0) p_fail("PE5002", "secret file was not opened");
    struct stat st;
    if (fstat(fd, &st) != 0) { close(fd); p_fail("PE5002", "cannot stat secret file"); }
    if (!S_ISREG(st.st_mode)) { close(fd); p_fail("PE5013", "secret file is not a regular file"); }
    if (st.st_mode & 0077) { close(fd); p_fail("PE5013", "secret file is accessible to others (mode 0600 required)"); }
    if (st.st_uid != getuid()) { close(fd); p_fail("PE5013", "secret file owner is not the current user"); }
    if (st.st_size < 0 || (uint64_t)st.st_size > 67108864) { close(fd); p_fail("PE5002", "file exceeds the host limit"); }
    size_t n = (size_t)st.st_size, done = 0;
    unsigned char *buf = p_alloc(n ? n : 1);
    while (done < n) {
        ssize_t r = read(fd, buf + done, n - done);
        if (r > 0) { done += (size_t)r; continue; }
        if (r < 0 && errno == EINTR) continue;
        close(fd);
        p_fail("PE5002", "cannot read secret file");
    }
    close(fd);
    PValue list = p_list(0, NULL);
    for (size_t i = 0; i < n; i++) {
        PValue pair[] = {list, p_int(buf[i])};
        p_method("push", 2, pair);
    }
    return list;
}
static int fs_remove_file(const char *path) { return unlink(path) == 0; }
static int fs_rename_file(const char *oldp, const char *newp) { return rename(oldp, newp) == 0; }
#else
static wchar_t *fs_wide(const char *utf8) {
    size_t cap = 64, len = 0;
    wchar_t *out = p_alloc(sizeof(wchar_t) * cap);
    const unsigned char *p = (const unsigned char *)utf8;
    while (*p) {
        unsigned cp; int extra;
        if (*p < 0x80) { cp = *p; extra = 0; }
        else if ((*p & 0xE0) == 0xC0) { cp = *p & 0x1F; extra = 1; }
        else if ((*p & 0xF0) == 0xE0) { cp = *p & 0x0F; extra = 2; }
        else if ((*p & 0xF8) == 0xF0) { cp = *p & 0x07; extra = 3; }
        else { cp = 0xFFFD; extra = 0; }
        const unsigned char *q = p + 1;
        for (int i = 0; i < extra; i++) {
            if ((*q & 0xC0) != 0x80) { cp = 0xFFFD; extra = i; break; }
            cp = (cp << 6) | (*q & 0x3F); q++;
        }
        p = q;
        if (len + 2 >= cap) {
            cap *= 2;
            wchar_t *bigger = p_alloc(sizeof(wchar_t) * cap);
            memcpy(bigger, out, sizeof(wchar_t) * len);
            out = bigger;
        }
        if (cp >= 0x10000) {
            cp -= 0x10000;
            out[len++] = (wchar_t)(0xD800 + (cp >> 10));
            out[len++] = (wchar_t)(0xDC00 + (cp & 0x3FF));
        } else out[len++] = (wchar_t)cp;
    }
    out[len] = 0;
    return out;
}
static void fs_make_parents_w(wchar_t *path) {
    for (wchar_t *c = path + 1; *c; c++) {
        if (*c == L'/' || *c == L'\\') {
            wchar_t save = *c; *c = 0;
            if (path[0]) CreateDirectoryW(path, NULL);
            *c = save;
        }
    }
}
/* Protected DACL "D:P(A;;FA;;;OW)" resolved dynamically so no extra import
 * library is needed at link time; NULL (default ACL) when unavailable. */
static PSECURITY_DESCRIPTOR fs_secret_descriptor(void) {
    typedef BOOL (WINAPI *ConvertFn)(LPCWSTR, DWORD, PSECURITY_DESCRIPTOR *);
    HMODULE advapi = GetModuleHandleW(L"advapi32.dll");
    PSECURITY_DESCRIPTOR sd = NULL;
    if (advapi) {
        ConvertFn convert = (ConvertFn)(void *)GetProcAddress(advapi, "ConvertStringSecurityDescriptorToSecurityDescriptorW");
        if (convert) convert(L"D:P(A;;FA;;;OW)", SDDL_REVISION_1, &sd);
    }
    return sd;
}
static int fs_secret_write(const char *path, const unsigned char *buf, size_t n) {
    wchar_t *wide = fs_wide(path);
    wchar_t *copy = p_alloc(sizeof(wchar_t) * (wcslen(wide) + 1));
    wcscpy(copy, wide);
    fs_make_parents_w(copy);
    SECURITY_ATTRIBUTES sa;
    PSECURITY_DESCRIPTOR sd = fs_secret_descriptor();
    sa.nLength = sizeof(sa);
    sa.lpSecurityDescriptor = sd;
    sa.bInheritHandle = FALSE;
    HANDLE h = CreateFileW(wide, GENERIC_WRITE, 0, sd ? &sa : NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) return 0;
    size_t done = 0;
    int ok = 1;
    while (done < n) {
        DWORD w = 0;
        if (!WriteFile(h, buf + done, (DWORD)(n - done), &w, NULL) || !w) { ok = 0; break; }
        done += w;
    }
    if (!CloseHandle(h)) ok = 0;
    return ok;
}
static PValue fs_secret_read(const char *path) {
    wchar_t *wide = fs_wide(path);
    HANDLE h = CreateFileW(wide, GENERIC_READ, 0, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) p_fail("PE5002", "secret file was not opened");
    BY_HANDLE_FILE_INFORMATION info;
    if (!GetFileInformationByHandle(h, &info)) { CloseHandle(h); p_fail("PE5002", "cannot stat secret file"); }
    if (info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) { CloseHandle(h); p_fail("PE5013", "secret file is not a regular file"); }
    uint64_t size = ((uint64_t)info.nFileSizeHigh << 32) | info.nFileSizeLow;
    if (size > 67108864) { CloseHandle(h); p_fail("PE5002", "file exceeds the host limit"); }
    PSID owner = NULL;
    if (GetSecurityInfo(h, SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION, &owner, NULL, NULL, NULL, NULL) == ERROR_SUCCESS && owner) {
        HANDLE token = NULL;
        if (OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &token)) {
            DWORD need = 0;
            GetTokenInformation(token, TokenUser, NULL, 0, &need);
            void *buf = p_alloc(need ? need : 1);
            if (need && GetTokenInformation(token, TokenUser, buf, need, &need)) {
                TOKEN_USER *user = (TOKEN_USER *)buf;
                if (!EqualSid(owner, user->User.Sid)) { CloseHandle(token); CloseHandle(h); p_fail("PE5013", "secret file owner is not the current user"); }
            }
            CloseHandle(token);
        }
    }
    size_t n = (size_t)size, done = 0;
    unsigned char *buf = p_alloc(n ? n : 1);
    while (done < n) {
        DWORD r = 0;
        if (!ReadFile(h, buf + done, (DWORD)(n - done), &r, NULL) || !r) { CloseHandle(h); p_fail("PE5002", "cannot read secret file"); }
        done += r;
    }
    CloseHandle(h);
    PValue list = p_list(0, NULL);
    for (size_t i = 0; i < n; i++) {
        PValue pair[] = {list, p_int(buf[i])};
        p_method("push", 2, pair);
    }
    return list;
}
static int fs_remove_file(const char *path) { return DeleteFileW(fs_wide(path)) != 0; }
static int fs_rename_file(const char *oldp, const char *newp) {
    return MoveFileExW(fs_wide(oldp), fs_wide(newp), MOVEFILE_REPLACE_EXISTING) != 0;
}
#endif
#endif

/* Host cwd is a query, not a filesystem capability grant.  Keep the buffer
 * bounded on Windows and grow it on POSIX when ERANGE is reported. */
static inline PValue host_current_directory(void) {
#ifdef _WIN32
    const DWORD capacity = 32768;
    wchar_t *wide = p_alloc((size_t)capacity * sizeof(*wide));
    DWORD length = GetCurrentDirectoryW(capacity, wide);
    if (!length || length >= capacity) p_fail("PE5002", "cannot determine current working directory");
    int bytes = WideCharToMultiByte(CP_UTF8, 0, wide, (int)length, NULL, 0, NULL, NULL);
    if (bytes <= 0) p_fail("PE5002", "cannot encode current working directory");
    char *utf8 = p_alloc((size_t)bytes + 1);
    if (!WideCharToMultiByte(CP_UTF8, 0, wide, (int)length, utf8, bytes, NULL, NULL))
        p_fail("PE5002", "cannot encode current working directory");
    utf8[bytes] = 0;
    return p_string(utf8, (size_t)bytes);
#else
    size_t capacity = 256;
    for (;;) {
        char *buffer = p_alloc(capacity);
        if (getcwd(buffer, capacity)) return p_cstring(buffer);
        int error = errno;
        p_free(buffer);
        if (error != ERANGE || capacity > 1024 * 1024) p_fail("PE5002", "cannot determine current working directory");
        capacity *= 2;
    }
#endif
}

/* Host environment lookup is also a query, not a capability grant: scan the
 * entry environment vector on POSIX and call GetEnvironmentVariableW on
 * Windows.  A missing variable yields the empty string, never an error; a
 * value larger than the bounded buffer is treated the same way, matching the
 * native backend's fixed-window contract. */
static inline PValue host_environment_value(const char *name) {
#ifdef _WIN32
    int wname_units = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, name, -1, NULL, 0);
    if (wname_units <= 0) p_fail("PE5002", "cannot encode environment variable name");
    wchar_t *wname = p_alloc((size_t)wname_units * sizeof(*wname));
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, name, -1, wname, wname_units))
        p_fail("PE5002", "cannot encode environment variable name");
    DWORD capacity = 1024;
    for (;;) {
        wchar_t *wide = p_alloc((size_t)capacity * sizeof(*wide));
        DWORD length = GetEnvironmentVariableW(wname, wide, capacity);
        if (!length) return p_cstring("");  /* missing (ENVVAR_NOT_FOUND) or empty value */
        if (length < capacity) {
            int bytes = WideCharToMultiByte(CP_UTF8, 0, wide, (int)length, NULL, 0, NULL, NULL);
            if (bytes <= 0) p_fail("PE5002", "cannot encode environment variable value");
            char *utf8 = p_alloc((size_t)bytes + 1);
            if (!WideCharToMultiByte(CP_UTF8, 0, wide, (int)length, utf8, bytes, NULL, NULL))
                p_fail("PE5002", "cannot encode environment variable value");
            utf8[bytes] = 0;
            return p_string(utf8, (size_t)bytes);
        }
        if (capacity >= 32768) return p_cstring("");
        capacity *= 2;
    }
#else
    extern char **environ;
    size_t name_length = strlen(name);
    for (char **entry = environ; entry && *entry; ++entry) {
        const char *item = *entry;
        if (!strncmp(item, name, name_length) && item[name_length] == '=') {
            return p_cstring(item + name_length + 1);
        }
    }
    return p_cstring("");
#endif
}

/* Grants are inherited on entry and never copied back to the caller. */
static int compute_scope[P_MAX_CALL_DEPTH+1];
static inline PValue kernel_native(const char *name, int count, PValue *args) {
    if (count==1 && !strcmp(name,"text.bytes")) return p_int(p_require_string(args[0],"text")->length);
#ifdef PEACOCK_FILE_MODE
    if (!strncmp(name,"net.",4)) return loopback(name,count,args);
#endif
    if (count == 2 && !strcmp(name,"integer.xor"))
        return p_int(p_require_int(args[0],"integer") ^ p_require_int(args[1],"integer"));
#ifdef PEACOCK_FILE_MODE
    if (count==1 && (!strcmp(name,"output.file") || !strcmp(name,"output.frame")))
        return write_document(args[0],!strcmp(name,"output.frame"));
    if (count==0 && !strcmp(name,"output.click")) {
        if (!click_pending) return p_list(0,NULL);
        click_pending=0;
        PValue point[]={p_int(click_x),p_int(click_y)};
        return p_list(2,point);
    }
#endif
    if (!strcmp(name,"compute.grant") && !count) {
        compute_scope[p_call_depth]=1;
        return p_unit();
    }
    if (!strcmp(name,"compute.check") && count==1) {
        PString *cap=p_require_string(args[0],"expected capability");
        if (!compute_scope[p_call_depth] || cap->length!=sizeof("गणना")-1 ||
            memcmp(cap->data,"गणना",cap->length)) p_fail("PE4002","missing computation permission");
        return p_unit();
    }
    if (count==0 && !strcmp(name,"process.monotonic_ms")) {
        /* Monotonic millisecond clock for measurement (वज्रचक्र यन्त्रपरीक्षक).
         * CLOCK_MONOTONIC on POSIX, GetTickCount64 on Windows; -1 when the
         * host cannot provide it.  Never used for entropy or security. */
#ifdef _WIN32
        return p_int((int64_t)GetTickCount64());
#else
        struct timespec ts;
        if (clock_gettime(CLOCK_MONOTONIC,&ts)!=0) return p_int(-1);
        return p_int((int64_t)ts.tv_sec*1000 + (int64_t)ts.tv_nsec/1000000);
#endif
    }
    if (count==0 && !strcmp(name,"process.cpu_count")) {
        /* Online logical processor count; -1 when undeterminable. */
#ifdef _WIN32
        SYSTEM_INFO si;
        GetSystemInfo(&si);
        return p_int(si.dwNumberOfProcessors ? (int64_t)si.dwNumberOfProcessors : -1);
#else
        long n=sysconf(_SC_NPROCESSORS_ONLN);
        return p_int(n>0 ? (int64_t)n : -1);
#endif
    }
    if (count==0 && !strcmp(name,"process.cwd")) return host_current_directory();
    if (count==1 && !strcmp(name,"process.env")) return host_environment_value(p_require_string(args[0],"expected string")->data);
    if (count==1 && !strcmp(name,"process.random_bytes")) {
        int64_t n=p_require_int(args[0],"expected integer");
        if (n<0 || n>65536) p_fail("PE4002","random byte count out of range");
        unsigned char *buf=p_alloc(n?n:1);
        if (n && !os_random_bytes(buf,(size_t)n))
            p_fail("PE5002","operating system random source unavailable");
        PValue list=p_list(0,NULL);
        for (int64_t i=0;i<n;i++) {
            PValue pair[]={list,p_int(buf[i])};
            p_method("push",2,pair);
        }
        return list;
    }
#ifdef PEACOCK_FILE_MODE
    if (count==2 && !strcmp(name,"fs.write_secret")) {
        PString *path=p_require_string(args[0],"expected string");
        PList *bytes=p_require_list(args[1],"expected byte list");
        if (bytes->length>67108864) p_fail("PE5002","secret file exceeds the host limit");
        unsigned char *buf=p_alloc(bytes->length?bytes->length:1);
        for (size_t i=0;i<bytes->length;i++) {
            int64_t v=p_require_int(bytes->items[i],"expected byte");
            if (v<0||v>255) p_fail("PE4002","byte value out of range");
            buf[i]=(unsigned char)v;
        }
        if (!fs_secret_write(fs_path_dup(path),buf,bytes->length))
            p_fail("PE5002","secret file was not created (exists or unwritable)");
        return p_unit();
    }
    if (count==1 && !strcmp(name,"fs.read_secret"))
        return fs_secret_read(fs_path_dup(p_require_string(args[0],"expected string")));
    if (count==1 && !strcmp(name,"fs.remove")) {
        if (!fs_remove_file(fs_path_dup(p_require_string(args[0],"expected string"))))
            p_fail("PE5002","cannot remove file");
        return p_unit();
    }
    if (count==2 && !strcmp(name,"fs.rename")) {
        if (!fs_rename_file(fs_path_dup(p_require_string(args[0],"expected string")),
                            fs_path_dup(p_require_string(args[1],"expected string"))))
            p_fail("PE5002","cannot rename file");
        return p_unit();
    }
#endif
    if (!strcmp(name,"fs.read_bytes") || !strcmp(name,"fs.write_bytes"))
        p_fail("PE4002","arbitrary byte file paths unavailable in bootstrap");
    if (count==1 && !strcmp(name,"text.chr")) {
        int64_t x=p_require_int(args[0],"expected integer");
        if (x<0 || x>0x10ffff || (x>=0xd800 && x<=0xdfff)) p_fail("PE4002","invalid scalar");
        unsigned char bytes[4];
        int n=x<128 ? 1 : x<2048 ? 2 : x<65536 ? 3 : 4;
        for (int i=n-1;i>0;i--) { bytes[i]=128|(x&63); x>>=6; }
        bytes[0]=x|(n==1 ? 0 : n==2 ? 192 : n==3 ? 224 : 240);
        return p_string((char *)bytes,n);
    }
    if (count==2 && !strcmp(name,"math.atan2"))
        return p_float(atan2(p_require_float(args[0],"expected decimal"),
                             p_require_float(args[1],"expected decimal")));
    // The seed profile's arithmetic contract, matching the Sūtra runtime
    // (सङ्कलक/आधारगणितम्.सूत्र): same domains, same error classes, same
    // rounding rule.  Results come from the platform libm, so the last few
    // bits may differ from the fdlibm port used by the native bytecode
    // profile; the documented tolerance is a few ulp.
    if (count==0 && !strcmp(name,"math.pi")) return p_float(3.141592653589793);
    if (count==0 && !strcmp(name,"math.e"))  return p_float(2.718281828459045);
    if (count==2 && (!strcmp(name,"math.fmin") || !strcmp(name,"math.fmax"))) {
        double a=p_require_float(args[0],"expected decimal");
        double b=p_require_float(args[1],"expected decimal");
        if (!strcmp(name,"math.fmin")) return p_float(b < a ? b : a);
        return p_float(b > a ? b : a);
    }
    if (count==3 && !strcmp(name,"math.clamp")) {
        double x=p_require_float(args[0],"expected decimal");
        double low=p_require_float(args[1],"expected decimal");
        double high=p_require_float(args[2],"expected decimal");
        double y = x < high ? x : high;
        return p_float(y > low ? y : low);
    }
    if (count==2 && !strcmp(name,"math.pow")) {
        double x=p_require_float(args[0],"expected decimal");
        double y=p_require_float(args[1],"expected decimal");
        if (x == 0.0 && y < 0.0) p_fail("PE4002","math domain error");
        if (x < 0.0 && isfinite(y) && floor(y) != y) p_fail("PE4002","math domain error");
        double r=pow(x,y);
        if (isinf(r) && isfinite(x) && isfinite(y)) p_fail("PE4002","math range error");
        return p_float(r);
    }
    if (count==1 && (!strcmp(name,"math.round") || !strcmp(name,"math.trunc"))) {
        double x=p_require_float(args[0],"expected decimal");
        if (x != x) p_fail("PE4004","cannot convert NaN to पूर्णाङ्क");
        double y = !strcmp(name,"math.trunc") ? trunc(x) : (x < 0.0 ? ceil(x - 0.5) : floor(x + 0.5));
        if (!(y >= -0x1p63 && y < 0x1p63)) p_fail("PE4004","integer conversion overflow");
        return p_int((int64_t)y);
    }
    if (count==1 && !strcmp(name,"math.round_int"))
        return p_int(p_require_int(args[0],"expected integer"));
    if (count==1 && !strcmp(name,"math.abs_int")) {
        int64_t v=p_require_int(args[0],"expected integer");
        if (v == INT64_MIN) p_fail("PE4004","integer overflow in abs()");
        return p_int(v < 0 ? -v : v);
    }
    if (count == 1 && !strcmp(name,"integer")) {
        double x=p_require_float(args[0],"expected decimal");
        if (!(x >= -0x1p63 && x < 0x1p63)) p_fail("PE4002","integer out of range");
        return p_int((int64_t)x);
    }
    if (count == 1 && !strcmp(name,"float"))
        return p_float((double)p_require_int(args[0],"expected integer"));
    if (count == 1 && !strncmp(name,"math.",5)) {
        double x=p_require_float(args[0],"expected decimal");
        if (!strcmp(name,"math.floor") || !strcmp(name,"math.ceil")) {
            double y=!strcmp(name,"math.floor") ? floor(x) : ceil(x);
            if (!(y>=-0x1p63 && y<0x1p63)) p_fail("PE4002","integer out of range");
            return p_int((int64_t)y);
        }
        if (!strcmp(name,"math.fabs")) return p_float(fabs(x));
        if (!strcmp(name,"math.tan")) { if (!isfinite(x)) p_fail("PE4002","math domain error"); return p_float(tan(x)); }
        if (!strcmp(name,"math.log2") && x>0) return p_float(log2(x));
        if (!strcmp(name,"math.sqrt") && x>=0) return p_float(sqrt(x));
        if (!strcmp(name,"math.log") && x>0) return p_float(log(x));
        if (!strcmp(name,"math.sin")) return p_float(sin(x));
        if (!strcmp(name,"math.cos")) return p_float(cos(x));
        if (!strcmp(name,"math.exp") && isfinite(exp(x))) return p_float(exp(x));
        p_fail("PE4002","undefined math operation");
    }
    if (count == 1 && !strcmp(name, "type_name")) {
        switch (args[0].type) {
            case P_UNIT: return p_cstring("एकक");
            case P_BOOL: return p_cstring("सत्यता");
            case P_INT: return p_cstring("पूर्णाङ्क");
            case P_FLOAT: return p_cstring("दशमलव");
            case P_STRING: return p_cstring("अक्षरमाला");
            case P_LIST: return p_cstring("सूची");
            case P_RANGE: return p_cstring("सीमा");
            case P_STRUCT: return p_cstring(args[0].as.record->type_name);
            default: p_fail("PE4999", "unknown type");
        }
    }
    if (count == 1 && !strcmp(name, "text.split_lines"))
        return split_lines(p_require_string(args[0], "expected string"));
    if (PEACOCK_FILTER && count == 1 && !strcmp(name, "print")) return p_unit();
    if (PEACOCK_FILTER && count == 2 && !strcmp(name, "fs.write_text")) {
        PString *path = p_require_string(args[0], "expected virtual path");
        if (path->length != 1 || path->data[0] != '-') p_fail("PE4002", "stdin only");
        p_require_string(args[1], "expected replacement text");
        replacement = args[1];
        return p_unit();
    }
    if (count == 1 && !strcmp(name, "fs.read_text")) {
        PString *path = p_require_string(args[0], "expected virtual name");
        #include "library.inc"
        #include "grammar.inc"
        if (path->length > 1 && path->data[0] == ':') {
#ifdef PEACOCK_FILE_MODE
            if (source_dir) return read_module(path);
#endif
            return p_cstring("");
        }
    }
    PValue value = tokenizer_native(name, count, args);
    if (PEACOCK_FILTER && replacement.type == P_STRING && !strcmp(name, "fs.read_text"))
        return replacement;
    return value;
}
