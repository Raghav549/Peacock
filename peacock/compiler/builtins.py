"""The native-function catalog shared by the type checker and the runtime.

This module contains *signatures and metadata only*. Implementations live in
``peacock/runtime/native.py`` so the compiler front end never needs to import
the intelligence or graphics engines.

Capabilities (see SPECIFICATION.md §8): a ``NativeSignature`` may require a
capability. The semantic analyser checks the *declared* capabilities of the
enclosing function; the VM checks them again against the *host-granted* set.
"""

from __future__ import annotations

from dataclasses import dataclass

from peacock.math import catalog as _CATALOG

from . import types as T


NO_DEFAULT = object()


@dataclass(frozen=True, slots=True)
class NativeParam:
    name: str
    ty: T.Type
    default: object = NO_DEFAULT

    @property
    def optional(self) -> bool:
        return self.default is not NO_DEFAULT


@dataclass(frozen=True, slots=True)
class NativeSignature:
    params: tuple[NativeParam, ...]
    returns: T.Type
    capability: str | None = None

    @property
    def required_count(self) -> int:
        return sum(1 for p in self.params if not p.optional)


ANY = T.AnyType
I = T.IntType
F = T.FloatType
B = T.BoolType
S = T.StringType
U = T.UnitType
COLOR = T.ColorType
CANVAS = T.CanvasType
MODEL = T.ModelType
DATASET = T.DatasetType
RANGE = T.RangeType
UI = T.UIType
SCENE3D = T.Scene3DType
AGENT = T.AgentType
TENSOR = T.TensorType("Float32", None)
TENSOR_ANY = T.TensorType("Float32", None)


def _p(name: str, ty: T.Type, default: object = NO_DEFAULT) -> NativeParam:
    return NativeParam(name, ty, default)


