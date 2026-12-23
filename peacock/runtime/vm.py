"""The PEACOCK stack virtual machine.

This is an original bytecode interpreter for PEACOCK's own instruction set. It is
not a Python interpreter wrapper: PEACOCK programs are lexed, parsed, type
checked, lowered to PIR, optimised, lowered to PEACOCK bytecode, verified, and
executed here. Python objects are used as the current bootstrap runtime's value
representation, which is documented as a temporary implementation detail.

Security properties enforced here:
* capabilities declared by a bytecode function are checked against the host grant
  set before every capability-requiring native call;
* fs access is separately confined to a host sandbox root;
* instruction, call-depth and output budgets are enforced.

These are best-effort process-level controls, not a hardened multi-tenant sandbox.
See SECURITY.md.
"""

from __future__ import annotations

import io
import math
import sys
import time
from dataclasses import dataclass, field

from peacock.compiler import builtins as B
from peacock.compiler.bytecode import BytecodeError, verify_image
from peacock.compiler.diagnostics import (
    CapabilityError,
    PeacockError,
    PanicError,
    ResourceLimitError,
    RuntimeError_,
)
from peacock.intelligence import tensor as TI
from peacock.intelligence.datasets import Dataset
from peacock.intelligence.layers import Model, build_model
from peacock.intelligence.training import evaluate_accuracy, train_model
from peacock.sanskrit import source_name, surface

from .artifact import ArtifactFormatError
from .errors import VMFault, add_trace
from .host import HostPolicy
from .native import (
    NativeContext,
    call_method,
    call_native,
    get_property,
    method_capability,
    native_capability,
)
from .values import UNIT, FunctionValue, RangeValue, StructInstance, format_value, is_int, type_name

INT_MIN = -(2**63)
INT_MAX = 2**63 - 1


@dataclass
class Handler:
    start: int
    end: int
    target: int
    stack_len: int
    kind: str = "catch"


@dataclass
class Completion:
    kind: str  # error, return or jump
    value: object = None
    target: int = -1
    error: PeacockError | None = None


@dataclass
class Cleanup:
    start: int
    resume: int
    handler_depth: int


@dataclass
class Frame:
    name: str
    code: list
    lines: list
    slots: list
    stack: list = field(default_factory=list)
    pc: int = 0
    handlers: list[Handler] = field(default_factory=list)
    caps: frozenset[str] = frozenset()
    pending_error: str | None = None
    completions: list[Completion] = field(default_factory=list)
    cleanups: list[Cleanup] = field(default_factory=list)
    skip_trace_error: PeacockError | None = None


@dataclass
class ExecutionResult:
    value: object
    steps: int
    elapsed_seconds: float
    output_chars: int
    calls: int


def _checked_int(value: int, what: str) -> int:
    if not (INT_MIN <= value <= INT_MAX):
        raise VMFault(f"integer overflow in {what}", "PE4004")
    return value


