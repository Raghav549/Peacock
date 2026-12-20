/* Stack ABI for the C instructions emitted by compiler.सूत्र.
 * All control flow lowers to C blocks. There is no instruction interpreter.
 * Each call consumes its arguments and leaves exactly one result. */
#ifndef PEACOCK_BOOTSTRAP_H
#define PEACOCK_BOOTSTRAP_H
#define PEACOCK_PARSER 1
#include "host.h"

static PStack operands;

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
#define K_BEGIN(n) static void fn##n(void) { p_enter(); p_tick();
#define K_CALL(n) fn##n();
#define K_RETURN() p_leave(); return;
#define K_LOCAL(n) PValue v##n __attribute__((unused)) = p_pop(&operands);
#define K_LOAD(n) p_push(&operands, v##n);
#define K_STORE(n) v##n = p_pop(&operands);
#define K_DROP() (void)p_pop(&operands);
#define K_INT(x) p_push(&operands, p_int(x));
#define K_BOOL(x) p_push(&operands, p_bool(x));
#define K_STRING(x) p_push(&operands, p_string(x, sizeof(x)-1));
#define K_UNIT() p_push(&operands, p_unit());
#define K_LIST(n) p_push(&operands, p_list(n, take_args(n)));
#define K_RECORD(t,n,...) { static const char *const fields[] = {__VA_ARGS__}; \
    p_push(&operands, p_struct(t, n, fields, take_args(n))); }
#define K_FIELD(x) p_push(&operands, *p_field(p_pop(&operands), x));
#define K_SET(x) { PValue value = p_pop(&operands); *p_field(p_pop(&operands), x) = value; }
#define K_BINARY(x) { PValue right = p_pop(&operands); PValue left = p_pop(&operands); \
    p_push(&operands, p_binary(x, left, right)); }
#define K_UNARY(x) p_push(&operands, p_unary(x, p_pop(&operands)));
#define K_NATIVE(x,n) p_push(&operands, tokenizer_native(x, n, take_args(n)));
#define K_METHOD(x,n) p_push(&operands, p_method(x, n, take_args(n)));
#define K_ASSERT() (void)p_assert(p_pop(&operands), p_unit());
#define K_THROW() (void)p_throw(p_pop(&operands));
#define K_IF() if (truth(p_pop(&operands))) {
#define K_ELSE() } else {
#define K_OR() if (short_circuit(1)) {
#define K_AND() if (short_circuit(0)) {
#define K_LOOP() for (;;) { p_tick();
#define K_GUARD() if (!truth(p_pop(&operands))) break;
#define K_BREAK() break;
#define K_CONTINUE() continue;
#define K_END() }

#define K_ENTRY(n) \
int peacock_run(int64_t steps, POutputCallback output, void *userdata, const char **error) { \
    p_runtime_init(steps); \
    p_set_output_callback(output, userdata); \
    operands.length = 0; \
    fn##n(); \
    if (operands.length != 1 || p_pop(&operands).type != P_UNIT) \
        p_fail("PE4999", "invalid entry result"); \
    p_runtime_cleanup(); \
    *error = NULL; \
    return 0; \
}
#endif
