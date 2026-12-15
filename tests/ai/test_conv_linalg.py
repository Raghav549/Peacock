"""Plan C: conv2d (with reverse-mode gradient) and LU solve.

Acceptance: finite-difference gradient check for conv2d on a fixed seed;
LU solve matches an independent exact-rational reference to 1e-4 on a 4x4
system; a singular matrix raises; >= 8 new tests; no NumPy/PyTorch import
anywhere in the package.
"""

from __future__ import annotations

import random
import unittest
from fractions import Fraction
from pathlib import Path

from peacock.intelligence.linalg import lu_decomposition, lu_solve, solve
from peacock.intelligence.tensor import (
    Tensor,
    TensorError,
    conv2d,
    sum_all,
)
from tests.support import REPO_ROOT, run_source

SEED = 7


def _dot(a: Tensor, b: Tensor) -> float:
    return sum(av * bv for av, bv in zip(a.data, b.data))


def _exact_solve(matrix: list[list[Fraction]], rhs: list[Fraction]) -> list[Fraction]:
    """Independent exact Gaussian elimination (no engine code involved)."""
    n = len(matrix)
    aug = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = next(r for r in range(col, n) if aug[r][col] != 0)
        aug[col], aug[pivot] = aug[pivot], aug[col]
        for r in range(col + 1, n):
            factor = aug[r][col] / aug[col][col]
            aug[r] = [a - factor * b for a, b in zip(aug[r], aug[col])]
    out = [Fraction(0)] * n
    for i in range(n - 1, -1, -1):
        total = aug[i][n] - sum(aug[i][j] * out[j] for j in range(i + 1, n))
        out[i] = total / aug[i][i]
    return out


class Conv2dForwardTests(unittest.TestCase):
    def test_hand_computed_2x2_kernel(self):
        x = Tensor([1.0, 2.0, 3.0, 4.0], (1, 1, 2, 2), "Float64")
        w = Tensor([1.0, 0.0, 0.0, -1.0], (1, 1, 2, 2), "Float64")
        y = conv2d(x, w)
        self.assertEqual(y.shape, (1, 1, 1, 1))
        # 1*1 + 2*0 + 3*0 + 4*(-1) = -3 (cross-correlation, no flip)
        self.assertAlmostEqual(y.data[0], -3.0, places=12)
        padded = conv2d(x, w, padding=1)
        self.assertEqual(padded.shape, (1, 1, 3, 3))
        # Centre equals the unpadded result; corner only sees x[0,0]*w[1,1].
        self.assertAlmostEqual(padded.data[4], -3.0, places=12)
        self.assertAlmostEqual(padded.data[0], -1.0, places=12)
        self.assertAlmostEqual(padded.data[1], -2.0, places=12)

    def test_stride_shapes_and_values(self):
        x = Tensor([float(i) for i in range(16)], (1, 1, 4, 4), "Float64")
        w = Tensor([1.0, 1.0, 1.0, 1.0], (1, 1, 2, 2), "Float64")
        y = conv2d(x, w, stride=2)
        self.assertEqual(y.shape, (1, 1, 2, 2))
        expected = [
            0 + 1 + 4 + 5,
            2 + 3 + 6 + 7,
            8 + 9 + 12 + 13,
            10 + 11 + 14 + 15,
        ]
        for got, want in zip(y.data, expected):
            self.assertAlmostEqual(got, want, places=10)

    def test_batch_and_channel_mixing(self):
        # Two samples, two input channels, two output channels.
        x = Tensor(
            [
                1.0, 2.0, 3.0, 4.0,  # n0 c0
                10.0, 20.0, 30.0, 40.0,  # n0 c1
                5.0, 6.0, 7.0, 8.0,  # n1 c0
                50.0, 60.0, 70.0, 80.0,  # n1 c1
            ],
            (2, 2, 2, 2),
            "Float64",
        )
        w = Tensor(
            [
                1.0, 0.0, 0.0, 0.0,  # co0 ci0 -> x(n, c0, 0, 0)
                1.0, 0.0, 0.0, 0.0,  # co0 ci1 -> x(n, c1, 0, 0)
                1.0, 1.0, 1.0, 1.0,  # co1 ci0
                1.0, 1.0, 1.0, 1.0,  # co1 ci1
            ],
            (2, 2, 2, 2),
            "Float64",
        )
        y = conv2d(x, w)
        self.assertEqual(y.shape, (2, 2, 1, 1))
        # layout [n][co]: n0co0, n0co1, n1co0, n1co1
        self.assertAlmostEqual(y.data[0], 1.0 + 10.0, places=10)
        self.assertAlmostEqual(y.data[1], 1 + 2 + 3 + 4 + 10 + 20 + 30 + 40, places=10)
        self.assertAlmostEqual(y.data[2], 5.0 + 50.0, places=10)
        self.assertAlmostEqual(y.data[3], 5 + 6 + 7 + 8 + 50 + 60 + 70 + 80, places=10)

    def test_bias_and_input_errors(self):
        x = Tensor([1.0] * 9, (1, 1, 3, 3), "Float64")
        w = Tensor([1.0] * 4, (1, 1, 2, 2), "Float64")
        bias = Tensor([0.5], (1,), "Float64")
        y = conv2d(x, w, bias)
        self.assertAlmostEqual(y.data[0], 4.5, places=12)
        with self.assertRaises(TensorError):
            conv2d(x, Tensor([1.0] * 4, (2, 1, 2, 2), "Float64"))  # rank-3 weight
        with self.assertRaises(TensorError):
            conv2d(x, Tensor([1.0] * 6, (1, 2, 2, 2), "Float64"))  # channel mismatch
        with self.assertRaises(TensorError):
            conv2d(x, Tensor([1.0] * 16, (1, 1, 4, 4), "Float64"), stride=0)


