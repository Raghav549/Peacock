/* File access is active only while the trusted seed compiles a named source.
 * PEACOCK chooses imports. Guest execution sees virtual files only. */
#include <stdlib.h>
#include <errno.h>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shellapi.h>
static wchar_t *wide_path(const char *s) {
    int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s,-1,NULL,0);
    wchar_t *p=n ? malloc((size_t)n*sizeof *p) : NULL;
    if (!p || !MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s,-1,p,n))
        p_fail("PE4002","invalid file name");
    return p;
}
static char *utf8_arg(const wchar_t *s) {
    int n=WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,s,-1,NULL,0,NULL,NULL);
    char *p=n ? malloc(n) : NULL;
    if (!p || !WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,s,-1,p,n,NULL,NULL))
        p_fail("PE4002","invalid argument");
    return p;
}
static FILE *open_input(const char *s,int module) {
    wchar_t *path=wide_path(s);
    if (module) {
        DWORD flags=GetFileAttributesW(path);
        if (flags!=INVALID_FILE_ATTRIBUTES && (flags & (FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY)))
            p_fail("PE4002","expected regular module file");
    }
    FILE *f=_wfopen(path,L"rb");
    free(path);
    return f;
}
#else
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
static FILE *open_input(const char *s,int module) {
    if (!module) return fopen(s,"rb");
    int fd=open(s,O_RDONLY|O_NOFOLLOW|O_NONBLOCK);
    if (fd<0) return NULL;
    struct stat info;
    if (fstat(fd,&info) || !S_ISREG(info.st_mode)) p_fail("PE4002","expected regular module file");
    FILE *f=fdopen(fd,"rb");
    if (!f) close(fd);
    return f;
}
#endif

static const char *source_dir;
static size_t dir_len, source_bytes;
static void select_source(const char *path) {
    source_dir=path;
    for (size_t i=0;path[i];++i)
        if (path[i]=='/'
#ifdef _WIN32
            || path[i]=='\\'
#endif
        ) dir_len=i+1;
}

static PValue read_module(PString *key) {
    static char data[INPUT_LIMIT+1];
    size_t i=1;
    while (i<key->length) {
        unsigned cp=decode(key->data,key->length,&i);
        if (cp!='_' && (cp<0x900 || cp>0x97f)) p_fail("PE4002","invalid module name");
    }
    if (key->length>250) p_fail("PE4002","module name too long");
    char *path=p_alloc(dir_len+key->length+64);
    memcpy(path,source_dir,dir_len);
    char *relative=path+dir_len;
    snprintf(relative,key->length+64,"%.*s.सूत्र",(int)key->length-1,key->data+1);
    FILE *f=open_input(path,1);
    if (!f && errno==ENOENT) {
        strcpy(relative,"peacock_modules");
#ifdef _WIN32
        wchar_t *folder=wide_path(path);
        DWORD flags=GetFileAttributesW(folder);
        free(folder);
        if (flags!=INVALID_FILE_ATTRIBUTES && (flags & FILE_ATTRIBUTE_REPARSE_POINT))
            p_fail("PE4002","linked module directory");
#else
        struct stat info;
        if (!lstat(path,&info) && !S_ISDIR(info.st_mode)) p_fail("PE4002","invalid module directory");
#endif
        snprintf(relative,key->length+64,"peacock_modules/%.*s.सूत्र",(int)key->length-1,key->data+1);
        f=open_input(path,1);
    }
    if (!f) return p_cstring("");
    size_t n=fread(data,1,INPUT_LIMIT-source_bytes+1,f);
    int failed=ferror(f);
    fclose(f);
    if (failed || n>INPUT_LIMIT-source_bytes) p_fail("PE4002","module read error or source limit exceeded");
    source_bytes+=n;
    i=0;
    while (i<n) decode(data,n,&i);
    size_t bom=n>=3 && !memcmp(data,"\xef\xbb\xbf",3) ? 3 : 0;
    return p_string(data+bom,n-bom);
}

/* Destinations come exclusively from the CLI, never from guest strings. */
#ifdef _WIN32
#include <sys/stat.h>
#endif
static const char *out_path, *frame_prefix;
static int frame_number,click_pending,click_x,click_y;
static PValue write_document(PValue value,int frame) {
    const char *path=frame ? frame_prefix : out_path;
    if (!path || !*path) p_fail("PE4002",frame ? "provide --frames PREFIX" : "provide --output FILE");
    int text=value.type==P_STRING;
    if (frame) {
        if (++frame_number>32) p_fail("PE4003","frame limit exceeded");
        size_t n=strlen(path)+32;
        char *s=p_alloc(n);
        snprintf(s,n,"%s-%03d.%s",path,frame_number,text?"html":"png");
        path=s;
    }
    PString *str=text ? value.as.string : NULL;
    PList *bytes=text ? NULL : p_require_list(value,"expected bytes");
    size_t n=text ? str->length : bytes->length;
    if (n>8388608) p_fail("PE4003","document too large");
    char *buf=text ? str->data : p_alloc(n+1);
    if (!text) for (size_t i=0;i<n;i++) {
        int64_t b=p_require_int(bytes->items[i],"expected byte");
        if (b<0 || b>255) p_fail("PE4002","invalid byte");
        buf[i]=(char)(unsigned char)b;
    }
#ifdef _WIN32
    wchar_t *wide=wide_path(path);
    int fd=_wopen(wide,_O_WRONLY|_O_CREAT|_O_EXCL|_O_BINARY,_S_IREAD|_S_IWRITE);
    free(wide);
    FILE *f=fd<0 ? NULL : _fdopen(fd,"wb");
#else
    FILE *f=fopen(path,"wbx");
#endif
    if (!f) p_fail("PE4002","cannot create output (use a new path)");
    size_t written=fwrite(buf,1,n,f);
    if (fclose(f) || written!=n) p_fail("PE4002","output write failed");
    return p_unit();
}
