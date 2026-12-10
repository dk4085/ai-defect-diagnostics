
"""Иерархическая нечёткая система Мамдани для оценки риска дефекта.

Входы (6): геометрия и фотометрия дефекта + базовая опасность его типа.
    S - относительная площадь дефекта, %
    K - контраст дефект/фон
    E - вытянутость дефектных областей
    N - плотность очагов на 10^4 px
    G - средняя величина градиента (шероховатость)
    B - базовая опасность типа дефекта (экспертная шкала 0..1)

Структура (каскад из двух уровней, 99 правил вместо 3^6 = 729):

    уровень 1:  u1 = F(S, E)            9 правил   - геометрическая опасность
                u2 = F(K, G)            9 правил   - контрастно-текстурная опасность
    уровень 2:  R  = F(u1, u2, N, B)   81 правило  - итоговый риск 0..100

Промежуточные u1, u2 дефаззифицируются в чёткие значения и заново
фаззифицируются на втором уровне (каскадное включение нечётких систем).
"""
from __future__ import annotations

import numpy as np

INPUT_VARS = [
    ("S", 0.0, 30.0),    # площадь дефекта, %
    ("K", 0.0, 0.70),    # контраст
    ("E", 1.0, 25.0),    # вытянутость
    ("N", 0.0, 6.50),    # плотность очагов
    ("G", 0.0, 0.45),    # градиент
    ("B", 0.0, 1.00),    # базовая опасность типа дефекта
]
TERMS = ["низкий", "средний", "высокий"]
INPUT_LABELS = {"S": "площадь S, %", "K": "контраст K", "E": "вытянутость E",
                "N": "плотность N", "G": "шероховатость G", "B": "опасность типа B"}

DEFAULT_PARAMS = np.array([
    [[0.0, 0.0, 6.0], [4.0, 10.0, 16.0], [12.0, 20.0, 30.0]],      # S
    [[0.0, 0.0, 0.15], [0.10, 0.20, 0.32], [0.25, 0.45, 0.70]],    # K
    [[1.0, 1.0, 4.0], [3.0, 6.0, 10.0], [8.0, 14.0, 25.0]],        # E
    [[0.0, 0.0, 1.0], [0.7, 1.8, 2.8], [2.4, 4.0, 6.5]],           # N
    [[0.0, 0.0, 0.14], [0.10, 0.20, 0.28], [0.24, 0.34, 0.45]],    # G
    [[0.0, 0.0, 0.50], [0.35, 0.55, 0.75], [0.60, 1.0, 1.0]],      # B
], dtype=float)

OUT1_MF = np.array([[0.0, 0.0, 0.5], [0.25, 0.5, 0.75], [0.5, 1.0, 1.0]])
OUT2_MF = np.array([[0.0, 0.0, 40.0], [30.0, 50.0, 70.0], [60.0, 100.0, 100.0]])
GRID1 = np.linspace(0.0, 1.0, 61)
GRID2 = np.linspace(0.0, 100.0, 101)

RULE_U1 = np.array([[0, 0, 1],
                    [0, 1, 2],
                    [1, 2, 2]])
RULE_U2 = np.array([[0, 0, 1],
                    [0, 1, 2],
                    [1, 2, 2]])

# веса входов второго уровня и пороги лингвистического среднего
W2 = (0.20, 0.20, 0.15, 0.45)
TH2 = (1.0 / 3.0, 2.0 / 3.0)


def weighted_table(w=W2, th=TH2) -> np.ndarray:
    n = len(w)
    t = np.zeros((3,) * n, dtype=int)
    for idx in np.ndindex(*t.shape):
        score = sum(w[i] * idx[i] / 2 for i in range(n))
        t[idx] = 0 if score < th[0] else (1 if score < th[1] else 2)
    return t


RULE_R = weighted_table()
Z_INIT = np.array([20.0, 50.0, 80.0])[RULE_R.reshape(-1)]   # начальные значения выходов правил
N_RULES = RULE_R.size


def _n_norm(X: np.ndarray) -> np.ndarray:
    return X[:, 3] / INPUT_VARS[3][2]


def _b_norm(X: np.ndarray) -> np.ndarray:
    return X[:, 5]


def trimf(x, abc) -> np.ndarray:
    a, b, c = (float(v) for v in abc)
    x = np.asarray(x, dtype=float)
    left = (x - a) / (b - a) if b > a else (x >= b).astype(float)
    right = (c - x) / (c - b) if c > b else (x <= b).astype(float)
    return np.clip(np.minimum(left, right), 0.0, 1.0)


def fuzz(x: np.ndarray, params: np.ndarray) -> list:
    return [np.stack([trimf(x[:, i], params[i, k]) for k in range(3)], axis=1)
            for i in range(len(INPUT_VARS))]


def defuzzify(act: np.ndarray, out_abc: np.ndarray, grid: np.ndarray) -> np.ndarray:
    out_mf = np.stack([trimf(grid, out_abc[t]) for t in range(len(out_abc))])
    cut = np.minimum(act[:, :, None], out_mf[None, :, :])
    agg = cut.max(axis=1)
    num = (agg * grid[None, :]).sum(axis=1)
    den = agg.sum(axis=1)
    mid = 0.5 * (grid[0] + grid[-1])
    return np.where(den > 1e-9, num / np.maximum(den, 1e-9), mid)


def aggregate(firing: np.ndarray, table: np.ndarray) -> np.ndarray:
    n = firing.shape[0]
    act = np.zeros((n, 3))
    flat = firing.reshape(n, -1)
    tags = table.reshape(-1)
    for t in range(3):
        idx = tags == t
        if idx.any():
            act[:, t] = flat[:, idx].max(axis=1)
    return act