class VM:
    def __init__(
        self,
        image: dict,
        host: HostPolicy | None = None,
        stdout=None,
        stderr=None,
        argv: list[str] | None = None,
    ):
        try:
            verify_image(image)
        except BytecodeError as exc:
            raise ArtifactFormatError(str(exc)) from exc
        self.image = image
        self.host = host or HostPolicy()
        self.stdout = stdout if stdout is not None else sys.stdout
        self.stderr = stderr if stderr is not None else sys.stderr
        self.argv = list(argv or [])
        self.functions: dict = image["functions"]
        self.structs: dict = image.get("structs", {})
        self.models: dict = image.get("models", {})
        self.trainings: dict = image.get("trainings", {})
        self.steps = 0
        self.calls = 0
        self.depth = 0
        self.output_chars = 0
        self.last_training_report = None
        self._ctx = NativeContext(self, self.host)

    # -- public API --------------------------------------------------------
    def write_output(self, text: str) -> None:
        if not isinstance(text, str):
            raise VMFault("output must be an अक्षरमाला", "PE4999")
        if self.output_chars + len(text) > self.host.max_output_chars:
            raise ResourceLimitError(
                f"program exceeded the host output limit of {self.host.max_output_chars} characters",
                "PE4003",
            )
        self.output_chars += len(text)
        self.stdout.write(text)

    def run(self, entry: str = "main") -> ExecutionResult:
        if entry not in self.functions:
            raise VMFault(
                f"program has no '{source_name(entry)}' function; a runnable PEACOCK program must define मुख्य() -> एकक",
                "PE4002",
            )
        fn = self.functions[entry]
        if fn["arity"] != 0:
            raise VMFault(f"entry function '{entry}' must take no parameters", "PE4002")
        self.steps = 0
        self.calls = 0
        self.depth = 0
        started = time.perf_counter()
        value = self._call_function(entry, [])
        elapsed = time.perf_counter() - started
        return ExecutionResult(value, self.steps, elapsed, self.output_chars, self.calls)

    # -- calls & execution -------------------------------------------------
    def _call_function(self, name: str, args: list):
        if self.depth >= self.host.max_call_depth:
            raise ResourceLimitError(
                f"call depth exceeded the host limit of {self.host.max_call_depth}",
                "PE4003",
            )
        fn = self.functions.get(name)
        if fn is None:
            raise VMFault(f"call to unknown function '{name}'", "PE4999")
        arity = fn["arity"]
        if len(args) != arity:
            raise VMFault(
                f"function '{name}' expects {arity} argument(s), got {len(args)}", "PE4999"
            )
        slots: list = [None] * fn["slots"]
        slots[:arity] = args
        frame = Frame(
            name=name,
            code=fn["code"],
            lines=fn["lines"],
            slots=slots,
            caps=frozenset(fn.get("caps", ())),
        )
        self.calls += 1
        self.depth += 1
        try:
            return self._execute(frame)
        finally:
            self.depth -= 1

    def _pop_args(self, stack: list, count: int) -> list:
        if count < 0 or count > len(stack):
            raise VMFault("bytecode stack underflow", "PE4999")
        if count == 0:
            return []
        args = stack[-count:]
        del stack[-count:]
        return args

    def _execute(self, frame: Frame):
        while True:
            if frame.pc < 0 or frame.pc >= len(frame.code):
                raise VMFault(f"instruction pointer escaped function '{frame.name}'", "PE4999")
            ip = frame.pc
            instr = frame.code[ip]
            frame.pc += 1
            self.steps += 1
            if self.steps > self.host.max_steps:
                raise ResourceLimitError(
                    f"program exceeded the host step limit of {self.host.max_steps}",
                    "PE4003",
                )
            try:
                returned, value = self._dispatch(frame, instr, ip)
                if returned:
                    return value
            except (PanicError, ResourceLimitError):
                raise
            except PeacockError as exc:
                line, column = frame.lines[ip] if ip < len(frame.lines) else (0, 0)
                if frame.skip_trace_error is exc:
                    frame.skip_trace_error = None
                else:
                    add_trace(exc, frame.name, line, column)
                handled = self._handle_exception(frame, ip, exc)
                if not handled:
                    raise

    def _dispatch(self, frame: Frame, instr: list, ip: int):
        op = instr[0]
        stack = frame.stack
        if op == "PUSH_CONST":
            stack.append(instr[1])
        elif op == "PUSH_SLOT":
            slot = instr[1]
            value = frame.slots[slot]
            if value is None:
                raise VMFault("read of an uninitialised local variable", "PE4002")
            stack.append(value)
        elif op == "STORE_SLOT":
            if not stack:
                raise VMFault("stack underflow in STORE_SLOT", "PE4999")
            frame.slots[instr[1]] = stack.pop()
        elif op == "POP":
            if not stack:
                raise VMFault("stack underflow in POP", "PE4999")
            stack.pop()
        elif op == "BINOP":
            if len(stack) < 2:
                raise VMFault("stack underflow in BINOP", "PE4999")
            b = stack.pop()
            a = stack.pop()
            stack.append(self._eval_binary(instr[1], a, b))
        elif op == "UNOP":
            if not stack:
                raise VMFault("stack underflow in UNOP", "PE4999")
            stack.append(self._eval_unary(instr[1], stack.pop()))
        elif op == "CALL":
            args = self._pop_args(stack, instr[2])
            stack.append(self._call_function(instr[1], args))
        elif op == "PUSH_FUNCTION":
            stack.append(FunctionValue(instr[1]))
        elif op == "CALL_VALUE":
            args = self._pop_args(stack, instr[1] + 1)
            callee = args[0]
            if not isinstance(callee, FunctionValue):
                raise VMFault("call of a value that is not a function", "PE4999")
            if len(args) - 1 != self.image["functions"][callee.name]["arity"]:
                raise VMFault("function value called with a wrong argument count", "PE4999")
            stack.append(self._call_function(callee.name, args[1:]))
        elif op == "CALL_NATIVE":
            name = instr[1]
            cap = native_capability(name)
            if cap is not None:
                self._require_capability(frame, cap, f"native function '{surface(name)}'")
            args = self._pop_args(stack, instr[2])
            stack.append(call_native(self._ctx, name, args))
        elif op == "METHOD":
            name = instr[1]
            cap = method_capability(name)
            if cap is not None:
                self._require_capability(frame, cap, f"method '{surface(name)}'")
            args = self._pop_args(stack, instr[2])
            if not args:
                raise VMFault("method call has no receiver", "PE4999")
            receiver = args[0]
            stack.append(call_method(self._ctx, receiver, name, args[1:]))
        elif op == "MODEL_INIT":
            self._require_capability(frame, "compute", f"model initialisation '{instr[1]}'")
            args = self._pop_args(stack, instr[2])
            stack.append(self._model_init(instr[1], args))
        elif op == "TRAINING_METHOD":
            self._require_capability(frame, "compute", f"training method '{surface(instr[2])}'")
            args = self._pop_args(stack, instr[3])
            stack.append(self._training_method(instr[1], instr[2], args))
        elif op == "STRUCT_NEW":
            name = instr[1]
            fields = self.structs.get(name)
            if fields is None:
                raise VMFault(f"unknown struct '{name}'", "PE4999")
            args = self._pop_args(stack, instr[2])
            if len(args) != len(fields):
                raise VMFault(f"struct '{name}' expects {len(fields)} fields", "PE4999")
            stack.append(StructInstance(name, list(fields), dict(zip(fields, args))))
        elif op == "FIELD_GET":
            if not stack:
                raise VMFault("stack underflow in FIELD_GET", "PE4999")
            base = stack.pop()
            name, kind = instr[1], instr[2]
            if kind == "property":
                stack.append(get_property(self._ctx, base, name))
            else:
                if not isinstance(base, StructInstance):
                    raise VMFault(f"cannot read field '{name}' of {type_name(base)}", "PE4002")
                try:
                    stack.append(base.get(name))
                except KeyError:
                    raise VMFault(f"struct '{base.type_name}' has no field '{name}'", "PE4002")
        elif op == "FIELD_SET":
            if len(stack) < 2:
                raise VMFault("stack underflow in FIELD_SET", "PE4999")
            value = stack.pop()
            base = stack.pop()
            if not isinstance(base, StructInstance):
                raise VMFault(f"cannot set field '{instr[1]}' of {type_name(base)}", "PE4002")
            try:
                base.set(instr[1], value)
            except KeyError:
                raise VMFault(f"struct '{base.type_name}' has no field '{instr[1]}'", "PE4002")
        elif op == "INDEX_GET":
            if len(stack) < 2:
                raise VMFault("stack underflow in INDEX_GET", "PE4999")
            index = stack.pop()
            base = stack.pop()
            if not is_int(index):
                raise VMFault("index must be a पूर्णाङ्क", "PE4002")
            if isinstance(base, (list, str)):
                if not (0 <= index < len(base)):
                    raise VMFault(
                        f"index {index} out of bounds for {type_name(base)} of length {len(base)}",
                        "PE4002",
                    )
                stack.append(base[index])
            elif isinstance(base, RangeValue):
                # प्रति over a stored range reads it like a sequence.
                if not (0 <= index < len(base)):
                    raise VMFault(
                        f"index {index} out of bounds for {type_name(base)} of length {len(base)}",
                        "PE4002",
                    )
                stack.append(base.start + index)
            else:
                raise VMFault(f"cannot index {type_name(base)}", "PE4002")
        elif op == "INDEX_SET":
            if len(stack) < 3:
                raise VMFault("stack underflow in INDEX_SET", "PE4999")
            value = stack.pop()
            index = stack.pop()
            base = stack.pop()
            if not is_int(index):
                raise VMFault("index must be a पूर्णाङ्क", "PE4002")
            if not isinstance(base, list):
                raise VMFault(f"cannot assign through an index of {type_name(base)}", "PE4002")
            if not (0 <= index < len(base)):
                raise VMFault(
                    f"index {index} out of bounds for {type_name(base)} of length {len(base)}", "PE4002"
                )
            base[index] = value
        elif op == "MAKE_LIST":
            elements = self._pop_args(stack, instr[1])
            stack.append(elements)
        elif op == "MAKE_RANGE":
            if len(stack) < 2:
                raise VMFault("stack underflow in MAKE_RANGE", "PE4999")
            end = stack.pop()
            start = stack.pop()
            if not is_int(start) or not is_int(end):
                raise VMFault("range bounds must be पूर्णाङ्क", "PE4002")
            stack.append(RangeValue(start, end))
        elif op == "LEN":
            if not stack:
                raise VMFault("stack underflow in LEN", "PE4999")
            value = stack.pop()
            if isinstance(value, (list, str)):
                stack.append(len(value))
            elif isinstance(value, TI.Tensor):
                stack.append(value.size)
            elif isinstance(value, RangeValue):
                stack.append(len(value))
            elif isinstance(value, Dataset):
                stack.append(len(value))
            else:
                raise VMFault(f"दैर्घ्य() is not defined for {type_name(value)}", "PE4002")
        elif op == "ASSERT":
            if len(stack) < 2:
                raise VMFault("stack underflow in ASSERT", "PE4999")
            message = stack.pop()
            condition = stack.pop()
            if condition is not True:
                text = message if isinstance(message, str) else "assertion failed"
                raise VMFault(text, "PE4010")
        elif op == "THROW":
            if not stack:
                raise VMFault("stack underflow in THROW", "PE4999")
            message = stack.pop()
            if not isinstance(message, str):
                raise VMFault("क्षिप requires an अक्षरमाला message", "PE4002")
            raise VMFault(message, "PE4020")
        elif op == "JUMP":
            target = instr[1]
            if not self._begin_completion(frame, ip, "jump", target=target):
                self._prune_handlers(frame, target)
                frame.pc = target
        elif op == "JUMP_IF_FALSE":
            if not stack:
                raise VMFault("stack underflow in JUMP_IF_FALSE", "PE4999")
            condition = stack.pop()
            if not isinstance(condition, bool):
                raise VMFault("branch condition must be सत्यता", "PE4002")
            if not condition:
                target = instr[1]
                if not self._begin_completion(frame, ip, "jump", target=target):
                    self._prune_handlers(frame, target)
                    frame.pc = target
        elif op == "TRY_BEGIN":
            target, end = instr[1], instr[2]
            if end < frame.pc:
                raise VMFault("invalid try region", "PE4999")
            frame.handlers.append(Handler(frame.pc, end, target, len(stack)))
        elif op == "TRY_END":
            if frame.handlers:
                frame.handlers.pop()
        elif op == "CATCH":
            if frame.pending_error is None:
                raise VMFault("CATCH executed without a pending error", "PE4999")
            stack.append(frame.pending_error)
            frame.pending_error = None
        elif op == "FINALLY_BEGIN":
            target, end = instr[1], instr[2]
            if end < frame.pc:
                raise VMFault("invalid finally region", "PE4999")
            frame.handlers.append(Handler(frame.pc, end, target, len(stack), "finally"))
        elif op == "FINALLY_END":
            if not frame.handlers or frame.handlers[-1].kind != "finally" or frame.handlers[-1].end != ip:
                raise VMFault("FINALLY_END without a matching region", "PE4999")
            handler = frame.handlers[-1]
            self._enter_finally(frame, len(frame.handlers) - 1, handler, Completion("jump", target=instr[1]))
        elif op == "FINALLY_RESUME":
            if not frame.cleanups or not frame.completions or frame.cleanups[-1].resume != ip:
                raise VMFault("FINALLY_RESUME without a matching saved completion", "PE4999")
            frame.cleanups.pop()
            completion = frame.completions.pop()
            # A saved jump or return must still run every enclosing cleanup
            # that it leaves, not only the one that just finished.
            if completion.kind == "jump":
                if not self._begin_completion(frame, ip, "jump", target=completion.target):
                    self._prune_handlers(frame, completion.target)
                    frame.pc = completion.target
            elif completion.kind == "return":
                if self._begin_completion(frame, ip, "return", value=completion.value):
                    return False, None
                return True, completion.value
            elif completion.kind == "error" and completion.error is not None:
                frame.skip_trace_error = completion.error
                raise completion.error
            else:
                raise VMFault("invalid saved finally completion", "PE4999")
        elif op == "RET":
            if instr[1]:
                if not stack:
                    raise VMFault("stack underflow in RET", "PE4999")
                value = stack.pop()
            else:
                value = UNIT
            if self._begin_completion(frame, ip, "return", value=value):
                return False, None
            return True, value
        elif op == "NOP":
            pass
        else:
            raise VMFault(f"unknown opcode '{op}'", "PE4999")
        return False, None

    # -- exception handling ------------------------------------------------
    def _find_handler(self, frame: Frame, ip: int):
        for index in range(len(frame.handlers) - 1, -1, -1):
            handler = frame.handlers[index]
            if handler.start <= ip < handler.end:
                return index, handler
        return None, None

    @staticmethod
    def _abort_cleanups_to_handler(frame: Frame, index: int) -> None:
        while frame.cleanups and frame.cleanups[-1].handler_depth > index:
            frame.cleanups.pop()
            frame.completions.pop()

    @staticmethod
    def _abort_all_cleanups(frame: Frame) -> None:
        frame.cleanups.clear()
        frame.completions.clear()

    @staticmethod
    def _cleanup_resume(frame: Frame, handler: Handler) -> int:
        nested = 0
        for ip in range(handler.target, len(frame.code)):
            op = frame.code[ip][0]
            if op == "FINALLY_BEGIN":
                nested += 1
            elif op == "FINALLY_RESUME":
                if nested == 0:
                    return ip
                nested -= 1
        raise VMFault("finally handler has no FINALLY_RESUME", "PE4999")

    def _enter_finally(self, frame: Frame, index: int, handler: Handler, completion: Completion) -> None:
        resume = self._cleanup_resume(frame, handler)
        self._abort_cleanups_to_handler(frame, index)
        del frame.handlers[index:]
        frame.stack = frame.stack[: handler.stack_len]
        frame.pending_error = None
        frame.cleanups.append(Cleanup(handler.target, resume, index))
        frame.completions.append(completion)
        frame.pc = handler.target

    def _handle_exception(self, frame: Frame, ip: int, exc: PeacockError) -> bool:
        index, handler = self._find_handler(frame, ip)
        if handler is None:
            return False
        if handler.kind == "finally":
            self._enter_finally(frame, index, handler, Completion("error", error=exc))
        else:
            self._abort_cleanups_to_handler(frame, index)
            del frame.handlers[index:]
            frame.stack = frame.stack[: handler.stack_len]
            frame.pending_error = exc.message
            frame.pc = handler.target
        return True

    def _begin_completion(self, frame: Frame, ip: int, kind: str, *, value=None, target: int = -1) -> bool:
        if kind == "return":
            # A return from any cleanup supersedes every older saved outcome.
            self._abort_all_cleanups(frame)
        elif kind == "jump":
            # Ordinary branches inside cleanup preserve its saved outcome;
            # leaving cleanup abandons that outcome in favour of the new jump.
            while frame.cleanups and not (frame.cleanups[-1].start <= target <= frame.cleanups[-1].resume):
                frame.cleanups.pop()
                frame.completions.pop()
        for index in range(len(frame.handlers) - 1, -1, -1):
            handler = frame.handlers[index]
            if handler.kind != "finally" or not (handler.start <= ip < handler.end):
                continue
            # ``end`` is the region's own TRY_END/FINALLY_END instruction: a
            # branch that lands on it has not left the region yet.
            if kind == "jump" and handler.start <= target <= handler.end:
                continue
            self._enter_finally(frame, index, handler, Completion(kind, value=value, target=target))
            return True
        return False

    def _prune_handlers(self, frame: Frame, target: int) -> None:
        frame.handlers = [
            h for h in frame.handlers if h.start <= target <= h.end
        ]

    # -- capabilities ------------------------------------------------------
    def _require_capability(self, frame: Frame, capability: str, what: str) -> None:
        if capability not in frame.caps:
            raise CapabilityError(
                f"{what} requires capability '{surface(capability)}', but function '{source_name(frame.name)}' does not declare it",
                "PE4001",
            )
        if capability not in self.host.grants:
            raise CapabilityError(
                f"host has not granted capability '{surface(capability)}' required by {what}",
                "PE4001",
            )

    # -- runtime operations ------------------------------------------------
    def _model_init(self, name: str, args: list):
        spec = self.models.get(name)
        if spec is None:
            raise VMFault(f"unknown model '{name}'", "PE4999")
        if len(args) != 1 or not is_int(args[0]):
            raise VMFault("प्रतिमान.प्रारम्भ expects a पूर्णाङ्क बीज", "PE4002")
        try:
            model = build_model(
                spec["input_shape"],
                spec["output_shape"],
                spec["layers"],
                seed=args[0],
            )
        except Exception as exc:
            if isinstance(exc, PeacockError):
                raise
            raise VMFault(f"cannot build model '{name}': {exc}", "PE6001") from exc
        if model.parameter_count > self.host.max_tensor_elements:
            raise ResourceLimitError("model exceeds the host parameter limit", "PE4003")
        return model

    def _training_method(self, name: str, method: str, args: list):
        config = self.trainings.get(name)
        if config is None:
            raise VMFault(f"unknown training declaration '{name}'", "PE4999")
        if len(args) != 2:
            raise VMFault(f"अभ्यास.{surface(method)} expects (प्रतिमानमूल्य, दत्तसमूह)", "PE4002")
        model, dataset = args
        if not isinstance(model, Model):
            raise VMFault("training method expects a प्रतिमानप्रकार", "PE4002")
        if not isinstance(dataset, Dataset):
            raise VMFault("training method expects a दत्तसमूह", "PE4002")
        if len(dataset) > self.host.max_dataset_samples:
            raise ResourceLimitError("dataset exceeds the host sample limit", "PE4003")
        epochs = int(config.get("epochs", 10))
        if epochs > self.host.max_training_epochs:
            raise ResourceLimitError(
                f"training epochs exceed the host limit of {self.host.max_training_epochs}",
                "PE4003",
            )
        try:
            if method == "run":
                report = train_model(
                    model,
                    dataset,
                    objective=str(config.get("objective", "cross_entropy")),
                    optimiser=str(config.get("optimiser", "adam")),
                    epochs=epochs,
                    learning_rate=float(config.get("learning_rate", 0.01)),
                    batch_size=int(config.get("batch_size", 16)),
                    seed=int(config.get("seed", 0)),
                )
                self.last_training_report = report
                return list(report.losses)
            if method == "evaluate":
                return evaluate_accuracy(model, dataset)
        except Exception as exc:
            if isinstance(exc, PeacockError):
                raise
            raise VMFault(str(exc), "PE6001") from exc
        raise VMFault(f"unknown training method '{surface(method)}'", "PE4999")

    # -- arithmetic & comparison ------------------------------------------
    def _eval_unary(self, op: str, a):
        if op == "not":
            if not isinstance(a, bool):
                raise VMFault("'न' requires सत्यता", "PE4006")
            return not a
        if op == "-":
            if is_int(a):
                return _checked_int(-a, "unary minus")
            if isinstance(a, float):
                return -a
            if isinstance(a, TI.Tensor):
                return TI.negative(a)
        raise VMFault(f"unary '{surface(op)}' is not defined for {type_name(a)}", "PE4006")

    def _tensor_binary(self, op: str, a, b):
        try:
            if op == "**":
                exponent = b
                if isinstance(exponent, TI.Tensor):
                    if exponent.size != 1:
                        raise VMFault("tensor exponent must be a scalar", "PE6001")
                    exponent = exponent.item()
                return TI.power(a, exponent)
            if op == "+":
                return TI.add(a, b)
            if op == "-":
                return TI.sub(a, b)
            if op == "*":
                return TI.mul(a, b)
            if op == "/":
                return TI.divide(a, b)
        except TI.TensorError as exc:
            raise VMFault(str(exc), "PE6001") from exc
        raise VMFault(f"operator '{op}' is not defined for tensors", "PE4006")

    def _eval_binary(self, op: str, a, b):
        if isinstance(a, TI.Tensor) or isinstance(b, TI.Tensor):
            return self._tensor_binary(op, a, b)
        if op in ("and", "or"):
            if not isinstance(a, bool) or not isinstance(b, bool):
                raise VMFault(f"'{surface(op)}' requires सत्यता operands", "PE4006")
            return (a and b) if op == "and" else (a or b)
        if op in ("==", "!="):
            if type(a) is not type(b):
                raise VMFault(
                    f"cannot compare {type_name(a)} with {type_name(b)}", "PE4006"
                )
            if not isinstance(a, (bool, int, float, str)):
                raise VMFault(f"equality is not defined for {type_name(a)}", "PE4006")
            return (a == b) if op == "==" else (a != b)
        if op in ("<", "<=", ">", ">="):
            if type(a) is not type(b) or not isinstance(a, (int, float, str)):
                raise VMFault(
                    f"ordering comparison '{surface(op)}' requires two पूर्णाङ्क, two दशमलव or two अक्षरमाला values",
                    "PE4006",
                )
            if op == "<":
                return a < b
            if op == "<=":
                return a <= b
            if op == ">":
                return a > b
            return a >= b
        if op == "+" and isinstance(a, str) and isinstance(b, str):
            return a + b
        if is_int(a) and is_int(b):
            if op == "+":
                return _checked_int(a + b, "addition")
            if op == "-":
                return _checked_int(a - b, "subtraction")
            if op == "*":
                return _checked_int(a * b, "multiplication")
            if op == "/":
                if b == 0:
                    raise VMFault("division by zero", "PE4005")
                q = abs(a) // abs(b)
                if (a < 0) != (b < 0):
                    q = -q
                return _checked_int(q, "division")
            if op == "%":
                if b == 0:
                    raise VMFault("remainder by zero", "PE4005")
                q = abs(a) // abs(b)
                if (a < 0) != (b < 0):
                    q = -q
                return _checked_int(a - q * b, "remainder")
            if op == "**":
                if b < 0:
                    raise VMFault("integer exponent must be non-negative", "PE4004")
                if b > 63 and abs(a) > 1:
                    raise VMFault("integer overflow in exponentiation", "PE4004")
                return _checked_int(a**b, "exponentiation")
        if isinstance(a, float) and isinstance(b, float):
            if op == "+":
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if op == "/":
                if b == 0.0:
                    raise VMFault("float division by zero", "PE4005")
                return a / b
            if op == "**":
                try:
                    result = math.pow(a, b)
                except (ValueError, OverflowError) as exc:
                    raise VMFault(f"float exponentiation: {exc}", "PE4004") from exc
                return result
        if isinstance(a, str) and isinstance(b, str):
            raise VMFault(f"operator '{op}' is not defined for two अक्षरमाला values", "PE4006")
        raise VMFault(
            f"operator '{op}' is not defined for {type_name(a)} and {type_name(b)}",
            "PE4006",
        )
