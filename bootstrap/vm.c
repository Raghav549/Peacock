/* Single-process compiler and VM. The seed's host is reused for UTF-8,
 * value operations and stdin. No external compiler is launched at run time. */
#if defined(__APPLE__)
// Darwin exposes O_NOFOLLOW in its extended file API.
#define _DARWIN_C_SOURCE 1
#elif !defined(_WIN32)
#define _POSIX_C_SOURCE 200809L
#endif
#define PEACOCK_FILE_MODE 1
static int vm_filter;
#define PEACOCK_FILTER vm_filter
#define main seed_main
#include "seed.c"
#undef main
#include <stdlib.h>
#include <errno.h>
#include <math.h>

#define OPS(X) X(BEGIN) X(CALL) X(RETURN) X(LOCAL) X(LOAD) X(STORE) X(DROP) \
 X(FLOAT) X(INT) X(BOOL) X(STRING) X(UNIT) X(DUP) X(DUPPAIR) X(PUT) X(INDEX) \
 X(RANGE) X(FOR) X(NEXT) X(LIST) X(RECORD) X(FIELD) X(SET) X(BINARY) X(UNARY) \
 X(NATIVE) X(METHOD) X(MESSAGE) X(ASSERT) X(THROW) X(TRY) X(CATCH) X(IF) \
 X(ELSE) X(OR) X(AND) X(LOOP) X(GUARD) X(BREAK) X(CONTINUE) X(END) X(ENTRY)
#define ID(x) OP_##x,
#define NAME(x) #x,
enum { OPS(ID) OP_COUNT };
static const char *const opnames[] = { OPS(NAME) };

enum { MAX_CODE = 65536, MAX_FN = 4096, MAX_NEST = 256, MAX_LOCAL = 512 };
typedef struct {
    unsigned char op;
    int n, jump;
    char *text;
    const char **fields;
    PValue literal;
} Instruction;
static Instruction code[MAX_CODE];
static int functions[MAX_FN], count, entry = -1;
static char assembly[P_MAX_OUTPUT + 1];
static size_t used;
static const unsigned char magic[] = {'P','K','B',1};
static void invalid(void) { p_fail("PE4999", "invalid native bytecode"); }

static int capture(const char *bytes, size_t length, void *unused) {
    (void)unused;
    if (length > P_MAX_OUTPUT - used) return 1;
    memcpy(assembly + used, bytes, length);
    used += length;
    return 0;
}

/* Each record is opcode, little-endian uint16 byte count, UTF-8 operand.
 * No machine addresses, native structs or host endianness enter the file. */
static unsigned char image[P_MAX_OUTPUT + 4];
static size_t size;
static void assemble(void) {
    memcpy(image, magic, sizeof magic);
    size = sizeof magic;
    for (char *line = strtok(assembly, "\n"); line; line = strtok(NULL, "\n")) {
        if (*line == '#' || !strncmp(line, "K_DECLARE(", 10)) continue;
        char *arg = strchr(line, '(');
        if (!arg || strncmp(line, "K_", 2)) invalid();
        *arg++ = 0;
        int op = 0;
        while (op < OP_COUNT && strcmp(line + 2, opnames[op])) ++op;
        size_t n = strlen(arg);
        if (op == OP_COUNT || !n || arg[--n] != ')' || n > UINT16_MAX ||
            size + 3 + n > sizeof image) invalid();
        image[size++] = (unsigned char)op;
        image[size++] = (unsigned char)n;
        image[size++] = (unsigned char)(n >> 8);
        memcpy(image + size, arg, n);
        size += n;
    }
}

static char *quoted(char **cursor) {
    char *src = *cursor;
    if (*src++ != '"') invalid();
    char *out = src, *start = out;
    while (*src && *src != '"') {
        char c = *src++;
        if (c == '\\') {
            c = *src++;
            if (c == 'n') c = '\n';
            else if (c == 'r') c = '\r';
            else if (c == 't') c = '\t';
            else if (c != '"' && c != '\\' && c != '?') invalid();
        }
        *out++ = c;
    }
    if (*src != '"') invalid();
    *out = 0;
    *cursor = src + 1;
    return start;
}

