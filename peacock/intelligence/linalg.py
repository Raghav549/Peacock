"""Small dense linear algebra for the reference engine (pure Python).

LU decomposition with partial pivoting and triangular solves. No third-party
numerical library is used; Float32 arithmetic follows the engine convention
of binary64 intermediates with a Float32 dtype tag.
"""

from __future__ import annotations

from typing import Sequence

from .tensor import Tensor, TensorError, ensure_tensor, promote_dtype

__all__ = ["lu_decomposition", "lu_solve", "solve"]

#: Pivot magnitudes below this are treated as a singular matrix.
SINGULAR_EPS = 1e-12


def _square_float_matrix(t: Tensor, where: str) -> tuple[Tensor, int]:
    t = ensure_tensor(t)
    if t.rank != 2:
        raise TensorError(f"{where} expects a rank-2 tensor, got rank {t.rank}")
    rows, cols = t.shape
    if rows != cols:
        raise TensorError(f"{where} expects a square matrix, got {t.shape}")
    if t.dtype not in ("Float32", "Float64"):
        raise TensorError(f"{where} expects a floating-point tensor")
    return t, rows


def lu_decomposition(a: Tensor) -> tuple[Tensor, Tensor, list[int]]:
    """LU decomposition with partial pivoting: ``P A = L U``.

    Returns ``(L, U, perm)`` where ``L`` is unit lower triangular, ``U`` is
    upper triangular and ``perm[i]`` is the original row index now sitting
    at row ``i``. Raises on non-square input or a numerically singular
    matrix.
    """
    t, n = _square_float_matrix(a, "lu_decomposition")
    data = [float(v) for v in t.data]
    rows = [data[i * n : (i + 1) * n] for i in range(n)]
    perm = list(range(n))
    scale = max(1.0, max(abs(v) for v in data))
    for col in range(n):
        pivot_row = max(range(col, n), key=lambda r: abs(rows[r][col]))
        if abs(rows[pivot_row][col]) <= SINGULAR_EPS * scale:
            raise TensorError(
                f"lu_decomposition: matrix is singular at column {col}"
            )
        if pivot_row != col:
            rows[col], rows[pivot_row] = rows[pivot_row], rows[col]
            perm[col], perm[pivot_row] = perm[pivot_row], perm[col]
        pivot = rows[col][col]
        for r in range(col + 1, n):
            factor = rows[r][col] / pivot
            rows[r][col] = factor
            if factor != 0.0:
                prow = rows[col]
                rrow = rows[r]
                for c in range(col + 1, n):
                    rrow[c] -= factor * prow[c]
    lower = [[0.0] * n for _ in range(n)]
    upper = [[0.0] * n for _ in range(n)]
    for i in range(n):
        lower[i][i] = 1.0
        for j in range(n):
            if j < i:
                lower[i][j] = rows[i][j]
            else:
                upper[i][j] = rows[i][j]
    dtype = t.dtype
    l_tensor = Tensor([v for row in lower for v in row], (n, n), dtype)
    u_tensor = Tensor([v for row in upper for v in row], (n, n), dtype)
    return l_tensor, u_tensor, perm


def lu_solve(
    lower: Tensor, upper: Tensor, perm: Sequence[int], b: Tensor
) -> Tensor:
    """Solve ``A x = b`` from a decomposition returned by ``lu_decomposition``.

    ``b`` may be a vector of shape ``[n]`` or a matrix of shape ``[n, k]``.
    """
    l_t, n = _square_float_matrix(lower, "lu_solve lower")
    u_t, n2 = _square_float_matrix(upper, "lu_solve upper")
    if n2 != n:
        raise TensorError("lu_solve: L and U shapes differ")
    if len(perm) != n:
        raise TensorError("lu_solve: permutation length does not match matrix")
    rhs = ensure_tensor(b)
    if rhs.rank not in (1, 2) or rhs.shape[0] != n:
        raise TensorError(
            f"lu_solve: right-hand side must have shape [{n}] or [{n}, k], got {rhs.shape}"
        )
    vector = rhs.rank == 1
    k = 1 if vector else rhs.shape[1]
    dtype = promote_dtype(promote_dtype(l_t.dtype, u_t.dtype), rhs.dtype)
    ld = [float(v) for v in l_t.data]
    ud = [float(v) for v in u_t.data]
    bd = [float(v) for v in rhs.data]
    cols: list[list[float]] = []
    for c in range(k):
        if vector:
            col = [bd[perm[i]] for i in range(n)]
        else:
            col = [bd[perm[i] * k + c] for i in range(n)]
        for i in range(n):
            total = col[i]
            for j in range(i):
                total -= ld[i * n + j] * col[j]
            col[i] = total
        for i in range(n - 1, -1, -1):
            total = col[i]
            for j in range(i + 1, n):
                total -= ud[i * n + j] * col[j]
            diag = ud[i * n + i]
            if abs(diag) <= SINGULAR_EPS:
                raise TensorError(f"lu_solve: zero pivot at row {i}")
            col[i] = total / diag
        cols.append(col)
    if vector:
        return Tensor([cols[0][i] for i in range(n)], (n,), dtype)
    out = [0.0] * (n * k)
    for i in range(n):
        for c in range(k):
            out[i * k + c] = cols[c][i]
    return Tensor(out, (n, k), dtype)


def solve(a: Tensor, b: Tensor) -> Tensor:
    """Solve the linear system ``A x = b`` via LU with partial pivoting.

    ``A`` must be a square floating-point matrix; ``b`` is a vector ``[n]``
    or a matrix ``[n, k]``. A numerically singular ``A`` raises
    ``TensorError``.
    """
    lower, upper, perm = lu_decomposition(a)
    return lu_solve(lower, upper, perm, b)