#: Canonical native functions by dotted name. Each name maps to a list of
#: overloads; the checker picks the first signature whose arity and parameter
#: types match.
NATIVES: dict[str, tuple[NativeSignature, ...]] = {
    # -- globals ---------------------------------------------------------
    "print": (NativeSignature((_p("value", ANY),), U),),
    "str": (NativeSignature((_p("value", ANY),), S),),
    "len": (NativeSignature((_p("value", ANY),), I),),
    "range": (NativeSignature((_p("start", I), _p("end", I)), RANGE),),
    "tensor": (NativeSignature((_p("data", ANY),), TENSOR),),
    "int": (
        NativeSignature((_p("value", F),), I),
        NativeSignature((_p("value", I),), I),
    ),
    "float": (
        NativeSignature((_p("value", I),), F),
        NativeSignature((_p("value", F),), F),
    ),
    "abs": (
        NativeSignature((_p("value", I),), I),
        NativeSignature((_p("value", F),), F),
    ),
    "type_name": (NativeSignature((_p("value", ANY),), S),),
    "panic": (NativeSignature((_p("message", S),), T.NeverType),),
    # -- math ------------------------------------------------------------
    "math.sqrt": (NativeSignature((_p("x", F),), F),),
    "math.exp": (NativeSignature((_p("x", F),), F),),
    "math.log": (NativeSignature((_p("x", F),), F),),
    "math.log2": (NativeSignature((_p("x", F),), F),),
    "math.sin": (NativeSignature((_p("x", F),), F),),
    "math.cos": (NativeSignature((_p("x", F),), F),),
    "math.tan": (NativeSignature((_p("x", F),), F),),
    "math.atan2": (NativeSignature((_p("y", F), _p("x", F)), F),),
    "math.pow": (NativeSignature((_p("base", F), _p("exponent", F)), F),),
    "math.floor": (NativeSignature((_p("x", F),), I),),
    "math.ceil": (NativeSignature((_p("x", F),), I),),
    "math.round": (NativeSignature((_p("x", F),), I),),
    "math.min": (NativeSignature((_p("a", F), _p("b", F)), F),),
    "math.max": (NativeSignature((_p("a", F), _p("b", F)), F),),
    "math.clamp": (NativeSignature((_p("x", F), _p("low", F), _p("high", F)), F),),
    "math.pi": (NativeSignature((), F),),
    "math.e": (NativeSignature((), F),),
    # -- colour ----------------------------------------------------------
    "colour.srgb": (
        NativeSignature(
            (_p("r", F), _p("g", F), _p("b", F), _p("alpha", F, 1.0)), COLOR
        ),
    ),
    "colour.oklch": (
        NativeSignature(
            (_p("l", F), _p("c", F), _p("h", F), _p("alpha", F, 1.0)), COLOR
        ),
    ),
    "colour.oklab": (
        NativeSignature(
            (_p("l", F), _p("a", F), _p("b", F), _p("alpha", F, 1.0)), COLOR
        ),
    ),
    "colour.from_hex": (NativeSignature((_p("hex", S),), COLOR),),
    "colour.mix": (NativeSignature((_p("a", COLOR), _p("b", COLOR), _p("t", F)), COLOR),),
    "colour.lighten": (NativeSignature((_p("color", COLOR), _p("amount", F)), COLOR),),
    "colour.darken": (NativeSignature((_p("color", COLOR), _p("amount", F)), COLOR),),
    "colour.rotate_hue": (NativeSignature((_p("color", COLOR), _p("degrees", F)), COLOR),),
    "colour.complement": (NativeSignature((_p("color", COLOR),), COLOR),),
    "colour.to_css": (NativeSignature((_p("color", COLOR),), S),),
    "colour.luminance": (NativeSignature((_p("color", COLOR),), F),),
    "colour.contrast": (NativeSignature((_p("a", COLOR), _p("b", COLOR)), F),),
    "colour.palette": (NativeSignature((_p("count", I), _p("seed", I)), T.ListType(COLOR)),),
    "colour.mix_many": (
        NativeSignature((_p("colors", T.ListType(COLOR)), _p("weights", T.ListType(F)), _p("space", S, "oklab")), COLOR),
    ),
    "colour.delta_e": (NativeSignature((_p("a", COLOR), _p("b", COLOR)), F),),
    "colour.gamut_map": (NativeSignature((_p("color", COLOR),), COLOR),),
    "colour.adapt": (NativeSignature((_p("color", COLOR), _p("white", S)), COLOR),),
    "colour.tone_map": (NativeSignature((_p("color", COLOR), _p("method", S)), COLOR),),
    "colour.wavelength": (NativeSignature((_p("nm", F),), COLOR),),
    "colour.temperature": (NativeSignature((_p("kelvin", F),), COLOR),),
    # -- graphics --------------------------------------------------------
    "graphics.canvas": (NativeSignature((_p("width", I), _p("height", I)), CANVAS),),
    "graphics.clear": (NativeSignature((_p("canvas", CANVAS), _p("color", COLOR)), U),),
    "graphics.fill": (NativeSignature((_p("canvas", CANVAS), _p("color", COLOR)), U),),
    "graphics.rect": (
        NativeSignature(
            (
                _p("canvas", CANVAS),
                _p("x", F),
                _p("y", F),
                _p("width", F),
                _p("height", F),
                _p("color", COLOR),
            ),
            U,
        ),
    ),
    "graphics.circle": (
        NativeSignature(
            (_p("canvas", CANVAS), _p("cx", F), _p("cy", F), _p("radius", F), _p("color", COLOR)),
            U,
        ),
    ),
    "graphics.line": (
        NativeSignature(
            (
                _p("canvas", CANVAS),
                _p("x0", F),
                _p("y0", F),
                _p("x1", F),
                _p("y1", F),
                _p("width", F),
                _p("color", COLOR),
            ),
            U,
        ),
    ),
    "graphics.gradient": (
        NativeSignature(
            (_p("canvas", CANVAS), _p("colors", T.ListType(COLOR)), _p("angle", F)), U
        ),
    ),
    "graphics.glow": (
        NativeSignature(
            (_p("canvas", CANVAS), _p("cx", F), _p("cy", F), _p("radius", F), _p("color", COLOR)),
            U,
        ),
    ),
    "graphics.aurora": (
        NativeSignature((_p("canvas", CANVAS), _p("time", F), _p("seed", I)), U),
    ),
    "graphics.save": (
        NativeSignature((_p("canvas", CANVAS), _p("path", S), _p("tone_map", S, "clip")), U, capability="fs"),
    ),
    "graphics.present": (
        NativeSignature((_p("canvas", CANVAS),), U, capability="ui"),
    ),
    # -- process & filesystem -------------------------------------------
    "process.args": (NativeSignature((), T.ListType(S)),),
    "fs.read_text": (
        NativeSignature((_p("path", S),), S, capability="fs"),
    ),
    "fs.write_text": (
        NativeSignature((_p("path", S), _p("content", S)), U, capability="fs"),
    ),
    "fs.create_dir": (
        NativeSignature((_p("path", S),), U, capability="fs"),
    ),
    # -- neural networks -------------------------------------------------
    "nn.parameter": (
        NativeSignature((_p("data", ANY),), T.TensorType("Float32", None), capability="compute"),
    ),
    "nn.mse": (
        NativeSignature(
            (_p("predictions", T.TensorType("Float32", None)), _p("targets", T.TensorType("Float32", None))),
            T.TensorType("Float32", None),
            capability="compute",
        ),
    ),
    "nn.cross_entropy": (
        NativeSignature(
            (_p("logits", T.TensorType("Float32", None)), _p("labels", T.TensorType("Float32", None))),
            T.TensorType("Float32", None),
            capability="compute",
        ),
    ),
    "nn.max_abs_diff": (
        NativeSignature(
            (_p("a", T.TensorType("Float32", None)), _p("b", T.TensorType("Float32", None))),
            F,
        ),
    ),
    "nn.xor": (NativeSignature((), DATASET),),
    "nn.spiral": (
        NativeSignature((_p("per_class", I), _p("noise", F), _p("seed", I)), DATASET),
    ),
    "nn.dataset": (
        NativeSignature((_p("features", T.TensorType("Float32", None)), _p("labels", T.TensorType("Float32", None))), DATASET),
    ),
    "nn.train": (
        NativeSignature(
            (
                _p("model", MODEL),
                _p("data", DATASET),
                _p("loss", S, "cross_entropy"),
                _p("optimiser", S, "adam"),
                _p("epochs", I, 10),
                _p("learning_rate", F, 0.01),
                _p("batch_size", I, 16),
                _p("seed", I, 0),
            ),
            T.ListType(F),
            capability="compute",
        ),
    ),
    "nn.accuracy": (NativeSignature((_p("model", MODEL), _p("data", DATASET)), F, capability="compute"),),
    "nn.loss": (
        NativeSignature((_p("model", MODEL), _p("data", DATASET), _p("loss", S, "cross_entropy")), F, capability="compute"),
    ),
    "nn.predict": (
        NativeSignature((_p("model", MODEL), _p("x", T.TensorType("Float32", None))), T.TensorType("Float32", None), capability="compute"),
    ),
    "nn.conv2d": (
        NativeSignature(
            (
                _p("input", T.TensorType("Float32", None)),
                _p("weight", T.TensorType("Float32", None)),
                _p("stride", I, 1),
                _p("padding", I, 0),
            ),
            T.TensorType("Float32", None),
            capability="compute",
        ),
    ),
    "nn.solve": (
        NativeSignature(
            (
                _p("a", T.TensorType("Float32", None)),
                _p("b", T.TensorType("Float32", None)),
            ),
            T.TensorType("Float32", None),
            capability="compute",
        ),
    ),
    "nn.save": (
        NativeSignature((_p("model", MODEL), _p("path", S)), U, capability="fs"),
    ),
    "nn.load": (
        NativeSignature((_p("path", S),), MODEL, capability="fs"),
    ),
    # -- text ------------------------------------------------------------
    "text.char_at": (NativeSignature((_p("value", S), _p("index", I)), S),),
    "text.is_alpha": (NativeSignature((_p("value", S),), B),),
    "text.is_digit": (NativeSignature((_p("value", S),), B),),
    "text.is_alnum": (NativeSignature((_p("value", S),), B),),
    "text.is_mark": (NativeSignature((_p("value", S),), B),),
    "text.is_space": (NativeSignature((_p("value", S),), B),),
    "text.ord": (NativeSignature((_p("value", S),), I),),
    "text.chr": (NativeSignature((_p("code", I),), S),),
    "text.split_lines": (NativeSignature((_p("value", S),), T.ListType(S)),),
    # -- Sanskrit grammar -------------------------------------------------
    "vyakarana.sutra": (NativeSignature((_p("id", S),), S),),
    "vyakarana.sutra_count": (NativeSignature((), I),),
    "vyakarana.search": (NativeSignature((_p("query", S), _p("limit", I, 50)), T.ListType(S)),),
    "vyakarana.pratyahara": (NativeSignature((_p("name", S),), T.ListType(S)),),
    "vyakarana.sandhi": (NativeSignature((_p("left", S), _p("right", S)), S),),
    "vyakarana.sandhi_rule": (NativeSignature((_p("left", S), _p("right", S)), S),),
    "vyakarana.anuvritti": (NativeSignature((_p("id", S),), T.ListType(S)),),
    "vyakarana.adhikara_info": (NativeSignature((_p("id", S),), T.ListType(S)),),
    "vyakarana.literature": (NativeSignature((), T.ListType(S)),),
    "vyakarana.coverage": (NativeSignature((), I),),
    "vyakarana.vibhakti": (NativeSignature((_p("pratipadika", S), _p("vibhakti", S), _p("vachana", S)), S),),
    "vyakarana.declension_table": (NativeSignature((_p("pratipadika", S),), T.ListType(S)),),
    "vyakarana.shabda_guess": (NativeSignature((_p("pada", S),), T.ListType(S)),),
    "vyakarana.dhatu_rupa": (NativeSignature((_p("dhatu", S), _p("lakara", S), _p("purusha", S), _p("vachana", S)), S),),
    "vyakarana.conjugation_table": (NativeSignature((_p("dhatu", S), _p("lakara", S, "लट्")), T.ListType(S)),),
    "vyakarana.list_dhatus": (NativeSignature((), T.ListType(S)),),
    "vyakarana.tin_analyze": (NativeSignature((_p("pada", S),), T.ListType(S)),),
    "vyakarana.samasa": (NativeSignature((_p("pada", S),), S),),
    "vyakarana.samasa_vigraha": (NativeSignature((_p("pada", S),), S),),
    "vyakarana.samasa_type": (NativeSignature((_p("pada", S),), S),),
    "vyakarana.karaka": (NativeSignature((_p("sentence", S),), T.ListType(S)),),
    "vyakarana.karaka_info": (NativeSignature((_p("karaka", S),), S),),
    "vyakarana.karaka_list": (NativeSignature((), T.ListType(S)),),
    "vyakarana.vyutpatti": (NativeSignature((_p("shabda", S),), S),),
    "vyakarana.prakriti_vibhaga": (NativeSignature((_p("shabda", S),), S),),
    "vyakarana.validation_word": (NativeSignature((_p("word", S),), S),),
    "vyakarana.validation_sentence": (NativeSignature((_p("sentence", S),), S),),
    "vyakarana.sutra_detail": (NativeSignature((_p("id", S),), S),),
    "vyakarana.rule_apply": (NativeSignature((_p("input", S), _p("rules", S)), S),),
    "vyakarana.adhikara_scope": (NativeSignature((_p("term", S),), T.ListType(S)),),
    "vyakarana.varna_class": (NativeSignature((_p("varna", S),), S),),
    "vyakarana.viccheda": (NativeSignature((_p("word", S),), T.ListType(S)),),
    "vyakarana.sandhi_validate": (NativeSignature((_p("left", S), _p("right", S), _p("combined", S)), S),),
    # -- native UI builder ------------------------------------------------
    "ui.create": (NativeSignature((_p("title", S), _p("width", I), _p("height", I), _p("background", COLOR)), UI),),
    "ui.panel": (
        NativeSignature((_p("ui", UI), _p("parent", I), _p("x", F), _p("y", F), _p("width", F), _p("height", F), _p("background", COLOR)), I),
    ),
    "ui.text": (
        NativeSignature((_p("ui", UI), _p("parent", I), _p("text", S), _p("x", F), _p("y", F), _p("width", F), _p("height", F), _p("foreground", COLOR), _p("size", F, 18.0)), I),
    ),
    "ui.button": (
        NativeSignature((_p("ui", UI), _p("parent", I), _p("label", S), _p("x", F), _p("y", F), _p("width", F), _p("height", F), _p("background", COLOR), _p("foreground", COLOR)), I),
    ),
    "ui.link": (
        NativeSignature((_p("ui", UI), _p("parent", I), _p("label", S), _p("href", S), _p("x", F), _p("y", F), _p("width", F), _p("height", F), _p("foreground", COLOR), _p("size", F, 18.0)), I),
    ),
    "ui.flow": (
        NativeSignature((_p("ui", UI), _p("parent", I), _p("direction", S, "column"), _p("gap", F, 0.0), _p("padding", F, 0.0)), U),
    ),
    "ui.grid": (
        NativeSignature((_p("ui", UI), _p("parent", I), _p("columns", I, 2), _p("gap", F, 0.0), _p("padding", F, 0.0)), U),
    ),
    "ui.bounds": (NativeSignature((_p("ui", UI), _p("node", I)), T.ListType(F)),),
    "ui.hit_test": (NativeSignature((_p("ui", UI), _p("x", F), _p("y", F)), I),),
    "ui.audit": (NativeSignature((_p("ui", UI),), T.ListType(S)),),
    "ui.to_html": (NativeSignature((_p("ui", UI),), S),),
    "ui.save": (NativeSignature((_p("ui", UI), _p("path", S)), U, capability="fs"),),
    "ui.node_count": (NativeSignature((_p("ui", UI),), I),),
    "ui.present": (NativeSignature((_p("ui", UI),), U, capability="ui"),),
    "ui.bind": (NativeSignature((_p("ui", UI), _p("node", I), _p("kind", S), _p("action", S)), U),),
    "ui.post_event": (NativeSignature((_p("ui", UI), _p("kind", S), _p("node", I, -1), _p("x", F, 0.0), _p("y", F, 0.0), _p("key", S, ""), _p("text", S, "")), I),),
    "ui.next_event": (NativeSignature((_p("ui", UI), _p("timeout", I, 0)), T.ListType(S)),),
    "ui.pending_events": (NativeSignature((_p("ui", UI),), I),),
    "ui.set_text": (NativeSignature((_p("ui", UI), _p("node", I), _p("text", S)), U),),
    "ui.set_enabled": (NativeSignature((_p("ui", UI), _p("node", I), _p("enabled", B)), U),),
    "ui.focus": (NativeSignature((_p("ui", UI), _p("node", I)), U),),
    # -- software 3-D -----------------------------------------------------
    "scene3d.create": (NativeSignature((), SCENE3D),),
    "scene3d.cube": (
        NativeSignature((_p("scene", SCENE3D), _p("x", F), _p("y", F), _p("z", F), _p("size", F), _p("color", COLOR)), I),
    ),
    "scene3d.sphere": (
        NativeSignature((_p("scene", SCENE3D), _p("x", F), _p("y", F), _p("z", F), _p("radius", F), _p("color", COLOR), _p("segments", I, 16), _p("rings", I, 8)), I),
    ),
    "scene3d.light": (
        NativeSignature((_p("scene", SCENE3D), _p("x", F), _p("y", F), _p("z", F), _p("color", COLOR), _p("intensity", F, 1.0)), U),
    ),
    "scene3d.rotate": (
        NativeSignature((_p("scene", SCENE3D), _p("node", I), _p("x", F), _p("y", F), _p("z", F)), U),
    ),
    "scene3d.torus": (
        NativeSignature((_p("scene", SCENE3D), _p("x", F), _p("y", F), _p("z", F), _p("major_radius", F), _p("minor_radius", F), _p("color", COLOR), _p("major_segments", I, 24), _p("minor_segments", I, 12)), I),
    ),
    "scene3d.terrain": (
        NativeSignature((_p("scene", SCENE3D), _p("x", F), _p("y", F), _p("z", F), _p("width", F), _p("depth", F), _p("height", F), _p("color", COLOR), _p("segments", I, 16), _p("seed", I, 0)), I),
    ),
    "scene3d.material": (
        NativeSignature((_p("scene", SCENE3D), _p("node", I), _p("roughness", F), _p("metallic", F), _p("specular", F), _p("pattern", S, "solid")), U),
    ),
    "scene3d.sky": (
        NativeSignature((_p("scene", SCENE3D), _p("top", COLOR), _p("bottom", COLOR)), U),
    ),
    "scene3d.render": (
        NativeSignature((_p("scene", SCENE3D), _p("canvas", CANVAS), _p("yaw", F, 25.0), _p("pitch", F, 15.0), _p("distance", F, 6.0), _p("fov", F, 50.0), _p("samples", I, 1), _p("shadows", B, False), _p("exposure", F, 1.0)), U),
    ),
    "scene3d.triangle_count": (NativeSignature((_p("scene", SCENE3D),), I),),
    # -- bounded native agents --------------------------------------------
    "agent.create": (NativeSignature((_p("goal_key", S), _p("goal_value", S), _p("max_steps", I, 64)), AGENT),),
    "agent.fact": (NativeSignature((_p("agent", AGENT), _p("key", S), _p("value", S)), U),),
    "agent.rule": (
        NativeSignature((_p("agent", AGENT), _p("when_key", S), _p("when_value", S), _p("action", S), _p("set_key", S), _p("set_value", S), _p("priority", F, 0.0), _p("cost", F, 1.0)), I),
    ),
    "agent.plan": (NativeSignature((_p("agent", AGENT),), T.ListType(S), capability="compute"),),
    "agent.run": (NativeSignature((_p("agent", AGENT),), T.ListType(S), capability="compute"),),
    "agent.get": (NativeSignature((_p("agent", AGENT), _p("key", S)), S),),
    "agent.status": (NativeSignature((_p("agent", AGENT),), S),),
    "agent.trace": (NativeSignature((_p("agent", AGENT),), T.ListType(S)),),
    "agent.facts": (NativeSignature((_p("agent", AGENT),), T.ListType(S)),),
    "agent.autonomous": (NativeSignature((_p("objective", S), _p("max_steps", I, 8)), T.ListType(S), capability="network"),),
    # -- explicit CPU/OpenCL tensor acceleration ---------------------------
    "gpu.backends": (NativeSignature((), T.ListType(S)),),
    "gpu.info": (NativeSignature((_p("backend", S, "auto"),), T.ListType(S)),),
    "gpu.add": (NativeSignature((_p("backend", S), _p("a", TENSOR), _p("b", TENSOR)), TENSOR, capability="compute"),),
    "gpu.multiply": (NativeSignature((_p("backend", S), _p("a", TENSOR), _p("b", TENSOR)), TENSOR, capability="compute"),),
    "gpu.relu": (NativeSignature((_p("backend", S), _p("a", TENSOR)), TENSOR, capability="compute"),),
    "gpu.matmul": (NativeSignature((_p("backend", S), _p("a", TENSOR), _p("b", TENSOR)), TENSOR, capability="compute"),),
    # -- synchronous PEACOCK-controlled HTTP servers -----------------------
    "server.listen": (NativeSignature((_p("host", S), _p("port", I)), I, capability="network"),),
    "server.port": (NativeSignature((_p("server", I),), I, capability="network"),),
    "server.accept": (NativeSignature((_p("server", I), _p("timeout_ms", I, 1000)), T.ListType(S), capability="network"),),
    "server.respond": (NativeSignature((_p("server", I), _p("request_id", S), _p("status", I), _p("body", S), _p("content_type", S, "text/plain; charset=utf-8")), U, capability="network"),),
    "server.close": (NativeSignature((_p("server", I),), U, capability="network"),),
    # -- motion ----------------------------------------------------------
    "motion.spring_steps": (
        NativeSignature(
            (
                _p("start", F),
                _p("target", F),
                _p("stiffness", F),
                _p("damping", F),
                _p("steps", I),
                _p("dt", F, 1.0 / 60.0),
            ),
            T.ListType(F),
        ),
    ),
    "motion.ease": (NativeSignature((_p("name", S), _p("t", F)), F),),
}