class Conv2dGradientTests(unittest.TestCase):
    def test_finite_difference_gradient_check_fixed_seed(self):
        # Acceptance: finite-difference gradient check for conv2d on a fixed
        # seed. Central differences in Float64 against reverse-mode grads.
        x = Tensor.randn((2, 2, 4, 4), seed=SEED, dtype="Float64", requires_grad=True)
        w = Tensor.randn((3, 2, 3, 3), seed=SEED + 1, dtype="Float64", requires_grad=True)
        fixed = Tensor.randn((2, 3, 4, 4), seed=SEED + 2, dtype="Float64")

        def scalar_loss() -> float:
            y = conv2d(x, w, stride=1, padding=1)
            return _dot(y, fixed)

        loss = sum_all(conv2d(x, w, stride=1, padding=1) * fixed)
        loss.backward()
        self.assertIsNotNone(x.grad)
        self.assertIsNotNone(w.grad)

        h = 1e-6
        rng = random.Random(SEED)
        worst = 0.0
        for tensor in (x, w):
            grad = tensor.grad
            self.assertIsNotNone(grad)
            for _ in range(8):
                index = rng.randrange(tensor.size)
                original = tensor.data[index]
                tensor.data[index] = original + h
                plus = scalar_loss()
                tensor.data[index] = original - h
                minus = scalar_loss()
                tensor.data[index] = original
                finite_difference = (plus - minus) / (2.0 * h)
                ad = grad.data[index]
                rel = abs(finite_difference - ad) / max(
                    1.0, abs(finite_difference), abs(ad)
                )
                worst = max(worst, rel)
        self.assertLess(worst, 1e-6)

    def test_bias_gradient_is_sum_of_output_gradient(self):
        x = Tensor.randn((2, 2, 3, 3), seed=3, dtype="Float64", requires_grad=True)
        w = Tensor.randn((2, 2, 2, 2), seed=4, dtype="Float64", requires_grad=True)
        b = Tensor.randn((2,), seed=5, dtype="Float64", requires_grad=True)
        fixed = Tensor.randn((2, 2, 4, 4), seed=6, dtype="Float64")
        loss = sum_all(conv2d(x, w, b, padding=1) * fixed)
        loss.backward()
        # d(sum(y*fixed))/db[co] = sum over n, h, w of fixed[n, co, h, w].
        expected = [
            sum(fixed.data[n * 2 * 16 + co * 16 + p] for n in range(2) for p in range(16))
            for co in range(2)
        ]
        for got, want in zip(b.grad.data, expected):
            self.assertAlmostEqual(got, want, places=8)

    def test_gradient_flows_only_to_requested_parents(self):
        x = Tensor.randn((1, 1, 3, 3), seed=8, dtype="Float64", requires_grad=True)
        w = Tensor.randn((1, 1, 2, 2), seed=9, dtype="Float64")  # frozen
        loss = sum_all(conv2d(x, w) * Tensor([1.0] * 2 * 2, (1, 1, 2, 2), "Float64"))
        loss.backward()
        self.assertIsNotNone(x.grad)
        self.assertIsNone(w.grad)


