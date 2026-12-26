#!/usr/bin/env python3
"""Independent reference for tests/native/integer.सूत्र.

Writes the native regression for the सूक्ष्माङ्क library and for the modular
operator words and base literals of सङ्कलक.  Expected values come from Python's
arbitrary-precision integers, not from the native implementation.  The native
test is checked in and runs without this file; rerun this only to change the
vectors:

    python3 tests/fixtures/integer/generate.py > tests/native/integer.सूत्र

Deterministic: fixed seed, no clock, no environment.
"""
import random
import sys

SEED = 20261226
M = 1 << 64
DEV = "०१२३४५६७८९"
HEXD = DEV + "अआइईउऊ"
rnd = random.Random(SEED)


def dev(n):
    s = str(abs(n))
    out = "".join(DEV[int(c)] for c in s)
    return ("-" + out) if n < 0 else out


def hx(v):
    """64-bit word as a native base-16 literal (two's complement)."""
    v %= M
    return "०ष" + "".join(HEXD[(v >> (60 - 4 * i)) & 15] for i in range(16))


def signed(v):
    v %= M
    return v - M if v >> 63 else v


EDGE = [0, 1, 2, M - 1, M - 2, 1 << 63, (1 << 63) - 1, (1 << 63) + 1, 0xFFFFFFFF, 1 << 32, (1 << 32) + 1,
        0x8000000080000000, 0x0123456789ABCDEF, 0xFEDCBA9876543210]


def words(n):
    return EDGE + [rnd.getrandbits(64) for _ in range(n)]


def pairs(n):
    out = [(a, b) for a in EDGE[:6] for b in EDGE[:6]]
    out += [(rnd.getrandbits(64), rnd.getrandbits(64)) for _ in range(n)]
    out += [(rnd.getrandbits(64), rnd.getrandbits(rnd.randrange(1, 64))) for _ in range(n)]
    return out


def mulhi_signed(a, b):
    return (signed(a) * signed(b)) >> 64


lines = []
count = [0]
groups = []


def group(name):
    groups.append((name, []))


def check(label, expr, expected):
    count[0] += 1
    groups[-1][1].append(f'    दोषाः += समम्("{label}", {expr}, {expected});')


def check_bool(label, expr, expected):
    check(label, f"सत्यमानम्({expr})", "१" if expected else "०")


def check_text(label, expr, expected):
    count[0] += 1
    groups[-1][1].append(f'    दोषाः += पाठसमम्("{label}", {expr}, "{expected}");')


def check_fault(label, call):
    count[0] += 1
    groups[-1][1].append(f'    दोषाः += दोषापेक्षा("{label}", {call});')


def lst(ws):
    return "[" + ", ".join(hx(w) for w in ws) + "]"


def limbs(v, n):
    return [(v >> (64 * i)) & (M - 1) for i in range(n)]


def hexjoin(ws):
    return "".join(f"{w:016x}" for w in reversed(ws))


# ---------------------------------------------------------------- literals
group("आधाराङ्काः")
check("lit-ff", "०षऊऊ", dev(255))
check("lit-vowels", "०षअआइईउऊ", dev(0xABCDEF))
check("lit-underscore", "०ष१_०००_०", dev(0x10000))
check("lit-leading-zeros", "०ष००००००००००००००००००१२", dev(0x12))
check("lit-max", "०ष७ऊऊऊऊऊऊऊऊऊऊऊऊऊऊऊ", dev((1 << 63) - 1))
check("lit-min", "०ष८०००००००००००००००", "-९२२३३७२०३६८५४७७५८०७ - १")
check("lit-minus-one", "०षऊऊऊऊ_ऊऊऊऊ_ऊऊऊऊ_ऊऊऊऊ", "-१")
check("lit-neg-in-expr", "२ * ०षऊऊऊऊऊऊऊऊऊऊऊऊऊऊऊउ + १", "-३")
check("lit-bin", "०द१०१०", dev(10))
check("lit-bin-underscore", "०द१०००_००००", dev(128))
check("lit-bin-top", "०द" + "१" * 64, "-१")
check("lit-bin-63", "०द" + "१" * 63, dev((1 << 63) - 1))
check("lit-zero", "०ष०", "०")