# Expanded native catalog (0.15.0): generated conventional families with
# Sanskrit technical names.  The original 174 entries above are unchanged.
_CATALOG_TYPES = {"I": I, "F": F, "B": B}
for _catalog_name, _catalog_spec in _CATALOG.COMMANDS.items():
    _catalog_params = tuple(
        _p(param_name, _CATALOG_TYPES[param_ty])
        for param_name, param_ty in _catalog_spec.params
    )
    NATIVES[_catalog_name] = (
        NativeSignature(_catalog_params, _CATALOG_TYPES[_catalog_spec.returns]),
    )

#: Human-readable descriptions used by tooling and tests.
NATIVE_DOCS: dict[str, str] = {
    "print": "Write a value to standard output followed by a newline.",
    "str": "Convert any PEACOCK value to its display string.",
    "len": "Length of a List, String, Tensor, Range or Dataset.",
    "range": "Half-open integer range [start, end) for for-loops.",
    "tensor": "Construct a tensor from nested numeric lists or another tensor.",
    "nn.train": "Train a model on a dataset; returns per-epoch loss values.",
    "graphics.aurora": "Render a deterministic procedural aurora field into a canvas.",
    "graphics.save": "Encode a canvas as a PNG file with optional tone mapping ('clip', 'aces', 'reinhard'). Requires the fs capability.",
    "graphics.present": "Hand a canvas to the host's presentation backend. Requires the ui capability and an attached backend.",
    "text.char_at": "Return the single-character String at an index.",
    "text.is_alpha": "True if a one-character String is a Unicode letter.",
    "text.ord": "Unicode code point of a one-character String.",
    "text.chr": "One-character String for a Unicode code point.",
    "abs": "Absolute value of an Int or Float.",
    "float": "Convert an Int or Float to Float (no implicit conversion is performed elsewhere).",
    "int": "Truncate a Float toward zero, or pass an Int through unchanged.",
    "panic": "Abort execution with an uncatchable runtime fault.",
    "type_name": "Display name of a value's runtime type.",
    # colour
    "colour.srgb": "Construct a colour from gamma-encoded sRGB components in [0, 1].",
    "colour.oklab": "Construct a colour from Oklab coordinates.",
    "colour.oklch": "Construct a colour from cylindrical Oklch coordinates (hue in degrees).",
    "colour.from_hex": "Parse #rrggbb or #rrggbbaa into a colour.",
    "colour.mix": "Interpolate two colours in Oklab at t in [0, 1].",
    "colour.lighten": "Increase Oklab lightness by amount.",
    "colour.darken": "Decrease Oklab lightness by amount.",
    "colour.rotate_hue": "Rotate the Oklch hue by degrees.",
    "colour.complement": "Colour with the hue rotated by 180 degrees.",
    "colour.luminance": "WCAG 2 relative luminance.",
    "colour.contrast": "WCAG contrast ratio between two colours (1 to 21).",
    "colour.palette": "Deterministic palette of count perceptually spaced colours.",
    "colour.to_css": "CSS string for a colour (sRGB or hex fallback).",
    # filesystem
    "fs.read_text": "Read a UTF-8 text file inside the sandbox. Requires the fs capability.",
    "fs.write_text": "Write a UTF-8 text file inside the sandbox. Requires the fs capability.",
    "fs.create_dir": "Create a directory (and missing parents) inside the filesystem sandbox. Requires the fs capability.",
    # graphics
    "graphics.canvas": "Create an RGBA canvas of the given integer dimensions.",
    "graphics.clear": "Replace every pixel with a colour.",
    "graphics.fill": "Alias of graphics.clear.",
    "graphics.rect": "Draw an anti-aliased axis-aligned rectangle.",
    "graphics.circle": "Draw an anti-aliased filled circle.",
    "graphics.line": "Draw an anti-aliased line segment with a width.",
    "graphics.gradient": "Fill a canvas with a multi-stop perceptual gradient at an angle.",
    "graphics.glow": "Add a soft radial light glow to a canvas.",
    # math
    "math.pi": "The constant pi.",
    "math.e": "Euler's number.",
    "math.sqrt": "Square root; negative inputs are runtime errors.",
    "math.pow": "Raise base to exponent as Floats.",
    "math.exp": "e raised to x.",
    "math.log": "Natural logarithm; non-positive inputs are runtime errors.",
    "math.log2": "Base-2 logarithm.",
    "math.sin": "Sine of an angle in radians.",
    "math.cos": "Cosine of an angle in radians.",
    "math.tan": "Tangent of an angle in radians.",
    "math.atan2": "Angle in radians for y/x, using both signs.",
    "math.floor": "Largest Int less than or equal to x.",
    "math.ceil": "Smallest Int greater than or equal to x.",
    "math.round": "Nearest Int, rounding halfway cases away from zero.",
    "math.min": "Smaller of two Floats.",
    "math.max": "Larger of two Floats.",
    "math.clamp": "Clamp x into [low, high].",
    # advanced colour
    "colour.mix_many": "Mix weighted colours in Oklab, Oklch, linear sRGB, encoded sRGB or approximate subtractive mode.",
    "colour.delta_e": "CIEDE2000 perceptual colour difference in CIELAB/D65.",
    "colour.gamut_map": "Reduce Oklch chroma until a colour fits sRGB.",
    "colour.adapt": "CAT02 chromatic adaptation to a standard white (D65, D50, A, C, E, D75, B).",
    "colour.tone_map": "Tone-map linear channels to display-linear [0, 1] ('aces' or 'reinhard').",
    "colour.wavelength": "Display colour of a monochromatic wavelength (360-830 nm) from CIE 1931 analytic CMFs.",
    "colour.temperature": "Normalised display colour of a black body at 100-100000 K (Planck spectrum).",
    # Sanskrit grammar
    "vyakarana.sutra": "Return one of all 3,983 attributed Aṣṭādhyāyī sūtra texts by numeric ID.",
    "vyakarana.sutra_count": "Number of sūtra texts in the local complete text corpus (3,983).",
    "vyakarana.search": "Search sūtra IDs, Devanagari text and labels with a bounded result limit.",
    "vyakarana.pratyahara": "Expand a Māheśvara pratyāhāra into Devanagari sounds.",
    "vyakarana.sandhi": "Apply the deterministic Pāṇinian sandhi rules (vowel, ayav, visarga, hal) to two padas.",
    "vyakarana.sandhi_rule": "Return the exact sūtra ID used by the sandhi engine.",
    "vyakarana.anuvritti": "Return inherited anuvṛtti terms and source sūtra references.",
    "vyakarana.adhikara_info": "Return adhikāra terms and source sūtra references.",
    "vyakarana.literature": "List connected literature and whether it is local text or catalogue-only.",
    "vyakarana.coverage": "Number of executable Pāṇinian rule IDs across sandhi, vibhakti, etc.; separate from text coverage.",
    "vyakarana.vibhakti": "Declined form for a prātipadika in a given vibhakti/vacana (e.g., राम प्रथमा एक → रामः).",
    "vyakarana.declension_table": "Full 8×3 declension table for a prātipadika.",
    "vyakarana.shabda_guess": "Guess prātipadika/vibhakti/vacana for a declined form.",
    "vyakarana.dhatu_rupa": "Conjugated verb form for dhātu/lakāra/puruṣa/vacana.",
    "vyakarana.conjugation_table": "Full conjugation table for a dhātu in a lakāra.",
    "vyakarana.list_dhatus": "List known dhātus with meaning and gaṇa.",
    "vyakarana.tin_analyze": "Analyze a verb form to dhātu/lakāra/puruṣa/vacana.",
    "vyakarana.samasa": "Analyze a compound's samāsa type and vigraha.",
    "vyakarana.samasa_vigraha": "Vigraha (expansion) of a samasta-pada.",
    "vyakarana.samasa_type": "Samāsa type of a compound.",
    "vyakarana.karaka": "Kāraka analysis of a sentence (padas → kāraka/vibhakti/sūtra).",
    "vyakarana.karaka_info": "Detail for a kāraka (sūtra, description).",
    "vyakarana.karaka_list": "List all defined kārakas.",
    "vyakarana.vyutpatti": "Stepwise derivation (prakriyā) of a word with sūtra citations.",
    "vyakarana.prakriti_vibhaga": "Prakṛti-pratyaya division of a word.",
    "vyakarana.validation_word": "Validate a single word's grammaticality (sādhu-tā).",
    "vyakarana.validation_sentence": "Validate a sentence's grammaticality and kāraka coherence.",
    "vyakarana.sutra_detail": "Detailed view of a sūtra (kind, adhikāra, anuvṛtti, domain, executable).",
    "vyakarana.rule_apply": "Apply ordered Pāṇinian rules to an input with conflict resolution (1.4.2).",
    "vyakarana.adhikara_scope": "List all sūtras within an adhikāra's scope.",
    "vyakarana.varna_class": "Phonological class of a varṇa (ac/hal/visarga etc.).",
    "vyakarana.viccheda": "Sandhi viccheda: split a conjoined form with ambiguity reporting.",
    "vyakarana.sandhi_validate": "Validate a sandhi combination against expected result and rule.",
    # native UI
    "ui.create": "Create a retained-mode Sanskrit-capable UI document.",
    "ui.panel": "Add a panel/container and return its integer node ID.",
    "ui.text": "Add a Unicode text node with explicit bounds and style.",
    "ui.button": "Add a semantic button preview node and return its ID.",
    "ui.link": "Add a safe relative/http/https/mailto link node.",
    "ui.flow": "Lay out children in a Sanskrit-named row or column flow.",
    "ui.grid": "Lay out children in a bounded equal-column grid.",
    "ui.bounds": "Return absolute x, y, width and height for a UI node.",
    "ui.hit_test": "Return the topmost node at a point, or -1.",
    "ui.audit": "Audit overflow, empty labels, WCAG contrast and 44px touch targets.",
    "ui.to_html": "Export a responsive accessible script-free HTML document.",
    "ui.save": "Write the exported UI HTML inside the fs sandbox.",
    "ui.node_count": "Number of UI nodes including the document root.",
    "ui.present": "Present a retained UI through an attached interactive host. Requires ui.",
    "ui.bind": "Bind a node/event kind to an inspectable action string with parent bubbling.",
    "ui.post_event": "Queue a bounded UI event and return its monotonic integer ID.",
    "ui.next_event": "Return the next homogeneous event record, optionally waiting up to 60 seconds.",
    "ui.pending_events": "Number of queued UI events.",
    "ui.set_text": "Mutate a text, button or link node and publish a new UI revision.",
    "ui.set_enabled": "Set whether a UI subtree accepts events.",
    "ui.focus": "Move keyboard focus to an enabled button or link node.",
    # 3-D
    "scene3d.create": "Create an empty software-rendered 3-D scene.",
    "scene3d.cube": "Add a cube mesh with position, size and linear colour material.",
    "scene3d.sphere": "Add a bounded UV-sphere mesh.",
    "scene3d.light": "Add one of at most 16 coloured point lights.",
    "scene3d.rotate": "Set object Euler rotation in the documented X/Y/Z order.",
    "scene3d.torus": "Add a smooth torus mesh with major/minor radii and segment counts.",
    "scene3d.terrain": "Add a procedural smooth height-field terrain mesh (value-noise fBm).",
    "scene3d.material": "Set Cook-Torrance roughness, metallic, specular and pattern on an object.",
    "scene3d.sky": "Set a two-colour vertical sky gradient background for renders.",
    "scene3d.render": "Cook-Torrance render with depth buffer, optional N x N supersampling, shadows and exposure.",
    "scene3d.triangle_count": "Total mesh triangle count before camera culling.",
    # agents
    "agent.create": "Create a bounded string-blackboard production-rule agent with a goal.",
    "agent.fact": "Set an inspectable agent blackboard fact.",
    "agent.rule": "Add a condition/action/effect rule with salience and positive planning cost.",
    "agent.plan": "Find a minimum-cost bounded action plan with Dijkstra search. Requires compute.",
    "agent.run": "Plan and execute actions, recording an inspectable trace. Requires compute.",
    "agent.get": "Read one blackboard fact; missing facts are errors.",
    "agent.status": "Return सज्ज, सिद्ध or स्थगित; never an AGI claim.",
    "agent.trace": "Return detailed executed action/effect records.",
    "agent.facts": "Return sorted key=value blackboard entries.",
    "agent.autonomous": "Run a host-configured bounded LLM/tool agent. Requires network; returns status, text, steps and trace records.",
    "gpu.backends": "List actually available compute backends: क्रमक and, only with a driver/device, त्वरक.",
    "gpu.info": "Inspect the selected backend and whether it is real hardware; स्वयम् may select CPU.",
    "gpu.add": "Equal-shape float tensor addition on क्रमक or त्वरक. Requires compute.",
    "gpu.multiply": "Equal-shape float tensor multiplication on क्रमक or त्वरक. Requires compute.",
    "gpu.relu": "Float tensor ReLU on क्रमक or त्वरक. Requires compute.",
    "gpu.matmul": "Rank-2 float matrix multiplication on क्रमक or त्वरक. Requires compute.",
    "server.listen": "Bind a bounded synchronous HTTP server on a numeric IP/port; return a host handle. Requires network.",
    "server.port": "Return the actual bound port (useful when listening on port 0). Requires network.",
    "server.accept": "Accept one request or return [] on timeout; record is id/method/target/headers-json/UTF-8 body. Requires network.",
    "server.respond": "Finish the outstanding request with a bounded text response. Requires network.",
    "server.close": "Close a server handle, listener and outstanding connection. Requires network.",
    # motion
    "motion.ease": "Evaluate a named easing curve at t in [0, 1].",
    "motion.spring_steps": "Simulate a damped spring and return step samples.",
    # neural networks
    "nn.parameter": "Create a Float32 tensor that tracks gradients. Requires compute.",
    "nn.mse": "Mean-squared error between two equally shaped tensors.",
    "nn.cross_entropy": "Mean cross-entropy between logits and one-hot labels.",
    "nn.max_abs_diff": "Maximum absolute elementwise difference between two tensors.",
    "nn.xor": "The canonical four-example XOR dataset.",
    "nn.spiral": "Generate a deterministic two-arm spiral dataset.",
    "nn.dataset": "Wrap feature and label tensors as a dataset.",
    "nn.train": "Train a model and return per-epoch losses (the report is available to the host).",
    "nn.accuracy": "Accuracy of a trained model on a dataset.",
    "nn.loss": "Loss of a trained model on a dataset for a named objective.",
    "nn.predict": "Logits for one input tensor.",
    "nn.conv2d": "2-D convolution (NCHW input, OIHW weight, zero padding) with reverse-mode gradients.",
    "nn.solve": "Solve A x = b for a square matrix A via LU with partial pivoting; singular matrices fault.",
    "nn.save": "Serialise a model to a .ज्ञान file. Requires fs and compute.",
    "nn.load": "Load a model from a .ज्ञान file. Requires fs and compute.",
    # process and text
    "process.args": "Command-line arguments passed by the host to the program.",
    "text.is_digit": "True if a one-character String is a Unicode decimal digit.",
    "text.is_alnum": "True if a one-character String is a Unicode letter or decimal digit.",
    "text.is_mark": "True if a one-character String is a Unicode combining mark (including Devanagari mātrās).",
    "text.is_space": "True if a one-character String is Unicode whitespace.",
    "text.split_lines": "Split a String on line boundaries, discarding the separators.",
}