def refuzz(u: np.ndarray, out_abc: np.ndarray) -> np.ndarray:
    u = np.atleast_1d(u)
    return np.stack([trimf(u, out_abc[t]) for t in range(3)], axis=1)


class HierarchicalFIS:
    """Каскад: Мамдани (уровень 1) + Сугено нулевого порядка (уровень 2)."""

    def __init__(self, params: np.ndarray | None = None,
                 consequents: np.ndarray | None = None, tnorm: str = "prod",
                 coef: np.ndarray | None = None):
        self.params = repair_params(DEFAULT_PARAMS if params is None else params)
        self.consequents = np.array(Z_INIT if consequents is None else consequents, dtype=float)
        self.coef = None if coef is None else np.asarray(coef, dtype=float)
        self.tnorm = tnorm

    # ---- кодирование/декодирование хромосомы ----
    @property
    def n_genes(self) -> int:
        return self.params.size + self.consequents.size

    def get_genes(self) -> np.ndarray:
        return np.concatenate([self.params.reshape(-1), self.consequents])

    @classmethod
    def from_genes(cls, genes: np.ndarray, tnorm: str = "prod") -> "HierarchicalFIS":
        n_mf = DEFAULT_PARAMS.size
        return cls(genes[:n_mf].reshape(DEFAULT_PARAMS.shape),
                   np.clip(genes[n_mf:], 0.0, 100.0), tnorm=tnorm)

    def _t(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return a * b if self.tnorm == "prod" else np.minimum(a, b)

    def level1(self, i: int, j: int, table: np.ndarray, mu: list):
        act = aggregate(self._t(mu[i][:, :, None], mu[j][:, None, :]), table)
        u = defuzzify(act, OUT1_MF, GRID1)
        return act, u, refuzz(u, OUT1_MF)

    def infer_full(self, X: np.ndarray) -> dict:
        mu = fuzz(np.atleast_2d(X), self.params)
        act1, u1, m1 = self.level1(0, 2, RULE_U1, mu)   # S, E
        act2, u2, m2 = self.level1(1, 4, RULE_U2, mu)   # K, G
        f = self._t(self._t(m1[:, :, None, None, None], m2[:, None, :, None, None]),
                    self._t(mu[3][:, None, None, :, None], mu[5][:, None, None, None, :]))
        w = f.reshape(f.shape[0], -1)            # (n, 81) степени срабатывания правил
        den = np.maximum(w.sum(axis=1), 1e-9)
        if self.coef is not None:
            z = self._regressors(X, u1, u2) @ self.coef.T      # (n, 81)
            R = (w * z).sum(axis=1) / den
        else:
            R = (w * self.consequents[None, :]).sum(axis=1) / den
        return {"mu": mu, "act1": act1, "act2": act2, "act3": w,
                "u1": u1, "u2": u2, "R": R}

    @staticmethod
    def _regressors(X: np.ndarray, u1: np.ndarray, u2: np.ndarray) -> np.ndarray:
        """Линейные регрессоры следствий: [1, u1, u2, N', B']."""
        return np.column_stack([np.ones(len(X)), u1, u2,
                                X[:, 3] / INPUT_VARS[3][2], X[:, 5]])

    def fit_linear(self, X: np.ndarray, y: np.ndarray, ridge: float = 1e-4) -> np.ndarray:
        """МНК-оценка коэффициентов линейных следствий при фиксированных ФП."""
        out = self.infer_full(np.atleast_2d(X))
        w = out["act3"]
        wn = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-9)
        reg = self._regressors(np.atleast_2d(X), out["u1"], out["u2"])
        A = (wn[:, :, None] * reg[:, None, :]).reshape(len(np.atleast_2d(X)), -1)
        n_feat = A.shape[1]
        beta = np.linalg.solve(A.T @ A + ridge * np.eye(n_feat), A.T @ np.asarray(y))
        self.coef = beta.reshape(N_RULES, 5)
        return self.coef

    def infer(self, X: np.ndarray) -> np.ndarray:
        return self.infer_full(np.atleast_2d(X))["R"]

    def explain(self, x: np.ndarray, top: int = 5) -> dict:
        out = self.infer_full(np.atleast_2d(x)[:1])
        res = {k: (v[0] if isinstance(v, np.ndarray) else v) for k, v in out.items() if k != "mu"}
        res["mu"] = [m[0] for m in out["mu"]]
        wsum = max(float(np.sum(res["act3"])), 1e-12)
        res["act3"] = res["act3"] / wsum
        order = np.argsort(res["act3"])[::-1][:top]
        res["top_rules"] = [
            {"w": float(res["act3"][i]), "z": float(self.consequents[i]),
             "idx": tuple(int(v) for v in np.unravel_index(i, RULE_R.shape)),
             "terms": [TERMS[int(v)] for v in np.unravel_index(i, RULE_R.shape)]}
            for i in order if res["act3"][i] > 1e-6]
        return res


def repair_params(p: np.ndarray) -> np.ndarray:
    p = np.array(p, dtype=float)
    for i, (_, lo, hi) in enumerate(INPUT_VARS):
        eps = (hi - lo) * 0.005
        for k in range(3):
            a, b, c = np.sort(np.clip(p[i, k], lo, hi))
            if c - a < eps:
                a, c = max(lo, b - eps), min(hi, b + eps)
            p[i, k] = [a, b, c]
    return p