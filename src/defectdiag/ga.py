
"""Вещественный генетический алгоритм (BLX-alpha + гауссова мутация)."""
from __future__ import annotations

import numpy as np

from .fuzzy import INPUT_VARS


def make_bounds(n_rules: int = 81) -> tuple:
    lo, hi = [], []
    for _, a, b in INPUT_VARS:
        for _k in range(3):
            lo.extend([a, a, a])
            hi.extend([b, b, b])
    n_mf = len(lo)
    lo = np.array(lo + [0.0] * n_rules)
    hi = np.array(hi + [100.0] * n_rules)
    return lo, hi, n_mf


class GA:
    def __init__(self, fitness, bounds: tuple, pop_size: int = 50, generations: int = 50,
                 crossover: float = 0.9, mutation: float = 0.12, alpha: float = 0.3,
                 elite: int = 2, seed: int = 0, freeze: np.ndarray | None = None,
                 sigma_decay: float = 0.985):
        self.fitness = fitness
        self.lo, self.hi, self.n_mf = bounds
        self.n = len(self.lo)
        self.pop_size = pop_size
        self.generations = generations
        self.pc, self.pm, self.alpha, self.elite = crossover, mutation, alpha, elite
        self.rng = np.random.default_rng(seed)
        self.freeze = freeze
        self.sigma_decay = sigma_decay
        self.sigma_scale = 1.0
        self.history = []

    def _init(self, seed_genes: np.ndarray | None) -> np.ndarray:
        pop = self.rng.uniform(self.lo, self.hi, size=(self.pop_size, self.n))
        if seed_genes is not None:
            pop[0] = np.clip(seed_genes, self.lo, self.hi)
        if self.freeze is not None:
            pop[:, self.freeze] = np.asarray(seed_genes)[self.freeze]
        return pop

    def run(self, seed_genes: np.ndarray | None = None, verbose: bool = True) -> dict:
        pop = self._init(seed_genes)
        fit = np.array([self.fitness(ind) for ind in pop])
        i = int(np.argmin(fit))
        best, best_fit = pop[i].copy(), float(fit[i])
        self.history = [(0, best_fit, float(fit.mean()))]
        for gen in range(1, self.generations + 1):
            order = np.argsort(fit)
            new = [pop[j].copy() for j in order[: self.elite]]
            while len(new) < self.pop_size:
                p1, p2 = self._tournament(pop, fit), self._tournament(pop, fit)
                c1, c2 = self._blx(p1, p2) if self.rng.random() < self.pc else (p1.copy(), p2.copy())
                new.append(self._mutate(c1))
                if len(new) < self.pop_size:
                    new.append(self._mutate(c2))
            pop = np.clip(np.array(new), self.lo, self.hi)
            self.sigma_scale *= self.sigma_decay
            fit = np.array([self.fitness(ind) for ind in pop])
            i = int(np.argmin(fit))
            if fit[i] < best_fit:
                best, best_fit = pop[i].copy(), float(fit[i])
            self.history.append((gen, best_fit, float(fit.mean())))
            if verbose and gen % 10 == 0:
                print("  поколение %3d: J=%.4f (средний %.4f)" % (gen, best_fit, fit.mean()))
        return {"best": best, "fitness": best_fit, "history": np.array(self.history)}

    def _tournament(self, pop, fit, k: int = 3) -> np.ndarray:
        idx = self.rng.integers(0, len(pop), size=k)
        return pop[idx[np.argmin(fit[idx])]]

    def _blx(self, p1: np.ndarray, p2: np.ndarray) -> tuple:
        lo, hi = np.minimum(p1, p2), np.maximum(p1, p2)
        d = hi - lo
        return (self.rng.uniform(lo - self.alpha * d, hi + self.alpha * d),
                self.rng.uniform(lo - self.alpha * d, hi + self.alpha * d))

    def _mutate(self, ind: np.ndarray) -> np.ndarray:
        ind = ind.copy()
        mask = self.rng.random(self.n) < self.pm
        if self.freeze is not None:
            mask &= ~self.freeze
        if mask.any():
            sigma = 0.08 * self.sigma_scale * (self.hi[mask] - self.lo[mask])
            ind[mask] += self.rng.normal(0.0, sigma)
        if self.freeze is not None:
            ind[self.freeze] = np.asarray(ind)[self.freeze]
        return ind