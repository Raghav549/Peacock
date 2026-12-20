/* Single-process compiler and VM. The seed's host is reused for UTF-8,
 * value operations and stdin. No external compiler is launched at run time. */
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

typedef struct { int resume, loops, catches; PValue locals[MAX_LOCAL]; } Frame;
typedef struct { int start, end, catches; PValue sequence; int64_t index, limit; } Loop;
typedef struct { int target, calls, stack, loops; } Rescue;
static Frame frames[P_MAX_CALL_DEPTH];
static Loop loops[MAX_NEST];
static Rescue rescues[MAX_NEST];

static void execute(void) {
    int pc = functions[entry], calls = 0, nl = 0, nr = 0;
    operands.length = 0;
    p_enter();
    for (;;) {
        p_tick();
        if (pc < 0 || pc >= count) invalid();
        Instruction *i = &code[pc++];
        Frame *frame = &frames[calls];
        switch (i->op) {
        case OP_CALL:
            p_enter();
            if (++calls >= P_MAX_CALL_DEPTH) invalid();
            frames[calls] = (Frame){.resume=pc, .loops=nl, .catches=nr};
            pc = functions[i->n];
            break;
        case OP_RETURN:
            p_leave();
            if (!calls) {
                if (operands.length != 1 || p_pop(&operands).type != P_UNIT) invalid();
                return;
            }
            pc = frame->resume;
            nl = frame->loops;
            nr = frame->catches;
            --calls;
            break;
        case OP_LOCAL: case OP_STORE: frame->locals[i->n] = p_pop(&operands); break;
        case OP_LOAD:
            if (frame->locals[i->n].type == P_UNINIT) invalid();
            p_push(&operands, frame->locals[i->n]);
            break;
        case OP_INT: case OP_FLOAT: case OP_STRING: p_push(&operands, i->literal); break;
        case OP_BOOL: K_BOOL(i->n) break;
        case OP_UNIT: K_UNIT() break;
        case OP_DROP: K_DROP() break;
        case OP_DUP: K_DUP() break;
        case OP_DUPPAIR: K_DUPPAIR() break;
        case OP_PUT: K_PUT() break;
        case OP_INDEX: K_INDEX() break;
        case OP_RANGE: K_RANGE() break;
        case OP_LIST: K_LIST(i->n) break;
        case OP_RECORD:
            p_push(&operands, p_struct(i->text, i->n, i->fields, take_args(i->n)));
            break;
        case OP_FIELD: K_FIELD(i->text) break;
        case OP_SET: K_SET(i->text) break;
        case OP_BINARY: K_BINARY(i->text) break;
        case OP_UNARY: K_UNARY(i->text) break;
        case OP_NATIVE: K_NATIVE(i->text, i->n) break;
        case OP_METHOD: K_METHOD(i->text, i->n) break;
        case OP_MESSAGE: K_MESSAGE() break;
        case OP_ASSERT: K_ASSERT() break;
        case OP_TRY:
            if (nr == MAX_NEST) invalid();
            rescues[nr++] = (Rescue){i->jump, calls, operands.length, nl};
            break;
        case OP_THROW: {
            PValue error = p_pop(&operands);
            if (!nr) p_throw(error);
            if (!nr) invalid();
            Rescue r = rescues[--nr];
            while (calls > r.calls) { p_leave(); --calls; }
            if (calls != r.calls || operands.length < r.stack) invalid();
            nl = r.loops;
            operands.length = r.stack;
            pc = r.target;
            frames[calls].locals[code[pc-1].n] = error;
            break;
        }
        case OP_CATCH:
            if (nr <= frame->catches) invalid();
            --nr;
            pc = i->jump;
            break;
        case OP_IF: if (!truth(p_pop(&operands))) pc = i->jump; break;
        case OP_ELSE: pc = i->jump; break;
        case OP_AND: case OP_OR: if (!short_circuit(i->op == OP_OR)) pc = i->jump; break;
        case OP_FOR: case OP_LOOP: {
            if (nl == MAX_NEST) invalid();
            Loop *loop = &loops[nl++];
            *loop = (Loop){.start=pc, .end=i->jump, .catches=nr};
            if (i->op == OP_LOOP) break;
            PValue seq = loop->sequence = p_pop(&operands);
            if (seq.type == P_RANGE) {
                loop->index = seq.as.range.start;
                loop->limit = seq.as.range.end;
            } else loop->limit = p_len(seq).as.integer;
            pc = i->jump - 1;
            break;
        }
        case OP_NEXT: {
            if (nl <= frame->loops) invalid();
            Loop *loop = &loops[nl-1];
            if (loop->start != i->jump) invalid();
            if (loop->index >= loop->limit) { --nl; break; }
            PValue index = p_int(loop->index++);
            pc = loop->start;
            frame->locals[code[pc-1].n] = loop->sequence.type == P_RANGE ?
                index : p_index_get(loop->sequence, index);
            break;
        }
        case OP_GUARD: case OP_BREAK: case OP_CONTINUE: {
            if (nl <= frame->loops) invalid();
            if (i->op == OP_GUARD && truth(p_pop(&operands))) break;
            Loop *loop = &loops[nl-1];
            nr = loop->catches;
            pc = loop->end;
            if (i->op == OP_CONTINUE) --pc;
            else --nl;
            break;
        }
        case OP_END:
            if (i->jump < 0) invalid();
            if (i->jump) pc = i->jump;
            break;
        default: invalid();
        }
    }
}

int main(int argc, char **argv) {
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    int bootstrap = argc == 3 && !strcmp(argv[1], "--compile-with");
    int emit = argc == 2 && !strcmp(argv[1], "--emit");
    vm_filter = argc == 3 && !strcmp(argv[1], "--filter");
    int run = bootstrap || vm_filter || ((argc == 2 || argc == 3) && !strcmp(argv[1], "--run"));
    if (argc > 1 && !emit && !run) {
        fprintf(stderr, "usage: peacockvm [--emit < source | --run [program.pkb] | --compile-with compiler.pkb]\n");
        return 2;
    }
    if (run) {
        FILE *file = argc == 3 ? fopen(argv[2], "rb") : stdin;
        if (!file) { perror(argv[2]); return 2; }
        size = fread(image, 1, sizeof image, file);
        if (ferror(file) || fgetc(file) != EOF) invalid();
        if (file != stdin) fclose(file);
    } else {
        input_size = fread(input, 1, sizeof input, stdin);
        if (ferror(stdin) || input_size > INPUT_LIMIT) invalid();
        size_t pos = 0;
        while (pos < input_size) decode(input, input_size, &pos);
        const char *error = NULL;
        int result = peacock_run(20000000, capture, NULL, &error);
        if (result) return result;
        assemble();
    }
    input_size = 0;
    if (run && argc == 3) {
        input_size = fread(input, 1, sizeof input, stdin);
        if (ferror(stdin) || input_size > INPUT_LIMIT) invalid();
        size_t pos = 0;
        while (pos < input_size) decode(input, input_size, &pos);
    }
    p_runtime_init(300000000);
    p_set_output_callback(NULL, NULL);
    load_image();
    if (bootstrap) {
        /* The compiler itself is a PKB program. Reassemble its output
         * without invoking the compiled-in seed or a host C compiler. */
        p_set_output_callback(capture, NULL);
        execute();
        p_set_output_callback(NULL, NULL);
        assemble();
        p_runtime_init(300000000);
        memset(code, 0, sizeof code);
        memset(functions, 0, sizeof functions);
        count = 0;
        entry = -1;
        load_image();
        emit = 1;
    }
    if (emit) {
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
