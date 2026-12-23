/* Single-run host for the PEACOCK tokenizer and parser. No filesystem access. */
#include "runtime.h"
#include <stdio.h>
#include <string.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

#ifndef INPUT_LIMIT
#define INPUT_LIMIT (256u * 1024u)
#endif
#ifndef PEACOCK_STEP_LIMIT
#define PEACOCK_STEP_LIMIT (PEACOCK_PARSER ? 300000000 : 20000000)
#endif
static char input[INPUT_LIMIT + 1];
static size_t input_size;
static int dump_tokens;

static const struct { unsigned lo, hi, flags; } ranges[] = {
#include "unicode.inc"
};

static unsigned decode(const char *s, size_t length, size_t *offset) {
    if (*offset >= length) p_fail("PE4002", "expected one Unicode character");
    unsigned c = (unsigned char)s[(*offset)++];
    if (c < 128) return c;
    if (c < 0xc2 || c > 0xf4) p_fail("PE1002", "invalid UTF-8 lead byte");
    unsigned n = c < 0xe0 ? 1 : c < 0xf0 ? 2 : 3;
    c &= 0x7f >> (n + 1);
    for (unsigned i = 0; i < n; i++) {
        if (*offset >= length) p_fail("PE1002", "truncated UTF-8");
        unsigned b = (unsigned char)s[(*offset)++];
        if ((b & 0xc0) != 0x80) p_fail("PE1002", "invalid UTF-8 continuation");
        c = (c << 6) | (b & 63);
    }
    if ((n == 2 && c < 0x800) || (n == 3 && c < 0x10000) ||
        (c >= 0xd800 && c <= 0xdfff) || c > 0x10ffff)
        p_fail("PE1002", "invalid UTF-8 scalar");
    return c;
}

static unsigned classify(PString *s) {
    size_t offset = 0;
    unsigned cp = decode(s->data, s->length, &offset);
    if (offset != s->length) p_fail("PE4002", "expected one Unicode character");
    size_t lo = 0, hi = sizeof ranges / sizeof ranges[0];
    while (lo < hi) {
        size_t mid = lo + (hi - lo) / 2;
        if (cp < ranges[mid].lo) hi = mid;
        else if (cp > ranges[mid].hi) lo = mid + 1;
        else return ranges[mid].flags;
    }
    return 0;
}

static PValue tokenizer_native(const char *name, int argc, PValue *args) {
    if (!strcmp(name, "process.args") && !argc) {
        PValue values[] = {p_cstring("-"), p_cstring("--dump")};
        return p_list(dump_tokens ? 2 : 1, values);
    }
    if (!strcmp(name, "fs.read_text") && argc == 1) {
        PString *path = p_require_string(args[0], "expected stdin");
        if (path->length != 1 || path->data[0] != '-') p_fail("PE4002", "stdin only");
        return p_string(input, input_size);
    }
    if (!strcmp(name, "text.char_at") && argc == 2) {
        p_require_string(args[0], "expected string");
        return p_index_get(args[0], args[1]);
    }
    if (!strcmp(name, "text.ord") && argc == 1) {
        PString *s = p_require_string(args[0], "expected character");
        size_t offset = 0;
        unsigned cp = decode(s->data, s->length, &offset);
        if (offset != s->length) p_fail("PE4002", "expected one Unicode character");
        return p_int(cp);
    }
    if (!strncmp(name, "text.is_", 8) && argc == 1) {
        unsigned flags = classify(p_require_string(args[0], "expected string"));
        if (!strcmp(name, "text.is_alpha")) return p_bool(flags & 1);
        if (!strcmp(name, "text.is_digit")) return p_bool((flags & 2) != 0);
        if (!strcmp(name, "text.is_alnum")) return p_bool((flags & 3) != 0);
        if (!strcmp(name, "text.is_mark")) return p_bool((flags & 4) != 0);
        if (!strcmp(name, "text.is_space")) return p_bool((flags & 8) != 0);
    }
    return p_native(name, argc, args);
}

int peacock_run(int64_t, POutputCallback, void *, const char **);

int main(int argc, char **argv) {
    if (PEACOCK_CHECKS && argc != 1) return 2;
    if ((PEACOCK_PARSER && argc != 1) || argc > 2 || (argc == 2 && strcmp(argv[1], "--dump"))) {
        fprintf(stderr, PEACOCK_PARSER ? "usage: peacock-parser < source\n" : "usage: peacock-tokenizer [--dump] < source\n");
        return 2;
    }
    dump_tokens = argc == 2;
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    if (!PEACOCK_CHECKS) input_size = fread(input, 1, sizeof input, stdin);
    if (ferror(stdin) || input_size > INPUT_LIMIT) p_fail("PE4002", "stdin read failed or exceeds 256 KiB");
    size_t offset = 0;
    while (offset < input_size) decode(input, input_size, &offset);
    const char *error = NULL;
    int status = peacock_run(PEACOCK_STEP_LIMIT, NULL, NULL, &error);
    if (status) fprintf(stderr, "%s\n", error);
    return status;
}