# ---------------------------------------------------------------- operator words
group("चक्रगणितपदानि")
for i, (a, b) in enumerate(pairs(12)):
    check(f"wadd#{i}", f"{hx(a)} चक्रयोग {hx(b)}", hx(a + b))
    check(f"wsub#{i}", f"{hx(a)} चक्रान्तर {hx(b)}", hx(a - b))
    check(f"wmul#{i}", f"{hx(a)} चक्रगुण {hx(b)}", hx(a * b))
group("गतिपदानि")
for i, a in enumerate(words(10)):
    for n in (0, 1, 7, 31, 32, 33, 63, rnd.randrange(64)):
        check(f"lsr#{i}/{n}", f"{hx(a)} शून्यगति {dev(n)}", hx(a >> n))
        check(f"rol#{i}/{n}", f"{hx(a)} वामावर्त {dev(n)}", hx((a << n) | (a >> ((64 - n) % 64))))
        check(f"ror#{i}/{n}", f"{hx(a)} दक्षिणावर्त {dev(n)}", hx((a >> n) | (a << ((64 - n) % 64))))
# precedence: चक्रगुण binds like *, चक्रयोग like +, rotations like shifts.
check("prec-1", "३ चक्रगुण ५ चक्रयोग २", dev(17))
check("prec-2", "२ चक्रयोग ३ चक्रगुण ५", dev(17))
check("prec-3", "१ वामावर्त २ चक्रयोग १", dev(8))
check("prec-4", "१ चक्रयोग १ शून्यगति १", dev(1))
check("prec-5", "७ उभय ३ चक्रयोग १", dev(4))
for word in ("शून्यगति", "वामावर्त", "दक्षिणावर्त"):
    for n in (64, -1, 1000):
        check_fault(f"count-{word}-{n}", f'गतिदोषः("{word}", {dev(n)})')

# Unary minus must trap exactly on the minimum integer, whatever the processor
# flags left behind by an earlier comparison or modular subtraction.  (AArch64
# used a negation that set no flags and then tested a stale overflow flag.)
group("ऋणीकरणम्")
check_fault("neg-min", f"ऋणदोषः({hx(1 << 63)})")
check_text("neg-max", f"ऋणदोषः({hx((1 << 63) - 1)})", str(-((1 << 63) - 1)))
check("neg-after-compare", f"तुलनोत्तरऋणम्({hx(1 << 63)}, ५)", "-५")
check("neg-after-wrap", f"चक्रोत्तरऋणम्({hx(1 << 63)}, ५)", "-५")
check("neg-zero", "तुलनोत्तरऋणम्(०, ०)", "०")

# ---------------------------------------------------------------- selection
group("वरणम्")
for i, (a, b) in enumerate(pairs(6)):
    check(f"select1#{i}", f"सूक्ष्म_वरणम्(१, {hx(a)}, {hx(b)})", hx(a))
    check(f"select0#{i}", f"सूक्ष्म_वरणम्(०, {hx(a)}, {hx(b)})", hx(b))
    check(f"eq#{i}", f"सूक्ष्म_समता({hx(a)}, {hx(b)})", dev(int(a == b)))
    check(f"ult#{i}", f"सूक्ष्म_न्यूनता({hx(a)}, {hx(b)})", dev(int(a < b)))
    check(f"slt#{i}", f"सूक्ष्म_चिह्नन्यूनता({hx(a)}, {hx(b)})", dev(int(signed(a) < signed(b))))
    check_bool(f"ultb#{i}", f"सूक्ष्म_अचिह्नन्यूनम्({hx(a)}, {hx(b)})", a < b)
    check(f"ucmp#{i}", f"सूक्ष्म_अचिह्नतुलना({hx(a)}, {hx(b)})", dev((a > b) - (a < b)))
for i, a in enumerate(words(6)):
    check(f"iszero#{i}", f"सूक्ष्म_शून्यता({hx(a)})", dev(int(a == 0)))
    check(f"eqself#{i}", f"सूक्ष्म_समता({hx(a)}, {hx(a)})", "१")