for _catalog_name, _catalog_spec in _CATALOG.COMMANDS.items():
    NATIVE_DOCS[_catalog_name] = _catalog_spec.doc_en

#: Namespaces that can be imported with ``use``. Derived from NATIVES.
_ns_sets: dict[str, set[str]] = {}
for _name in NATIVES:
    if "." in _name:
        _ns, _member = _name.split(".", 1)
        _ns_sets.setdefault(_ns, set()).add(_member)
NAMESPACES: dict[str, tuple[str, ...]] = {
    ns: tuple(sorted(members)) for ns, members in _ns_sets.items()
}

GLOBAL_NATIVES: dict[str, tuple[NativeSignature, ...]] = {
    name: sigs for name, sigs in NATIVES.items() if "." not in name
}

#: Properties of built-in types: (type category, property) -> result type.
PROPERTIES: dict[tuple[str, str], T.Type] = {
    ("Tensor", "rank"): I,
    ("Tensor", "shape"): T.ListType(I),
    ("Tensor", "dtype"): S,
    ("Tensor", "size"): I,
    ("Tensor", "grad"): T.TensorType("Float32", None),
    ("Tensor", "requires_grad"): B,
    ("Canvas", "width"): I,
    ("Canvas", "height"): I,
    ("Model", "parameter_count"): I,
    ("Dataset", "size"): I,
    ("Dataset", "features"): T.TensorType("Float32", None),
    ("Dataset", "labels"): T.TensorType("Float32", None),
}

