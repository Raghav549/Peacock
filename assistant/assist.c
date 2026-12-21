/* Local line model. Input is UTF-8 source through the cursor. */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
typedef struct { const char *prior, *line; int frequency; } Entry;
static const Entry model[] = {
#include "model.inc"
};
#include "neural.h"
static char source[262145];
static char answer[524289];
static size_t written;
static void append_answer(const char *s,size_t n) {
    if(n > sizeof answer - 1 - written) return;
    memcpy(answer+written,s,n);
    written+=n;
    answer[written]=0;
}
static void suggestion(const char *line) {
    append_answer(line,strlen(line));
    append_answer("\n",1);
}
static char *trim(char *s) {
    s += strspn(s, " \t\r");
    size_t n = strlen(s);
    while (n && strchr(" \t\r", s[n-1])) s[--n] = 0;
    return s;
}
static void predict(char *s) {
    char *previous = "";
    for (char *p; (p=strchr(s, '\n')); s=p+1) {
        *p = 0;
        char *line = trim(s);
        if (*line) previous = line;
    }
    s = trim(s);
    size_t n = strlen(s);
    char generated[WINDOW*4+1];
    int fresh = n && generate(s,generated);
    const char *best[3] = {0};
    int scores[3] = {0};
    for (size_t k=0; k<sizeof model/sizeof *model; ++k) {
        Entry e = model[k];
        if (*e.prior && strcmp(e.prior, previous)) continue;
        if (strncmp(e.line,s,n) || !e.line[n]) continue;
        int score = e.frequency + (*e.prior ? 1000000 : 0);
        // Use neural agreement to rank observed lines. Raw generation
        // can include invalid syntax and is exposed separately.
        if (fresh) {
            size_t j=n;
            while (generated[j] && generated[j]==e.line[j]) j++;
            score += (int)(j-n)*4;
        }
        int end = 3;
        for (int j=0;j<3;j++) if (best[j] && !strcmp(best[j],e.line)) end=j;
        for (int j=0;j<3 && j<=end;j++) {
            if (score <= scores[j]) continue;
            for (int l=end<3?end:2;l>j;l--) {
                scores[l]=scores[l-1]; best[l]=best[l-1];
            }
            scores[j]=score; best[j]=e.line;
            break;
        }
    }
    for (int j=0;j<3 && best[j];j++) suggestion(best[j]);
}

/* Conservative line edits only. Preserve quoted strings and comments. */
static void repair(char *s) {
    static const char *const starts[] = {"स्थापय ", "मुद्रय(", "प्रत्यानय ", "निश्चिनु ", "क्षिप "};
    int depth=0, parens=0;
    while (*s) {
        char *end=strchr(s,'\n');
        if (!end) end=s+strlen(s);
        char *start=s+strspn(s," \t");
        int candidate=0, quote=0, unsafe=depth || parens;
        for (size_t j=0;j<sizeof starts/sizeof *starts;j++)
            if (!strncmp(start,starts[j],strlen(starts[j]))) candidate=1;
        char *p=s;
        for (;p<end;p++) {
            if (depth) {
                if (!strncmp(p,"/*",2)) { depth++; p++; }
                else if (!strncmp(p,"*/",2)) { depth--; p++; }
            } else if (quote) {
                if (*p=='\\' && p+1<end) p++;
                else if (*p=='"') quote=0;
            } else if (!strncmp(p,"//",2)) break;
            else if (!strncmp(p,"/*",2)) { depth++; p++; unsafe=1; }
            else if (*p=='"') quote=1;
            else if (*p=='(') parens++;
            else if (*p==')') parens--;
            else if (*p=='{' || *p=='}' || *p==';') unsafe=1;
        }
        while (p>s && strchr(" \t\r",p[-1])) p--;
        append_answer(s,(size_t)(p-s));
        if (candidate && !unsafe && !quote && !parens && p>start &&
            !strchr("=,+-*/%.[",p[-1])) append_answer(";",1);
        if (*end) end++;
        append_answer(p,(size_t)(end-p));
        s=end;
    }
}
static void neural_line(char *text) {
    char *last=strrchr(text,'\n');
    char line[WINDOW*4+1];
    if (generate(trim(last?last+1:text),line)) suggestion(line);
}
#ifndef PEACOCK_MCP
int main(int argc,char **argv) {
#ifdef _WIN32
    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
#endif
    if (argc!=2) return 2;
    size_t n=fread(source,1,sizeof source,stdin);
    if (n==sizeof source || ferror(stdin) || memchr(source,0,n)) return 2;
    if (!strcmp(argv[1],"suggest")) predict(source);
    else if (!strcmp(argv[1],"fix")) repair(source);
    else if (!strcmp(argv[1],"neural")) neural_line(source);
    else return 2;
    fwrite(answer,1,written,stdout);
    return 0;
}
#endif