check("mask1", "सूक्ष्म_आवरणम्(१)", "-१")
check("mask0", "सूक्ष्म_आवरणम्(०)", "०")
for i in range(4):
    a = [rnd.getrandbits(64) for _ in range(5)]
    b = [rnd.getrandbits(64) for _ in range(5)]
    check_text(f"cswap1#{i}", f"विनिमयपाठः(१, {lst(a)}, {lst(b)})", hexjoin(b) + "/" + hexjoin(a))
    check_text(f"cswap0#{i}", f"विनिमयपाठः(०, {lst(a)}, {lst(b)})", hexjoin(a) + "/" + hexjoin(b))
    check_text(f"ccopy1#{i}", f"प्रतिलिपिपाठः(१, {lst(a)}, {lst(b)})", hexjoin(b))
    check_text(f"ccopy0#{i}", f"प्रतिलिपिपाठः(०, {lst(a)}, {lst(b)})", hexjoin(a))
    check(f"listeq#{i}", f"सूक्ष्म_सूचीसमता({lst(a)}, {lst(a)})", "१")
    check(f"listne#{i}", f"सूक्ष्म_सूचीसमता({lst(a)}, {lst(a[:4] + [a[4] ^ (1 << rnd.randrange(64))])})", "०")
check("listlen", "सूक्ष्म_सूचीसमता([१, २], [१, २, ३])", "०")
check_fault("cswap-length", "विनिमयदोषः()")