static int64_t integer(char **cursor) {
    char *start = *cursor;
    errno = 0;
    long long value = strtoll(start, cursor, 10);
    if (*cursor == start || errno || value < 0) invalid();
    return value;
}

static void operand(Instruction *i, char *s) {
    switch (i->op) {
    case OP_STRING: case OP_FIELD: case OP_SET: case OP_BINARY: case OP_UNARY:
        i->text = quoted(&s);
        if (i->op == OP_STRING) i->literal = p_cstring(i->text);
        break;
    case OP_INT: i->literal = p_int(integer(&s)); break;
    case OP_FLOAT: {
        char *start = s;
        double value = strtod(s, &s);
        if (s == start || !isfinite(value)) invalid();
        i->literal = p_float(value);
        break;
    }
    case OP_NATIVE: case OP_METHOD: case OP_RECORD:
        i->text = quoted(&s);
        if (*s++ != ',') invalid();
        /* fall through */
    case OP_CALL: case OP_BEGIN: case OP_ENTRY: case OP_LOCAL: case OP_STORE:
    case OP_LOAD: case OP_FOR: case OP_CATCH: case OP_LIST: case OP_BOOL: {
        int64_t value = integer(&s);
        int limit = MAX_LOCAL;
        if (i->op == OP_CALL || i->op == OP_BEGIN || i->op == OP_ENTRY) limit = MAX_FN;
        if (i->op == OP_BOOL) limit = 2;
        if (i->op == OP_LIST || i->op == OP_NATIVE || i->op == OP_METHOD ||
            i->op == OP_RECORD) limit = P_MAX_STACK + 1;
        if (value >= limit) invalid();
        i->n = (int)value;
        if (i->op == OP_RECORD) {
            if (!i->n) invalid();
            i->fields = p_alloc(sizeof(*i->fields) * i->n);
            for (int k = 0; k < i->n; ++k) {
                if (*s++ != ',') invalid();
                i->fields[k] = quoted(&s);
            }
        }
        break;
    }
    default: break;
    }
    if (*s) invalid();
}

static void load_image(void) {
    int blocks[MAX_NEST], depth = 0;
    if (size < sizeof magic || memcmp(image, magic, sizeof magic)) invalid();
    for (size_t pos = sizeof magic; pos < size;) {
        if (count >= MAX_CODE || size - pos < 3 || entry >= 0) invalid();
        int pc = count++;
        Instruction *i = &code[pc];
        i->op = image[pos++];
        size_t n = image[pos] | (image[pos+1] << 8);
        pos += 2;
        if (i->op >= OP_COUNT || n > size - pos || memchr(image + pos, 0, n)) invalid();
        char *s = p_alloc(n + 1);
        memcpy(s, image + pos, n);
        s[n] = 0;
        size_t offset = 0;
        while (offset < n) decode(s, n, &offset);
        operand(i, s);
        pos += n;
        if (!depth && i->op != OP_BEGIN && i->op != OP_ENTRY) invalid();
        switch (i->op) {
        case OP_ENTRY:
            if (depth) invalid();
            entry = i->n;
            break;
        case OP_BEGIN:
            if (depth || functions[i->n]) invalid();
            functions[i->n] = pc + 1;
            /* fall through */
        case OP_IF: case OP_OR: case OP_AND: case OP_TRY: case OP_FOR: case OP_LOOP:
            if (depth == MAX_NEST) invalid();
            blocks[depth++] = pc;
            break;
        case OP_ELSE: case OP_CATCH: case OP_END: case OP_NEXT: {
            if (!depth) invalid();
            int open = blocks[--depth];
            Instruction *b = &code[open];
            b->jump = pc + 1;
            if (i->op == OP_ELSE || i->op == OP_CATCH) {
                if (b->op != (i->op == OP_ELSE ? OP_IF : OP_TRY)) invalid();
                blocks[depth++] = pc;
            } else {
                if ((i->op == OP_NEXT) != (b->op == OP_FOR) || b->op == OP_TRY) invalid();
                if (b->op == OP_LOOP || b->op == OP_FOR) i->jump = open + 1;
                if (b->op == OP_BEGIN) i->jump = -1;
            }
            break;
        }
        default: break;
        }
    }
    if (depth || entry < 0 || !functions[entry]) invalid();
    for (int k = 0; k < count; ++k)
        if (code[k].op == OP_CALL && !functions[code[k].n]) invalid();
}

