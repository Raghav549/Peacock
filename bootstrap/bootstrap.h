/* Stack ABI for the C instructions emitted by compiler.सूत्र.
 * All control flow lowers to C blocks. There is no instruction interpreter.
 * Each call consumes its arguments and leaves exactly one result. */
#ifndef PEACOCK_BOOTSTRAP_H
#define PEACOCK_BOOTSTRAP_H
#ifndef PEACOCK_PARSER
#define PEACOCK_PARSER 0
#endif
#ifndef _POSIX_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#endif
#include "host.h"

static PStack operands;
#include "support.h"

static inline PValue *take_args(int count) {
    if (count < 0 || count > operands.length) p_fail("PE4999", "argument stack underflow");
    operands.length -= count;
    return operands.items + operands.length;
}

static inline int truth(PValue value) {
    if (value.type != P_BOOL) p_fail("PE4006", "expected सत्यता");
    return value.as.boolean;
}

static inline int short_circuit(int desired) {
    PValue value = p_pop(&operands);
    if (truth(value) != desired) return 1;
    p_push(&operands, value);
    return 0;
}

#define K_DECLARE(n) static void fn##n(void) __attribute__((unused));
#define K_BEGIN(n) static void fn##n(void) { p_enter(); compute_scope[p_call_depth] = compute_scope[p_call_depth-1]; p_tick(); const int entry_handlers = handler_count;
#define K_CALL(n) fn##n();
#define K_RETURN() handler_count = entry_handlers; p_leave(); return;
#define K_LOCAL(n) volatile PValue v##n __attribute__((unused)) = p_pop(&operands);
#define K_LOAD(n) p_push(&operands, v##n);
#define K_STORE(n) v##n = p_pop(&operands);
#define K_DROP() (void)p_pop(&operands);
#define K_FLOAT(x) p_push(&operands, p_float(x));
#define K_INT(x) p_push(&operands, p_int(x));
#define K_BOOL(x) p_push(&operands, p_bool(x));
#define K_STRING(x) p_push(&operands, p_string(x, sizeof(x)-1));
#define K_UNIT() p_push(&operands, p_unit());
#define K_DUP() { PValue value = p_pop(&operands); p_push(&operands, value); p_push(&operands, value); }
#define K_DUPPAIR() { PValue i = p_pop(&operands); PValue a = p_pop(&operands); \
    p_push(&operands, a); p_push(&operands, i); p_push(&operands, a); p_push(&operands, i); }
#define K_PUT() { PValue v = p_pop(&operands); PValue i = p_pop(&operands); \
    p_index_set(p_pop(&operands), i, v); }
#define K_INDEX() { PValue i = p_pop(&operands); PValue a = p_pop(&operands); \
    p_push(&operands, p_index_get(a, i)); }
#define K_RANGE() { int64_t b = p_require_int(p_pop(&operands), "range end"); \
    int64_t a = p_require_int(p_pop(&operands), "range start"); p_push(&operands, p_range(a, b)); }
#define K_FOR(n) { const int loop_handlers __attribute__((unused)) = handler_count; PValue iterable = p_pop(&operands); \
    int64_t start = iterable.type == P_RANGE ? iterable.as.range.start : 0; \
    int64_t end = iterable.type == P_RANGE ? iterable.as.range.end : p_len(iterable).as.integer; \
    for (int64_t i = start; i < end; ++i) { p_tick(); \
    PValue v##n __attribute__((unused)) = iterable.type == P_RANGE ? p_int(i) : p_index_get(iterable, p_int(i));
#define K_NEXT() } }
#define K_LIST(n) p_push(&operands, p_list(n, take_args(n)));
#define K_RECORD(t,n,...) { static const char *const fields[] = {__VA_ARGS__}; \
    p_push(&operands, p_struct(t, n, fields, take_args(n))); }
#define K_FIELD(x) p_push(&operands, *p_field(p_pop(&operands), x));
#define K_SET(x) { PValue value = p_pop(&operands); *p_field(p_pop(&operands), x) = value; }
#define K_BINARY(x) { PValue right = p_pop(&operands); PValue left = p_pop(&operands); \
    p_push(&operands, p_binary(x, left, right)); }
#define K_UNARY(x) p_push(&operands, p_unary(x, p_pop(&operands)));
#define K_NATIVE(x,n) p_push(&operands, kernel_native(x, n, take_args(n)));
#define K_METHOD(x,n) p_push(&operands, kernel_method(x, n, take_args(n)));
#define K_MESSAGE() { PValue msg = p_pop(&operands); (void)p_assert(p_pop(&operands), msg); }
#define K_ASSERT() (void)p_assert(p_pop(&operands), p_unit());
#define K_THROW() raise_value(p_pop(&operands));
#define K_TRY() protect(); if (setjmp(handlers[handler_count - 1].target) == 0) {
#define K_CATCH(n) --handler_count; } else { --handler_count; volatile PValue v##n __attribute__((unused)) = thrown;
#define K_IF() if (truth(p_pop(&operands))) {
#define K_ELSE() } else {
#define K_OR() if (short_circuit(1)) {
#define K_AND() if (short_circuit(0)) {
#define K_LOOP() for (;;) { const int loop_handlers __attribute__((unused)) = handler_count; p_tick();
#define K_GUARD() if (!truth(p_pop(&operands))) break;
#define K_BREAK() handler_count = loop_handlers; break;
#define K_CONTINUE() handler_count = loop_handlers; continue;
#define K_END() }

#define K_ENTRY(n) \
int peacock_run(int64_t steps, POutputCallback output, void *userdata, const char **error) { \
    p_runtime_init(steps); \
    p_set_output_callback(output, userdata); \
    handler_count = 0; replacement = p_unit(); operands.length = 0; \
    fn##n(); \
    if (operands.length != 1 || p_pop(&operands).type != P_UNIT) \
        p_fail("PE4999", "invalid entry result"); \
    if (PEACOCK_FILTER) p_format(replacement.type == P_STRING ? replacement : p_string(input, input_size), 0); \
    p_runtime_cleanup(); \
    *error = NULL; \
    return 0; \
}
#endif