class LinalgTests(unittest.TestCase):
    def _system_4x4(self):
        matrix = [
            [Fraction(2), Fraction(1), Fraction(-1), Fraction(3)],
            [Fraction(-3), Fraction(-1), Fraction(2), Fraction(1)],
            [Fraction(-2), Fraction(1), Fraction(2), Fraction(-1)],
            [Fraction(1), Fraction(3), Fraction(-1), Fraction(2)],
        ]
        exact_x = [Fraction(2), Fraction(-1), Fraction(1), Fraction(3)]
        rhs = [
            sum(matrix[i][j] * exact_x[j] for j in range(4)) for i in range(4)
        ]
        return matrix, exact_x, rhs

    def test_solve_4x4_matches_analytic_to_1e4(self):
        # Acceptance: LU solve matches analytic solution to 1e-4 on a 4x4.
        matrix, exact_x, rhs = self._system_4x4()
        a = Tensor.from_nested([[float(v) for v in row] for row in matrix], dtype="Float64")
        b = Tensor([float(v) for v in rhs], (4,), "Float64")
        got = solve(a, b)
        self.assertEqual(got.shape, (4,))
        for g, e in zip(got.data, exact_x):
            self.assertAlmostEqual(g, float(e), places=4)

    def test_solve_against_independent_exact_reference(self):
        # Random well-conditioned system vs exact Fraction elimination.
        rng = random.Random(SEED)
        n = 4
        matrix = [
            [Fraction(rng.randint(-5, 5)) for _ in range(n)] for _ in range(n)
        ]
        # Make it diagonally dominant so it is certainly non-singular.
        for i in range(n):
            matrix[i][i] += Fraction(12)
        exact_x = [Fraction(rng.randint(-9, 9)) for _ in range(n)]
        rhs = [sum(matrix[i][j] * exact_x[j] for j in range(n)) for i in range(n)]
        a = Tensor.from_nested([[float(v) for v in row] for row in matrix], dtype="Float64")
        b = Tensor([float(v) for v in rhs], (n,), "Float64")
        got = solve(a, b)
        reference = _exact_solve(matrix, rhs)
        for g, e in zip(got.data, reference):
            self.assertAlmostEqual(g, float(e), places=4)

    def test_singular_matrix_raises(self):
        # Acceptance: a singular matrix raises.
        singular = Tensor.from_nested([[1.0, 2.0], [2.0, 4.0]], dtype="Float64")
        with self.assertRaises(TensorError) as caught:
            solve(singular, Tensor([1.0, 2.0], (2,), "Float64"))
        self.assertIn("singular", str(caught.exception))

    def test_lu_reconstruction_pa_equals_lu(self):
        matrix, _x, _rhs = self._system_4x4()
        a = Tensor.from_nested([[float(v) for v in row] for row in matrix], dtype="Float64")
        lower, upper, perm = lu_decomposition(a)
        worst = 0.0
        for i in range(4):
            for j in range(4):
                pa = a.data[perm[i] * 4 + j]
                lu = sum(lower.data[i * 4 + k] * upper.data[k * 4 + j] for k in range(4))
                worst = max(worst, abs(pa - lu))
        self.assertLess(worst, 1e-12)

    def test_matrix_right_hand_side(self):
        matrix, exact_x, rhs = self._system_4x4()
        a = Tensor.from_nested([[float(v) for v in row] for row in matrix], dtype="Float64")
        # Two right-hand sides: x and2x.
        b = Tensor.from_nested(
            [[float(rhs[i]), float(2 * rhs[i])] for i in range(4)], dtype="Float64"
        )
        got = solve(a, b)
        self.assertEqual(got.shape, (4, 2))
        for i in range(4):
            self.assertAlmostEqual(got.data[i * 2], float(exact_x[i]), places=4)
            self.assertAlmostEqual(got.data[i * 2 + 1], float(2 * exact_x[i]), places=4)

    def test_non_square_and_rank_errors(self):
        with self.assertRaises(TensorError):
            lu_decomposition(Tensor([1.0, 2.0, 3.0], (3,), "Float64"))
        with self.assertRaises(TensorError):
            lu_decomposition(Tensor([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], (2, 3), "Float64"))
        lower, upper, perm = lu_decomposition(
            Tensor.from_nested([[2.0, 1.0], [1.0, 3.0]], dtype="Float64")
        )
        with self.assertRaises(TensorError):
            lu_solve(lower, upper, perm, Tensor([1.0, 2.0, 3.0], (3,), "Float64"))


