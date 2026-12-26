"""The PEACOCK lexer.

Hand-written scanner, no regular expressions, with precise spans and recovery.
Lexical rules are documented in ``SPECIFICATION.md`` §3.
"""

from __future__ import annotations

from peacock.sanskrit import (
    INTERNAL_TO_SOURCE,
    LEGACY_STANDARD_WORDS,
    ascii_digits,
    identifier_scripts,
    is_decimal_digit,
    is_identifier_continue,
    is_identifier_start,
    is_strict_identifier_character,
    normalize_identifier,
)

from .diagnostics import DiagnosticBag, Span
from .tokens import KEYWORDS, LEGACY_SOURCE_WORDS, Token, TokenKind

_ESCAPES = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    "\\": "\\",
    '"': '"',
    "'": "'",
    "0": "\0",
}

_PUNCT2 = {
    "**": TokenKind.POWER,
    "==": TokenKind.EQ,
    "!=": TokenKind.NE,
    "<=": TokenKind.LE,
    ">=": TokenKind.GE,
    "->": TokenKind.ARROW,
    "+=": TokenKind.PLUS_ASSIGN,
    "-=": TokenKind.MINUS_ASSIGN,
    "*=": TokenKind.STAR_ASSIGN,
    "/=": TokenKind.SLASH_ASSIGN,
    "%=": TokenKind.PERCENT_ASSIGN,
    "..": TokenKind.DOTDOT,
}

_PUNCT1 = {
    "+": TokenKind.PLUS,
    "-": TokenKind.MINUS,
    "*": TokenKind.STAR,
    "/": TokenKind.SLASH,
    "%": TokenKind.PERCENT,
    "<": TokenKind.LT,
    ">": TokenKind.GT,
    "=": TokenKind.ASSIGN,
    ".": TokenKind.DOT,
    ",": TokenKind.COMMA,
    ":": TokenKind.COLON,
    ";": TokenKind.SEMICOLON,
    "(": TokenKind.LPAREN,
    ")": TokenKind.RPAREN,
    "{": TokenKind.LBRACE,
    "}": TokenKind.RBRACE,
    "[": TokenKind.LBRACKET,
    "]": TokenKind.RBRACKET,
    "?": TokenKind.QUESTION,
}


# Additive numeral signs (योगपद्धतिः): Brahmi U+11052..U+11065 (1-9, 10-90, 100,
# 1000; U+1107F is the multiply joiner) and Kharoshthi U+10A40..U+10A47
# (1, 2, 3, 4, 10, 20, 100, 1000). Mirrors पद_ब्राह्मीमानम् in the native
# lexer (सङ्कलक/पदविभाग.सूत्र); positional digits of every script are already
# accepted through is_decimal_digit (Unicode Nd).
_BRAHMI_VALUES = {
    **{0x11052 + i: i + 1 for i in range(9)},
    **{0x1105B + i: (i + 1) * 10 for i in range(9)},
    0x11064: 100,
    0x11065: 1000,
}
_KHAROSHTHI_VALUES = {
    0x10A40: 1, 0x10A41: 2, 0x10A42: 3, 0x10A43: 4,
    0x10A44: 10, 0x10A45: 20, 0x10A46: 100, 0x10A47: 1000,
}
_BRAHMI_JOINER = 0x1107F


def _is_additive_numeral(ch: str) -> bool:
    cp = ord(ch)
    return 0x11052 <= cp <= 0x11065 or 0x10A40 <= cp <= 0x10A47