#: Methods of built-in types. ``ELEM`` denotes the receiver's element type and
#: is resolved by the checker; ``TENSOR`` denotes a shape-dynamic tensor.
ELEM = "<elem>"
TENSOR_PLACEHOLDER = "<tensor>"

METHODS: dict[tuple[str, str], tuple[tuple[T.Type | str, ...], T.Type | str | None, str | None]] = {
    # List
    ("List", "len"): ((), I, None),
    ("List", "push"): ((ELEM,), U, None),
    ("List", "pop"): ((), ELEM, None),
    ("List", "get"): ((I,), ELEM, None),
    ("List", "contains"): ((ELEM,), B, None),
    ("List", "index_of"): ((ELEM,), I, None),
    ("List", "join"): ((S,), S, None),
    ("List", "sort"): ((), U, None),
    ("List", "reverse"): ((), U, None),
    # String
    ("String", "len"): ((), I, None),
    ("String", "upper"): ((), S, None),
    ("String", "lower"): ((), S, None),
    ("String", "trim"): ((), S, None),
    ("String", "contains"): ((S,), B, None),
    ("String", "starts_with"): ((S,), B, None),
    ("String", "ends_with"): ((S,), B, None),
    ("String", "split"): ((S,), T.ListType(S), None),
    ("String", "replace"): ((S, S), S, None),
    ("String", "substring"): ((I, I), S, None),
    ("String", "reverse"): ((), S, None),
    # Tensor
    ("Tensor", "sum"): ((), F, None),
    ("Tensor", "mean"): ((), F, None),
    ("Tensor", "max"): ((), F, None),
    ("Tensor", "min"): ((), F, None),
    ("Tensor", "exp"): ((), TENSOR_PLACEHOLDER, None),
    ("Tensor", "log"): ((), TENSOR_PLACEHOLDER, None),
    ("Tensor", "sqrt"): ((), TENSOR_PLACEHOLDER, None),
    ("Tensor", "abs"): ((), TENSOR_PLACEHOLDER, None),
    ("Tensor", "relu"): ((), TENSOR_PLACEHOLDER, None),
    ("Tensor", "tanh"): ((), TENSOR_PLACEHOLDER, None),
    ("Tensor", "sigmoid"): ((), TENSOR_PLACEHOLDER, None),
    ("Tensor", "softmax"): ((), TENSOR_PLACEHOLDER, None),
    ("Tensor", "reshape"): ((T.ListType(I),), TENSOR_PLACEHOLDER, None),
    ("Tensor", "transpose"): ((), TENSOR_PLACEHOLDER, None),
    ("Tensor", "matmul"): ((TENSOR_PLACEHOLDER,), TENSOR_PLACEHOLDER, None),
    ("Tensor", "backward"): ((), U, "compute"),
    ("Tensor", "zero_grad"): ((), U, "compute"),
    ("Tensor", "item"): ((), F, None),
    # Range / Dataset / Canvas / Model / Color
    ("Range", "len"): ((), I, None),
    ("Dataset", "features"): ((), T.TensorType("Float32", None), None),
    ("Dataset", "labels"): ((), T.TensorType("Float32", None), None),
    ("Dataset", "size"): ((), I, None),
    ("Canvas", "save"): ((S,), U, "fs"),
    ("Model", "predict"): ((T.TensorType("Float32", None),), T.TensorType("Float32", None), "compute"),
    ("Model", "summary"): ((), S, None),
    ("Color", "css"): ((), S, None),
    ("Color", "luminance"): ((), F, None),
}

#: Model declaration methods: method name -> (param types, return type, capability)
MODEL_DECL_METHODS: dict[str, tuple[tuple[NativeParam, ...], T.Type, str | None]] = {
    "init": ((_p("seed", I, 0),), T.ModelType, "compute"),
}

TRAINING_DECL_METHODS: dict[str, tuple[tuple[NativeParam, ...], T.Type, str | None]] = {
    "run": ((_p("model", MODEL), _p("dataset", DATASET)), T.ListType(F), "compute"),
    "evaluate": ((_p("model", MODEL), _p("dataset", DATASET)), F, "compute"),
}


def resolve_overload(
    overloads: tuple[NativeSignature, ...], arg_types: list[T.Type]
) -> NativeSignature | None:
    """Pick the first overload compatible with ``arg_types`` (exact/assignable matching)."""
    for sig in overloads:
        if len(arg_types) < sig.required_count or len(arg_types) > len(sig.params):
            continue
        ok = True
        for arg, param in zip(arg_types, sig.params):
            if param.ty == ANY:
                continue
            if not T.is_assignable(arg, param.ty):
                ok = False
                break
        if ok:
            return sig
    return None


def namespace_members(ns: str) -> tuple[str, ...]:
    return NAMESPACES.get(ns, ())