/* Bind the PEACOCK control program to a private operand stack. Calling
 * the controller must not charge guest call depth or consume guest values. */
static PStack control_stack;
static int control_condition(int desired) {
    PValue value=p_pop(&control_stack);
    if (truth(value)!=desired) return 1;
    p_push(&control_stack,value);
    return 0;
}
#define short_circuit control_condition
#define operands control_stack
#undef K_BEGIN
#undef K_DECLARE
#undef K_CALL
#undef K_RETURN
#undef K_ENTRY
#undef PEACOCK_CHECKS
#define K_BEGIN(n) static void control_##n(void) {
#define K_DECLARE(n) static void control_##n(void) __attribute__((unused));
#define K_CALL(n) control_##n();
#define K_RETURN() return;
#define K_ENTRY(n)
#include "control.inc"
#undef operands
#undef short_circuit

_Static_assert(OP_CALL==1 && OP_RETURN==2 && OP_FOR==17 && OP_NEXT==18 &&
    OP_THROW==29 && OP_TRY==30 && OP_CATCH==31 && OP_IF==32 && OP_ELSE==33 &&
    OP_OR==34 && OP_AND==35 && OP_LOOP==36 && OP_GUARD==37 && OP_BREAK==38 &&
    OP_CONTINUE==39 && OP_END==40 && MAX_NEST==256 && P_MAX_CALL_DEPTH==128,
    "PKB control ABI changed");

typedef struct { PValue locals[MAX_LOCAL]; } Frame;
typedef struct { PValue sequence; int64_t index, limit; } Iterator;
static Frame frames[P_MAX_CALL_DEPTH];
static Iterator iterators[MAX_NEST];

static PValue zeros(int n) {
    PValue cells[MAX_NEST*4];
    for (int j=0; j<n; j++) cells[j]=p_int(0);
    return p_list(n,cells);
}