# ---------------------------------------------------------------- unsigned
group("अचिह्नगणितम्")
for i, (a, b) in enumerate(pairs(14)):
    if b:
        check(f"udiv#{i}", f"सूक्ष्म_अचिह्नभागः({hx(a)}, {hx(b)})", hx(a // b))
        check(f"umod#{i}", f"सूक्ष्म_अचिह्नशेषः({hx(a)}, {hx(b)})", hx(a % b))
    check(f"umulhi#{i}", f"सूक्ष्म_गुणोच्चम्({hx(a)}, {hx(b)})", hx((a * b) >> 64))
    check(f"smulhi#{i}", f"सूक्ष्म_चिह्नगुणोच्चम्({hx(a)}, {hx(b)})", hx(mulhi_signed(a, b)))
    check(f"carry#{i}", f"सूक्ष्म_योगवहनम्({hx(a)}, {hx(b)})", dev((a + b) >> 64))
    sa, sb = signed(a), signed(b)
    check_bool(f"addok#{i}", f"सूक्ष्म_योगसम्भवः({hx(a)}, {hx(b)})", -(1 << 63) <= sa + sb < (1 << 63))
    check_bool(f"subok#{i}", f"सूक्ष्म_अन्तरसम्भवः({hx(a)}, {hx(b)})", -(1 << 63) <= sa - sb < (1 << 63))
    check_bool(f"mulok#{i}", f"सूक्ष्म_गुणसम्भवः({hx(a)}, {hx(b)})", -(1 << 63) <= sa * sb < (1 << 63))
    check(f"satadd#{i}", f"सूक्ष्म_संतृप्तयोगः({hx(a)}, {hx(b)})", hx(max(-(1 << 63), min((1 << 63) - 1, sa + sb))))
for i, a in enumerate(words(8)):
    check_text(f"utext#{i}", f"सूक्ष्म_अचिह्नपाठः({hx(a)})", str(a))
    check_text(f"hex#{i}", f"सूक्ष्म_षोडशपाठः({hx(a)})", f"{a:016x}")
check_fault("udiv-zero", "भागदोषः()")

# ---------------------------------------------------------------- bit counting, width, byte order
group("द्वयङ्कगणना")
for i, a in enumerate(words(12) + [1 << k for k in (0, 1, 31, 32, 62, 63)]):
    check(f"popcount#{i}", f"सूक्ष्म_स्थितगणना({hx(a)})", dev(bin(a).count("1")))
    check(f"parity#{i}", f"सूक्ष्म_युग्मता({hx(a)})", dev(bin(a).count("1") & 1))
    check(f"bitlen#{i}", f"सूक्ष्म_द्वयङ्कदैर्घ्यम्({hx(a)})", dev(a.bit_length()))
    check(f"clz#{i}", f"सूक्ष्म_अग्रशून्यानि({hx(a)})", dev(64 - a.bit_length()))
    check(f"ctz#{i}", f"सूक्ष्म_अन्त्यशून्यानि({hx(a)})", dev(64 if a == 0 else (a & -a).bit_length() - 1))
    check(f"bitrev#{i}", f"सूक्ष्म_द्वयङ्कविपर्ययः({hx(a)})", hx(int(f"{a:064b}"[::-1], 2)))
    check(f"bswap64#{i}", f"सूक्ष्म_अष्टकविपर्ययः६४({hx(a)})", hx(int.from_bytes(a.to_bytes(8, "little"), "big")))
    check(f"bswap32#{i}", f"सूक्ष्म_अष्टकविपर्ययः३२({hx(a & 0xFFFFFFFF)})",
          hx(int.from_bytes((a & 0xFFFFFFFF).to_bytes(4, "little"), "big")))
    check(f"bswap16#{i}", f"सूक्ष्म_अष्टकविपर्ययः१६({hx(a & 0xFFFF)})",
          hx(int.from_bytes((a & 0xFFFF).to_bytes(2, "little"), "big")))
    w = rnd.randrange(1, 65)
    check(f"trunc#{i}/{w}", f"सूक्ष्म_छेदः({hx(a)}, {dev(w)})", hx(a & ((1 << w) - 1)))
    t = a & ((1 << w) - 1)
    check(f"sext#{i}/{w}", f"सूक्ष्म_चिह्नविस्तारः({hx(a)}, {dev(w)})", hx(t - (1 << w) if t >> (w - 1) else t))
    n = rnd.randrange(32)
    x = a & 0xFFFFFFFF
    check(f"rol32#{i}/{n}", f"सूक्ष्म_वामावर्तः३२({hx(a)}, {dev(n)})", hx(((x << n) | (x >> ((32 - n) % 32))) & 0xFFFFFFFF))
    check(f"ror32#{i}/{n}", f"सूक्ष्म_दक्षिणावर्तः३२({hx(a)}, {dev(n)})", hx(((x >> n) | (x << ((32 - n) % 32))) & 0xFFFFFFFF))
    b = rnd.getrandbits(64)
    check(f"add32#{i}", f"सूक्ष्म_योगः३२({hx(a)}, {hx(b)})", hx((a + b) & 0xFFFFFFFF))
    check(f"mul32#{i}", f"सूक्ष्म_गुणः३२({hx(a)}, {hx(b)})", hx((a * b) & 0xFFFFFFFF))
check("rol32-0", "सूक्ष्म_वामावर्तः३२(०ष८०००००००, ०)", hx(0x80000000))
check_fault("trunc-0", "छेददोषः(०)")
check_fault("trunc-65", "छेददोषः(६५)")
check_fault("rol32-32", "आवर्तदोषः(३२)")

group("अष्टकक्रमः")
data = [rnd.randrange(256) for _ in range(24)]
dlist = "[" + ", ".join(dev(b) for b in data) + "]"
for i in range(16):
    n = rnd.randrange(1, 9)
    pos = rnd.randrange(0, len(data) - n + 1)
    chunk = bytes(data[pos:pos + n])
    check(f"load-le#{i}", f"सूक्ष्म_पठनम्({dlist}, {dev(pos)}, {dev(n)}, असत्य)", hx(int.from_bytes(chunk, "little")))
    check(f"load-be#{i}", f"सूक्ष्म_पठनम्({dlist}, {dev(pos)}, {dev(n)}, सत्य)", hx(int.from_bytes(chunk, "big")))
    v = rnd.getrandbits(64)
    le = list(data); le[pos:pos + n] = list((v & ((1 << (8 * n)) - 1)).to_bytes(n, "little"))
    be = list(data); be[pos:pos + n] = list((v & ((1 << (8 * n)) - 1)).to_bytes(n, "big"))
    check_text(f"store-le#{i}", f"लेखनपाठः({dlist}, {dev(pos)}, {hx(v)}, {dev(n)}, असत्य)", bytes(le).hex())
    check_text(f"store-be#{i}", f"लेखनपाठः({dlist}, {dev(pos)}, {hx(v)}, {dev(n)}, सत्य)", bytes(be).hex())
    check_text(f"append-le#{i}", f"योजनपाठः({hx(v)}, {dev(n)}, असत्य)", (v & ((1 << (8 * n)) - 1)).to_bytes(n, "little").hex())
    check_text(f"append-be#{i}", f"योजनपाठः({hx(v)}, {dev(n)}, सत्य)", (v & ((1 << (8 * n)) - 1)).to_bytes(n, "big").hex())
check_fault("load-range", "पठनदोषः(२०, ८)")
check_fault("load-count", "पठनदोषः(०, ९)")
check_fault("load-negative", "पठनदोषः(-१, १)")
check_fault("load-byte", "अष्टकदोषः()")

# ---------------------------------------------------------------- multiword
group("बहुशब्दगणितम्")
for i in range(12):
    n = rnd.randrange(1, 6)
    a = rnd.getrandbits(64 * n)
    b = rnd.getrandbits(64 * n)
    if i < 3:
        a = (1 << (64 * n)) - 1 - (i == 2)
        b = [1, a, (1 << (64 * n)) - 1][i]
    la, lb = limbs(a, n), limbs(b, n)
    s = a + b
    d = (a - b) % (1 << (64 * n))
    check_text(f"mp-add#{i}", f"बहुयोगपाठः({lst(la)}, {lst(lb)})", f"{s >> (64 * n)}:" + hexjoin(limbs(s, n)))
    check_text(f"mp-sub#{i}", f"बहुअन्तरपाठः({lst(la)}, {lst(lb)})", f"{int(a < b)}:" + hexjoin(limbs(d, n)))
    m = rnd.randrange(1, 5)
    c = rnd.getrandbits(64 * m) if i >= 3 else (1 << (64 * m)) - 1
    lc = limbs(c, m)
    check_text(f"mp-mul#{i}", f"बहुगुणपाठः({lst(la)}, {lst(lc)})", hexjoin(limbs(a * c, n + m)))
check_fault("mp-length", "बहुदोषः()")

# ---------------------------------------------------------------- modular
group("मापगणितम्")
MODS = [2, 3, 7, 97, 65537, (1 << 31) - 1, (1 << 61) - 1, (1 << 63) - 25, (1 << 63) - 1, 1000000007, 10 ** 18 + 9,
        6700417 * 641, 561]
for i, m in enumerate(MODS):
    for j in range(4):
        a = rnd.randrange(m)
        b = rnd.randrange(m)
        if j == 0:
            a, b = m - 1, m - 1
        e = rnd.getrandbits(rnd.randrange(1, 63))
        check(f"madd#{i}.{j}", f"सूक्ष्म_मापयोगः({dev(a)}, {dev(b)}, {dev(m)})", dev((a + b) % m))
        check(f"msub#{i}.{j}", f"सूक्ष्म_मापान्तरम्({dev(a)}, {dev(b)}, {dev(m)})", dev((a - b) % m))
        check(f"mmul#{i}.{j}", f"सूक्ष्म_मापगुणः({dev(a)}, {dev(b)}, {dev(m)})", dev(a * b % m))
        check(f"mpow#{i}.{j}", f"सूक्ष्म_मापघातः({dev(a)}, {dev(e)}, {dev(m)})", dev(pow(a, e, m)))
        import math
        check(f"gcd#{i}.{j}", f"सूक्ष्म_महत्तमः({dev(a)}, {dev(b)})", dev(math.gcd(a, b)))
        if m >= 2 and math.gcd(a, m) == 1:
            check(f"minv#{i}.{j}", f"सूक्ष्म_मापव्युत्क्रमः({dev(a)}, {dev(m)})", dev(pow(a, -1, m)))
check("mpow-zero-exp", "सूक्ष्म_मापघातः(५, ०, ७)", "१")
check("mpow-mod-one", "सूक्ष्म_मापघातः(०, ५, १)", "०")
check("gcd-zero", "सूक्ष्म_महत्तमः(०, ०)", "०")
check_fault("minv-none", "व्युत्क्रमदोषः(६, ९)")
check_fault("minv-zero", "व्युत्क्रमदोषः(०, ७)")
check_fault("mmul-range", "मापदोषः(७, ७)")
check_fault("mmul-negative", "मापदोषः(-१, ७)")
PRIMES = [2, 3, 5, 37, 41, 97, 7919, 65537, 2147483647, 4294967311, (1 << 61) - 1, (1 << 63) - 25, 10 ** 18 + 9]
COMPOSITES = [0, 1, 4, 9, 39, 561, 1105, 6601, 2047, 3215031751, 4759123141 * 3, 341550071728321,
              3825123056546413051, 6700417 * 641, (1 << 63) - 1, (1 << 62), 2147483647 * 2147483629]
for p in PRIMES:
    check_bool(f"prime-{p}", f"सूक्ष्म_अभाज्यता({dev(p)})", True)
for c in COMPOSITES:
    check_bool(f"composite-{c}", f"सूक्ष्म_अभाज्यता({dev(c)})", False)
check_bool("prime-negative", "सूक्ष्म_अभाज्यता(-७)", False)

# ---------------------------------------------------------------- emit
out = []
w = out.append
w("// सूक्ष्माङ्कपरीक्षा — चक्रगणितपदानि, आधाराङ्काः, सूक्ष्माङ्कपुस्तकालयः च।")
w("// उत्पन्नम्: tests/fixtures/integer/generate.py (बीजम् %d)। अपेक्षितमानानि स्वतन्त्रेण" % SEED)
w("// सन्दर्भगणकेन गणितानि; एषा परीक्षा तु केवलं स्वदेशीयसङ्कलकेन धावति। हस्तेन मा परिवर्तय।")
w("प्रकरण सूक्ष्माङ्कपरीक्षा")
w("उपयोग सूक्ष्माङ्क")
w("")
w('''कार्य समम्(नाम: अक्षरमाला, प्राप्तम्: पूर्णाङ्क, अपेक्षितम्: पूर्णाङ्क) -> पूर्णाङ्क {
    यदि प्राप्तम् == अपेक्षितम् { प्रत्यानय ०; }
    मुद्रय("असिद्धम्: " + नाम + " -> " + पाठ्यीकरण(प्राप्तम्) + ", अपेक्षितम् " + पाठ्यीकरण(अपेक्षितम्));
    प्रत्यानय १;
}

कार्य पाठसमम्(नाम: अक्षरमाला, प्राप्तम्: अक्षरमाला, अपेक्षितम्: अक्षरमाला) -> पूर्णाङ्क {
    यदि प्राप्तम् == अपेक्षितम् { प्रत्यानय ०; }
    मुद्रय("असिद्धम्: " + नाम + " -> " + प्राप्तम् + ", अपेक्षितम् " + अपेक्षितम्);
    प्रत्यानय १;
}

// दोषः अपेक्षितः: आह्वानं "दोषः" इति प्रत्यानयति चेत् सिद्धम्।
कार्य दोषापेक्षा(नाम: अक्षरमाला, फलम्: अक्षरमाला) -> पूर्णाङ्क {
    यदि फलम् == "दोषः" { प्रत्यानय ०; }
    मुद्रय("असिद्धम्: " + नाम + " -> दोषः अपेक्षितः, प्राप्तम् " + फलम्);
    प्रत्यानय १;
}

कार्य सत्यमानम्(मानम्: सत्यता) -> पूर्णाङ्क {
    यदि मानम् { प्रत्यानय १; }
    प्रत्यानय ०;
}

कार्य शब्दपाठः(शब्दाः: सूची<पूर्णाङ्क>) -> अक्षरमाला {
    स्थापय खण्डाः: सूची<अक्षरमाला> = [];
    प्रति क मध्ये ०..दैर्घ्य(शब्दाः) { खण्डाः.योजय(सूक्ष्म_षोडशपाठः(शब्दाः[दैर्घ्य(शब्दाः) - १ - क])); }
    प्रत्यानय खण्डाः.संयोजय("");
}

कार्य अष्टकपाठः(अष्टकाः: सूची<पूर्णाङ्क>) -> अक्षरमाला {
    स्थापय अङ्काः = "0123456789abcdef";
    स्थापय खण्डाः: सूची<अक्षरमाला> = [];
    प्रति अ मध्ये अष्टकाः {
        खण्डाः.योजय(अङ्काः[अ शून्यगति ४]);
        खण्डाः.योजय(अङ्काः[अ उभय १५]);
    }
    प्रत्यानय खण्डाः.संयोजय("");
}

कार्य गतिदोषः(पदम्: अक्षरमाला, गणना: पूर्णाङ्क) -> अक्षरमाला {
    यत्न {
        यदि पदम् == "शून्यगति" { प्रत्यानय पाठ्यीकरण(१ शून्यगति गणना); }
        यदि पदम् == "वामावर्त" { प्रत्यानय पाठ्यीकरण(१ वामावर्त गणना); }
        प्रत्यानय पाठ्यीकरण(१ दक्षिणावर्त गणना);
    } गृह्ण (दोषः) {
        प्रत्यानय "दोषः";
    }
    प्रत्यानय "";
}

कार्य ऋणदोषः(क: पूर्णाङ्क) -> अक्षरमाला {
    यत्न { प्रत्यानय पाठ्यीकरण(-क); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}

// तुलना (न्यूनम् < १) अतिप्रवाहध्वजं स्थापयति; अनन्तरं ऋणीकरणं तेन न भ्रमेत्।
कार्य तुलनोत्तरऋणम्(न्यूनम्: पूर्णाङ्क, क: पूर्णाङ्क) -> पूर्णाङ्क {
    स्थापय परिवर्तनीय ग = ०;
    यदि न्यूनम् < १ { ग = क; }
    प्रत्यानय -ग;
}

कार्य चक्रोत्तरऋणम्(न्यूनम्: पूर्णाङ्क, क: पूर्णाङ्क) -> पूर्णाङ्क {
    स्थापय ख = ० चक्रान्तर न्यूनम्;
    स्थापय ग = -क;
    प्रत्यानय ग + (ख उभय ०);
}

कार्य विनिमयपाठः(द्वयङ्कः: पूर्णाङ्क, अ: सूची<पूर्णाङ्क>, ब: सूची<पूर्णाङ्क>) -> अक्षरमाला {
    सूक्ष्म_विनिमयः(द्वयङ्कः, अ, ब);
    प्रत्यानय शब्दपाठः(अ) + "/" + शब्दपाठः(ब);
}

कार्य प्रतिलिपिपाठः(द्वयङ्कः: पूर्णाङ्क, अ: सूची<पूर्णाङ्क>, ब: सूची<पूर्णाङ्क>) -> अक्षरमाला {
    सूक्ष्म_वरणप्रतिलिपिः(द्वयङ्कः, अ, ब);
    प्रत्यानय शब्दपाठः(अ);
}

कार्य विनिमयदोषः() -> अक्षरमाला {
    यत्न { सूक्ष्म_विनिमयः(१, [१, २], [१]); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}

कार्य भागदोषः() -> अक्षरमाला {
    यत्न { प्रत्यानय पाठ्यीकरण(सूक्ष्म_अचिह्नभागः(१, ०)); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}

कार्य छेददोषः(विस्तारः: पूर्णाङ्क) -> अक्षरमाला {
    यत्न { प्रत्यानय पाठ्यीकरण(सूक्ष्म_छेदः(१, विस्तारः)); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}

कार्य आवर्तदोषः(गणना: पूर्णाङ्क) -> अक्षरमाला {
    यत्न { प्रत्यानय पाठ्यीकरण(सूक्ष्म_वामावर्तः३२(१, गणना)); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}

कार्य लेखनपाठः(दत्तम्: सूची<पूर्णाङ्क>, स्थानम्: पूर्णाङ्क, मानम्: पूर्णाङ्क, गणना: पूर्णाङ्क, गुर्वन्त्यः: सत्यता) -> अक्षरमाला {
    सूक्ष्म_लेखनम्(दत्तम्, स्थानम्, मानम्, गणना, गुर्वन्त्यः);
    प्रत्यानय अष्टकपाठः(दत्तम्);
}

कार्य योजनपाठः(मानम्: पूर्णाङ्क, गणना: पूर्णाङ्क, गुर्वन्त्यः: सत्यता) -> अक्षरमाला {
    स्थापय लक्ष्यम्: सूची<पूर्णाङ्क> = [];
    सूक्ष्म_योजनम्(लक्ष्यम्, मानम्, गणना, गुर्वन्त्यः);
    प्रत्यानय अष्टकपाठः(लक्ष्यम्);
}

कार्य पठनदोषः(स्थानम्: पूर्णाङ्क, गणना: पूर्णाङ्क) -> अक्षरमाला {
    यत्न { प्रत्यानय पाठ्यीकरण(सूक्ष्म_पठनम्([१, २, ३, ४, ५, ६, ७, ८, ९, १०, ११, १२, १३, १४, १५, १६, १७, १८, १९, २०, २१, २२, २३, २४], स्थानम्, गणना, सत्य)); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}

कार्य अष्टकदोषः() -> अक्षरमाला {
    यत्न { प्रत्यानय पाठ्यीकरण(सूक्ष्म_पठनम्([१, २५६], ०, २, सत्य)); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}

कार्य बहुयोगपाठः(अ: सूची<पूर्णाङ्क>, ब: सूची<पूर्णाङ्क>) -> अक्षरमाला {
    स्थापय लक्ष्यम्: सूची<पूर्णाङ्क> = [];
    प्रति क मध्ये ०..दैर्घ्य(अ) { लक्ष्यम्.योजय(०); }
    स्थापय वहनम् = सूक्ष्म_बहुयोगः(लक्ष्यम्, अ, ब);
    प्रत्यानय पाठ्यीकरण(वहनम्) + ":" + शब्दपाठः(लक्ष्यम्);
}

कार्य बहुअन्तरपाठः(अ: सूची<पूर्णाङ्क>, ब: सूची<पूर्णाङ्क>) -> अक्षरमाला {
    स्थापय लक्ष्यम्: सूची<पूर्णाङ्क> = [];
    प्रति क मध्ये ०..दैर्घ्य(अ) { लक्ष्यम्.योजय(०); }
    स्थापय ऋणम् = सूक्ष्म_बहुअन्तरम्(लक्ष्यम्, अ, ब);
    प्रत्यानय पाठ्यीकरण(ऋणम्) + ":" + शब्दपाठः(लक्ष्यम्);
}

कार्य बहुगुणपाठः(अ: सूची<पूर्णाङ्क>, ब: सूची<पूर्णाङ्क>) -> अक्षरमाला {
    प्रत्यानय शब्दपाठः(सूक्ष्म_बहुगुणः(अ, ब));
}

कार्य बहुदोषः() -> अक्षरमाला {
    यत्न { प्रत्यानय पाठ्यीकरण(सूक्ष्म_बहुयोगः([०, ०], [१, २], [१])); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}

कार्य व्युत्क्रमदोषः(अ: पूर्णाङ्क, मापः: पूर्णाङ्क) -> अक्षरमाला {
    यत्न { प्रत्यानय पाठ्यीकरण(सूक्ष्म_मापव्युत्क्रमः(अ, मापः)); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}

कार्य मापदोषः(अ: पूर्णाङ्क, मापः: पूर्णाङ्क) -> अक्षरमाला {
    यत्न { प्रत्यानय पाठ्यीकरण(सूक्ष्म_मापगुणः(अ, १, मापः)); } गृह्ण (दोषः) { प्रत्यानय "दोषः"; }
    प्रत्यानय "";
}
''')
names = []
for gi, (name, body) in enumerate(groups):
    # Keep each function small: at most 120 checks.
    for part, start in enumerate(range(0, len(body), 120)):
        fn = f"समूहः_{dev(gi)}_{dev(part)}"
        names.append((fn, name))
        w(f"// {name}")
        w(f"कार्य {fn}() -> पूर्णाङ्क {{")
        w("    स्थापय परिवर्तनीय दोषाः = ०;")
        out.extend(body[start:start + 120])
        w("    प्रत्यानय दोषाः;")
        w("}")
        w("")
w("कार्य मुख्य() -> एकक {")
w("    स्थापय परिवर्तनीय दोषाः = ०;")
for fn, _ in names:
    w(f"    दोषाः += {fn}();")
w("    यदि दोषाः == ० {")
w(f'        मुद्रय("सूक्ष्माङ्कपरीक्षा: सिद्धम् ({count[0]} परीक्षाः)");')
w("    } अन्यथा {")
w('        मुद्रय("सूक्ष्माङ्कपरीक्षा: " + पाठ्यीकरण(दोषाः) + " दोषाः");')
w("        प्रक्रिया.निर्गमनम्(१);")
w("    }")
w("}")
sys.stdout.write("\n".join(out) + "\n")
