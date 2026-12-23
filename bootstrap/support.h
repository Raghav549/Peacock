#include <math.h>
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