static void execute(void) {
    int pc = functions[entry];
    PValue registers=zeros(4), calls=zeros(3*P_MAX_CALL_DEPTH);
    PValue loops=zeros(3*MAX_NEST), rescues=zeros(4*MAX_NEST);
    PValue *reg=registers.as.list->items;
    operands.length = 0;
    for (;;) {
        p_tick();
        if (pc < 0 || pc >= count) invalid();
        Instruction *i = &code[pc++];
        int depth=(int)reg[0].as.integer;
        int nl=(int)reg[1].as.integer;
        Frame *frame = &frames[depth];
        int target=i->jump, predicate=0;
        PValue error=p_unit();
        switch (i->op) {
        case OP_CALL:
            target=functions[i->n];
            break;
        case OP_RETURN: case OP_TRY: case OP_CATCH: case OP_ELSE:
        case OP_LOOP: case OP_BREAK: case OP_CONTINUE: case OP_END:
            break;
        case OP_IF: case OP_GUARD: predicate=truth(p_pop(&operands)); break;
        case OP_AND: case OP_OR: predicate=short_circuit(i->op==OP_OR); break;
        case OP_THROW: error=p_pop(&operands); break;
        case OP_FOR: {
            if (nl >= MAX_NEST) invalid();
            Iterator *it=&iterators[nl];
            PValue seq=it->sequence=p_pop(&operands);
            it->index=seq.type==P_RANGE ? seq.as.range.start : 0;
            it->limit=seq.type==P_RANGE ? seq.as.range.end : p_len(seq).as.integer;
            break;
        }
        case OP_NEXT:
            if (!nl) invalid();
            predicate=iterators[nl-1].index < iterators[nl-1].limit;
            break;
        case OP_LOCAL: case OP_STORE: frame->locals[i->n] = p_pop(&operands); continue;
        case OP_LOAD:
            if (frame->locals[i->n].type == P_UNINIT) invalid();
            p_push(&operands, frame->locals[i->n]);
            continue;
        case OP_INT: case OP_FLOAT: case OP_STRING: p_push(&operands, i->literal); continue;
        case OP_BOOL: K_BOOL(i->n) continue;
        case OP_UNIT: K_UNIT() continue;
        case OP_DROP: K_DROP() continue;
        case OP_DUP: K_DUP() continue;
        case OP_DUPPAIR: K_DUPPAIR() continue;
        case OP_PUT: K_PUT() continue;
        case OP_INDEX: K_INDEX() continue;
        case OP_RANGE: K_RANGE() continue;
        case OP_LIST: K_LIST(i->n) continue;
        case OP_RECORD:
            p_push(&operands, p_struct(i->text, i->n, i->fields, take_args(i->n)));
            continue;
        case OP_FIELD: K_FIELD(i->text) continue;
        case OP_SET: K_SET(i->text) continue;
        case OP_BINARY: K_BINARY(i->text) continue;
        case OP_UNARY: K_UNARY(i->text) continue;
        case OP_NATIVE: K_NATIVE(i->text, i->n) continue;
        case OP_METHOD: K_METHOD(i->text, i->n) continue;
        case OP_MESSAGE: K_MESSAGE() continue;
        case OP_ASSERT: K_ASSERT() continue;
        default: invalid();
        }

        reg[3]=p_int(operands.length);
        control_stack.length=0;
        p_push(&control_stack,registers);
        p_push(&control_stack,calls);
        p_push(&control_stack,loops);
        p_push(&control_stack,rescues);
        p_push(&control_stack,p_int(i->op));
        p_push(&control_stack,p_int(pc));
        p_push(&control_stack,p_int(target));
        p_push(&control_stack,p_bool(predicate));
        control_0();
        if (control_stack.length!=1) invalid();
        pc=(int)p_require_int(p_pop(&control_stack),"invalid program counter");
        if (pc==-1) {
            if (operands.length!=1 || p_pop(&operands).type!=P_UNIT) invalid();
            return;
        }
        if (pc==-2) p_throw(error);
        if (pc<0 || pc>=count || reg[0].as.integer<0 ||
            reg[0].as.integer>=P_MAX_CALL_DEPTH || reg[1].as.integer<0 ||
            reg[1].as.integer>MAX_NEST) invalid();
        if (i->op==OP_CALL) {
            memset(&frames[reg[0].as.integer],0,sizeof(Frame));
        } else if (i->op==OP_NEXT && predicate) {
            if (!pc || code[pc-1].op!=OP_FOR) invalid();
            Iterator *it=&iterators[nl-1];
            PValue index=p_int(it->index++);
            frame->locals[code[pc-1].n]=it->sequence.type==P_RANGE ?
                index : p_index_get(it->sequence,index);
        } else if (i->op==OP_THROW) {
            if (!pc || code[pc-1].op!=OP_CATCH || reg[3].as.integer>operands.length) invalid();
            operands.length=(int)reg[3].as.integer;
            frames[reg[0].as.integer].locals[code[pc-1].n]=error;
        }
    }
}

static int option(const char *arg,const char *english,const char *sanskrit) {
    return !strcmp(arg,english) || !strcmp(arg,sanskrit);
}

static void inspect_image(void) {
    printf("PKB 1  %zu bytes  %d instructions  entry %d\n",size,count,entry);
    size_t pos=sizeof magic;
    for (int pc=0;pc<count;pc++) {
        size_t n=image[pos+1] | (image[pos+2]<<8);
        printf("%05d  %-9s ",pc,opnames[code[pc].op]);
        fwrite(image+pos+3,1,n,stdout);
        putchar('\n');
        pos+=3+n;
    }
}