class NativeWiringTests(unittest.TestCase):
    def test_nn_conv2d_and_nn_solve_in_the_language(self):
        source = (
            "उपयोग तन्त्रजाल;\n"
            "कार्य मुख्य() {\n"
            "  अधिकार गणना;\n"
            "  स्थापय एक = आयामीकरण([[[[1.0, 2.0], [3.0, 4.0]]]]);\n"
            "  स्थापय कर्ण = आयामीकरण([[[[1.0, 0.0], [0.0, -1.0]]]]);\n"
            "  स्थापय फल = तन्त्रजाल.संवहनद्विक(एक, कर्ण);\n"
            "  स्थापय अपेक्षित = आयामीकरण([[[[-3.0]]]]);\n"
            "  मुद्रय(तन्त्रजाल.अधिकतमनिरपेक्षान्तर(फल, अपेक्षित));\n"
            "  स्थापय म = आयामीकरण([\n"
            "    [2.0, 1.0, -1.0, 3.0],\n"
            "    [-3.0, -1.0, 2.0, 1.0],\n"
            "    [-2.0, 1.0, 2.0, -1.0],\n"
            "    [1.0, 3.0, -1.0, 2.0]]);\n"
            "  स्थापय ग = आयामीकरण([6.0, -3.0, 6.0, 9.0]);\n"
            "  मुद्रय(तन्त्रजाल.समाधाय(म, ग));\n"
            "}\n"
        )
        output, _outcome, _vm = run_source(source, grants=("compute",))
        lines = output.strip().splitlines()
        # conv2d matches the hand-computed value exactly.
        self.assertEqual(lines[0], "0.0")
        # solve output: the engine prints the tensor with its values.
        self.assertTrue(lines[1].startswith("आयाम("))
        self.assertIn("3.1818", lines[1])

    def test_nn_solve_singular_faults_in_the_language(self):
        source = (
            "उपयोग तन्त्रजाल;\n"
            "कार्य मुख्य() {\n"
            "  अधिकार गणना;\n"
            "  स्थापय म = आयामीकरण([[1.0, 2.0], [2.0, 4.0]]);\n"
            "  स्थापय ग = आयामीकरण([1.0, 2.0]);\n"
            "  मुद्रय(तन्त्रजाल.समाधाय(म, ग));\n"
            "}\n"
        )
        from peacock.runtime.errors import VMFault

        with self.assertRaises(VMFault) as caught:
            run_source(source, grants=("compute",))
        self.assertEqual(caught.exception.code, "PE6001")
        self.assertIn("singular", str(caught.exception))

    def test_no_numeric_third_party_imports(self):
        # Acceptance: no NumPy/PyTorch import anywhere.
        banned = ("import numpy", "from numpy", "import torch", "from torch", "import scipy", "from scipy")
        offenders = []
        for path in (REPO_ROOT / "peacock").rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith(banned):
                    offenders.append(f"{path.relative_to(REPO_ROOT)}: {stripped}")
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