class Lexer:
    def __init__(self, source: str, file: str = "<source>", *, strict: bool = False):
        self.source = source
        self.file = file
        self.strict = strict
        self.diag = DiagnosticBag()
        self.pos = 0
        self.line = 1
        self.column = 1
        self.length = len(source)

    # -- low level ---------------------------------------------------------
    def _peek(self, offset: int = 0) -> str:
        i = self.pos + offset
        return self.source[i] if i < self.length else ""

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def _span_from(self, start: int, line: int, col: int) -> Span:
        return Span(start, self.pos, line, col)

    # -- scanning ----------------------------------------------------------
    def scan(self) -> list[Token]:
        tokens: list[Token] = []
        while self.pos < self.length:
            ch = self._peek()
            if ch in " \t\r\n":
                self._advance()
                continue
            start, line, col = self.pos, self.line, self.column
            if ch == "/" and self._peek(1) == "/":
                self._line_comment()
                continue
            if ch == "/" and self._peek(1) == "*":
                self._block_comment(start, line, col)
                continue
            if is_decimal_digit(ch) or _is_additive_numeral(ch):
                tok = self._number(start, line, col)
                if tok is not None:
                    tokens.append(tok)
                continue
            if is_identifier_start(ch):
                tokens.append(self._identifier(start, line, col))
                continue
            if ch == '"':
                tok = self._string(start, line, col)
                if tok is not None:
                    tokens.append(tok)
                continue
            two = self.source[self.pos : self.pos + 2]
            if two in _PUNCT2:
                self._advance()
                self._advance()
                tokens.append(Token(_PUNCT2[two], two, None, self._span_from(start, line, col)))
                continue
            if ch in _PUNCT1 and two != "=>":
                self._advance()
                tokens.append(Token(_PUNCT1[ch], ch, None, self._span_from(start, line, col)))
                continue
            # Targeted diagnostics for plausible-but-unsupported syntax.
            if ch in "&|":
                self.diag.error(
                    "PE1003",
                    f"bitwise/logical operator {ch!r} is not part of PEACOCK 0.3",
                    self._span_from(start, line, col),
                    hint="use the keywords 'तथा' and 'वा' for boolean logic",
                )
            elif ch == "!":
                self.diag.error(
                    "PE1004",
                    "unexpected '!'; use the keyword 'न' for logical negation",
                    self._span_from(start, line, col),
                )
            elif ch == "=" and self._peek(1) == ">":
                self.diag.error(
                    "PE1005",
                    "match arms ('=>') are reserved but match expressions are not implemented in 0.3",
                    self._span_from(start, line, col),
                )
                self._advance()
                self._advance()
                continue
            elif ch == "@":
                self.diag.error("PE1006", "decorators ('@') are not part of PEACOCK 0.3", self._span_from(start, line, col))
            else:
                self.diag.error(
                    "PE1002",
                    f"invalid character {ch!r}",
                    self._span_from(start, line, col),
                )
            self._advance()
        end = Span(self.pos, self.pos, self.line, self.column)
        tokens.append(Token(TokenKind.EOF, "", None, end))
        return tokens

    def _line_comment(self) -> None:
        while self.pos < self.length and self._peek() != "\n":
            self._advance()

    def _block_comment(self, start: int, line: int, col: int) -> None:
        self._advance()
        self._advance()
        depth = 1
        while self.pos < self.length and depth > 0:
            if self._peek() == "/" and self._peek(1) == "*":
                depth += 1
                self._advance()
                self._advance()
            elif self._peek() == "*" and self._peek(1) == "/":
                depth -= 1
                self._advance()
                self._advance()
            else:
                self._advance()
        if depth > 0:
            self.diag.error(
                "PE1001",
                "unterminated block comment",
                self._span_from(start, line, col),
                hint="close the comment with '*/'; block comments nest",
            )

    def _identifier(self, start: int, line: int, col: int) -> Token:
        while self.pos < self.length and is_identifier_continue(self._peek()):
            self._advance()
        text = self.source[start : self.pos]
        normalised = normalize_identifier(text)
        span = self._span_from(start, line, col)
        if self.strict and text != normalised:
            self.diag.error(
                "PE1105",
                f"identifier '{text}' is not in NFC normal form",
                span,
                hint="write the identifier in its precomposed (NFC) spelling",
            )
        kind = KEYWORDS.get(normalised)
        if kind is not None:
            return Token(kind, text, None, span)
        legacy_replacement = LEGACY_SOURCE_WORDS.get(normalised)
        if legacy_replacement is None and normalised in LEGACY_STANDARD_WORDS:
            legacy_replacement = INTERNAL_TO_SOURCE.get(normalised)
        if legacy_replacement is not None:
            self.diag.error(
                "PE1007",
                f"English source word '{normalised}' is not accepted; use Sanskrit '{legacy_replacement}'",
                span,
                hint="PEACOCK has one native Sanskrit source language, not an English compatibility dialect",
            )
        scripts = identifier_scripts(normalised)
        if "other" in scripts:
            self.diag.error(
                "PE1102",
                f"identifier '{text}' uses a script outside Devanagari and Latin",
                span,
                hint="confusable-script identifiers are rejected (UTS #39); use Devanagari or Latin letters only",
            )
        elif "devanagari" in scripts and "latin" in scripts:
            self.diag.error(
                "PE1103",
                f"identifier '{text}' mixes Devanagari and Latin letters in one name",
                span,
                hint="one identifier, one script (UTS #39); spell the name wholly in Devanagari or wholly in Latin",
            )
        elif self.strict and legacy_replacement is None and (
            any(not is_strict_identifier_character(ch) for ch in text)
        ):
            self.diag.error(
                "PE1101",
                f"identifier '{text}' violates strict source mode",
                span,
                hint="देवनागरीलिपिं प्रयुङ्क्ताम्। strict identifiers allow Devanagari letters, marks, digits and underscore; strings, comments, URLs and FFI names stay exempt",
            )
        # The lexer cannot know whether a word names a user symbol or standard
        # vocabulary, so it keeps the NFC source spelling. The parser and the
        # semantic analyser call ``internalise`` where only standard names fit.
        return Token(TokenKind.IDENT, text, normalised, span)

    def _check_strict_number(self, text: str, start: int, line: int, col: int) -> None:
        """Strict source mode accepts Devanagari digits in numeric literals.

        Non-Devanagari digits and the Latin letters used by radix prefixes
        (``0x``/``0b``/``0o``) and exponent markers (``e``/``E``) are
        rejected; Devanagari numerals are the canonical representation.
        """
        if not self.strict:
            return
        if any(ch not in "०१२३४५६७८९._" for ch in text):
            self.diag.error(
                "PE1104",
                f"numeric literal '{text}' violates strict source mode",
                self._span_from(start, line, col),
                hint="देवनागरी-अङ्कान् प्रयुङ्क्ताम्। use Devanagari digits (०-९) only; radix prefixes (0x/0b/0o) and exponent markers (e/E) are not available in strict source",
            )

    def _additive_number(self, start: int, line: int, col: int) -> Token | None:
        """Brahmi/Kharoshthi additive literal: a run of number signs whose
        values sum (Kharoshthi 100/1000 signs multiply the pending group)."""
        brahmi = 0x11052 <= ord(self._peek()) <= 0x11065
        values = _BRAHMI_VALUES if brahmi else _KHAROSHTHI_VALUES
        value = 0
        group = 0
        while self.pos < self.length:
            part = values.get(ord(self._peek()))
            if part is None:
                break
            self._advance()
            if brahmi:
                if part in (100, 1000) and self.pos < self.length and self._peek() == chr(_BRAHMI_JOINER):
                    self._advance()
                    mult = values.get(ord(self._peek())) if self.pos < self.length else None
                    if mult is None or not 1 <= mult <= 9:
                        self.diag.error(
                            "PE1011",
                            "Brahmi joiner must be followed by a unit sign (१-९)",
                            self._span_from(start, line, col),
                        )
                        return None
                    self._advance()
                    part *= mult
                value += part
            elif part in (100, 1000):
                value += (group or 1) * part
                group = 0
            else:
                group += part
            if value + group > 2**63 - 1:
                self.diag.error(
                    "PE1013",
                    "integer literal does not fit in Int (signed 64-bit)",
                    self._span_from(start, line, col),
                )
                return None
        value += group
        text = self.source[start : self.pos]
        self._check_strict_number(text, start, line, col)
        return Token(TokenKind.INT, text, value, self._span_from(start, line, col))

    def _number(self, start: int, line: int, col: int) -> Token | None:
        if _is_additive_numeral(self._peek()):
            return self._additive_number(start, line, col)
        # Radix prefixes.
        if self._peek() == "0" and self._peek(1) in ("x", "X", "b", "B", "o", "O"):
            prefix = self._peek(1).lower()
            base = {"x": 16, "b": 2, "o": 8}[prefix]
            self._advance()
            self._advance()
            digits_start = self.pos
            while self.pos < self.length and (self._peek().isalnum() or self._peek() == "_"):
                self._advance()
            raw_digits = self.source[digits_start : self.pos]
            if not raw_digits:
                self.diag.error(
                    "PE1010",
                    f"expected digits after '0{prefix}'",
                    self._span_from(start, line, col),
                )
                return None
            if not raw_digits.strip("_") or "__" in raw_digits or raw_digits.startswith("_") or raw_digits.endswith("_"):
                self.diag.error(
                    "PE1012",
                    f"invalid numeric literal '{self.source[start:self.pos]}': underscores must separate digits",
                    self._span_from(start, line, col),
                )
                return None
            digits = ascii_digits(raw_digits.replace("_", ""))
            if not digits:
                self.diag.error(
                    "PE1010",
                    f"expected digits after '0{prefix}'",
                    self._span_from(start, line, col),
                )
                return None
            try:
                value = int(digits, base)
            except ValueError:
                self.diag.error(
                    "PE1011",
                    f"invalid base-{base} integer literal '0{prefix}{digits}'",
                    self._span_from(start, line, col),
                )
                return None
            text = self.source[start : self.pos]
            self._check_strict_number(text, start, line, col)
            return Token(TokenKind.INT, text, value, self._span_from(start, line, col))

        while self.pos < self.length and (is_decimal_digit(self._peek()) or self._peek() == "_"):
            self._advance()
        is_float = False
        if self._peek() == "." and is_decimal_digit(self._peek(1)):
            is_float = True
            self._advance()
            while self.pos < self.length and (is_decimal_digit(self._peek()) or self._peek() == "_"):
                self._advance()
        if self._peek() in ("e", "E"):
            # Exponent must be followed by an optional sign and at least one digit.
            j = 1
            if self._peek(j) in ("+", "-"):
                j += 1
            if is_decimal_digit(self._peek(j)):
                is_float = True
                self._advance()
                if self._peek() in ("+", "-"):
                    self._advance()
                while self.pos < self.length and (is_decimal_digit(self._peek()) or self._peek() == "_"):
                    self._advance()

        text = self.source[start : self.pos]
        clean = ascii_digits(text.replace("_", ""))
        if (
            "__" in text
            or text.startswith("_")
            or text.endswith("_")
            or "._" in text
            or "_." in text
            or "_e" in text
            or "_E" in text
        ):
            self.diag.error(
                "PE1012",
                f"invalid numeric literal '{text}': underscores must separate digits",
                self._span_from(start, line, col),
            )
            return None
        self._check_strict_number(text, start, line, col)
        try:
            if is_float:
                return Token(TokenKind.FLOAT, text, float(clean), self._span_from(start, line, col))
            value = int(clean, 10)
            if not (-(2**63) <= value < 2**63):
                self.diag.error(
                    "PE1013",
                    f"integer literal {value} does not fit in Int (signed 64-bit)",
                    self._span_from(start, line, col),
                )
                return None
            return Token(TokenKind.INT, text, value, self._span_from(start, line, col))
        except ValueError:
            self.diag.error("PE1014", f"invalid numeric literal '{text}'", self._span_from(start, line, col))
            return None

    def _string(self, start: int, line: int, col: int) -> Token | None:
        self._advance()  # opening quote
        parts: list[str] = []
        while True:
            if self.pos >= self.length:
                self.diag.error(
                    "PE1020",
                    "unterminated string literal",
                    self._span_from(start, line, col),
                    hint="add a closing double quote",
                )
                return None
            ch = self._peek()
            if ch == "\n":
                self.diag.error(
                    "PE1021",
                    "string literals may not span lines",
                    self._span_from(start, line, col),
                    hint=r"use the escape sequence \n for a newline",
                )
                return None
            if ch == '"':
                self._advance()
                return Token(
                    TokenKind.STRING,
                    self.source[start : self.pos],
                    "".join(parts),
                    self._span_from(start, line, col),
                )
            if ch == "\\":
                self._advance()
                esc = self._peek()
                if esc == "u":
                    self._advance()
                    if self._peek() != "{":
                        self.diag.error(
                            "PE1022",
                            "expected '{' after '\\u'",
                            self._span_from(start, line, col),
                            hint=r"the form is \u{1F426}",
                        )
                        return None
                    self._advance()
                    hex_start = self.pos
                    while self.pos < self.length and self._peek() != "}":
                        self._advance()
                    hex_digits = self.source[hex_start : self.pos]
                    if self._peek() != "}":
                        self.diag.error("PE1023", "unterminated unicode escape", self._span_from(start, line, col))
                        return None
                    self._advance()
                    try:
                        code = int(hex_digits, 16)
                        # A lone surrogate is not a scalar value and has no UTF-8 form.
                        if 0xD800 <= code <= 0xDFFF:
                            raise ValueError(code)
                        parts.append(chr(code))
                    except (ValueError, OverflowError):
                        self.diag.error(
                            "PE1024",
                            f"invalid unicode escape '\\u{{{hex_digits}}}'",
                            self._span_from(start, line, col),
                        )
                        return None
                    continue
                if esc == "":
                    self.diag.error("PE1020", "unterminated string literal", self._span_from(start, line, col))
                    return None
                if esc not in _ESCAPES:
                    self.diag.error(
                        "PE1025",
                        f"unknown escape sequence '\\{esc}'",
                        self._span_from(start, line, col),
                        hint="supported escapes: \\n \\t \\r \\\\ \\\" \\' \\0 \\u{...}",
                    )
                    self._advance()
                    continue
                parts.append(_ESCAPES[esc])
                self._advance()
                continue
            parts.append(ch)
            self._advance()


def lex(source: str, file: str = "<source>", *, strict: bool = False) -> tuple[list[Token], DiagnosticBag]:
    """Lex ``source`` and return tokens (always ending with EOF) plus diagnostics.

    With ``strict=True`` the lexer enforces the strict source profile:
    Devanagari identifiers and digits only, NFC input (PE1101/PE1104/PE1105).
    """

    lexer = Lexer(source, file, strict=strict)
    tokens = lexer.scan()
    return tokens, lexer.diag


def tokenize_for_test(source: str) -> list[Token]:
    tokens, diag = lex(source)
    if diag.has_errors:
        raise ValueError(diag.render_all(source))
    return tokens