int main(int argc, char **argv) {
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
    int nargs=0;
    wchar_t **args=CommandLineToArgvW(GetCommandLineW(),&nargs);
    if (!args || nargs!=argc) return 2;
    for (int i=1;i<argc;i++) argv[i]=utf8_arg(args[i]);
    LocalFree(args);
#endif
    int64_t steps=300000000;
    if (argc>=3 && option(argv[1],"--steps","पदसीमा")) {
        char *end=NULL;
        errno=0;
        long long value=strtoll(argv[2],&end,10);
        if (errno || *end || value<1 || value>2000000000LL) {
            fprintf(stderr,"पदसीमा 1..2000000000\n");
            return 2;
        }
        steps=value;
        argc-=2;
        argv+=2;
    }
    const char *cmd=argc>1 ? argv[1] : "";
    int bootstrap = argc==3 && !strcmp(cmd,"--compile-with");
    int emit = option(cmd,"--emit","सङ्कलय");
    int check = option(cmd,"--check","परीक्षस्व");
    int inspect = option(cmd,"--inspect","निरीक्षस्व");
    int disassemble = option(cmd,"--disassemble","विवृणु");
    int format = option(cmd,"--format","प्रारूपय");
    static const char formatter[] =
#include "formatter.inc"
    ;
    static char document[INPUT_LIMIT+1];
    size_t document_size=0;
    int direct = option(cmd,"--source","चालय");
    vm_filter = argc==3 && !strcmp(cmd,"--filter");
    int run = bootstrap || vm_filter || disassemble || option(cmd,"--run","निष्पादय");
    const char *file_path=argc==3 ? argv[2] : NULL;
    if (argc==2 && !run && !emit && !check && !inspect && !format && !direct) {
        size_t n=strlen(cmd), suffix=strlen(".सूत्र");
        if (n>suffix && !strcmp(cmd+n-suffix,".सूत्र")) { direct=1; file_path=cmd; }
    }
    if (argc>3 || (argc>1 && !emit && !run && !check && !inspect && !format && !direct)) {
        fprintf(stderr,"usage: peacockvm [--steps N] [file.सूत्र | --source | --check | --emit | --inspect | --format] [source]\n"
                       "       peacockvm [--run | --disassemble | --compile-with | --filter] [image.pkb]\n"
                       "       चालय  प्रारूपय  परीक्षस्व  सङ्कलय  निरीक्षस्व  निष्पादय  विवृणु\n");
        return option(cmd,"--help","साहाय्यम्") && argc==2 ? 0 : 2;
    }
    FILE *file=file_path ? open_input(file_path,0) : stdin;
    if (!file) { perror(file_path); return 2; }
    if (run) {
        size = fread(image, 1, sizeof image, file);
        if (ferror(file) || fgetc(file) != EOF) invalid();
        if (file != stdin) fclose(file);
    } else {
        input_size = fread(input, 1, sizeof input, file);
        if (ferror(file) || input_size > INPUT_LIMIT) invalid();
        if (file_path) {
            fclose(file);
            select_source(file_path);
            source_bytes=input_size;
        }
        if (input_size>=3 && !memcmp(input,"\xef\xbb\xbf",3)) {
            input_size-=3;
            memmove(input,input+3,input_size);
        }
        size_t pos = 0;
        while (pos < input_size) decode(input, input_size, &pos);
        const char *error = NULL;
        if (format) {
            _Static_assert(sizeof formatter <= sizeof input,"formatter too large");
            document_size=input_size;
            memcpy(document,input,document_size);
            input_size=sizeof formatter-1;
            memcpy(input,formatter,input_size);
            source_dir=NULL;
        }
        int result = peacock_run(20000000, capture, NULL, &error);
        source_dir=NULL;
        if (result) return result;
        assemble();
    }
    input_size = 0;
    if (format) {
        vm_filter=1;
        input_size=document_size;
        memcpy(input,document,input_size);
    }
    if (run && argc == 3 && !disassemble) {
        input_size = fread(input, 1, sizeof input, stdin);
        if (ferror(stdin) || input_size > INPUT_LIMIT) invalid();
        size_t pos = 0;
        while (pos < input_size) decode(input, input_size, &pos);
    }
    p_runtime_init(steps);
    p_set_output_callback(NULL, NULL);
    load_image();
    if (bootstrap) {
        /* The compiler itself is a PKB program. Reassemble its output
         * without invoking the compiled-in seed or a host C compiler. */
        p_set_output_callback(capture, NULL);
        execute();
        p_set_output_callback(NULL, NULL);
        assemble();
        p_runtime_init(steps);
        memset(code, 0, sizeof code);
        memset(functions, 0, sizeof functions);
        count = 0;
        entry = -1;
        load_image();
        emit = 1;
    }
    if (inspect || disassemble) {
        inspect_image();
    } else if (check) {
        puts("सिद्धम्");
    } else if (emit) {
        if (fwrite(image, 1, size, stdout) != size) return 3;
    } else {
        replacement = p_unit();
        execute();
        if (vm_filter)
            p_format(replacement.type == P_STRING ? replacement : p_string(input, input_size), 0);
    }
    p_runtime_cleanup();
    return 0;
}
