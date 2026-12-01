"""Independent integer oracle, edge cases, and exhaustive coordinate identity check."""
import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist
from threadpoolctl import threadpool_limits

from data import load_data
from retrieval import SearchIndex


def verify(output):
    rng = np.random.default_rng(20261111)
    tests = []
    # Exhaust all possible pairs in one uint8 coordinate; additivity extends identity.
    a = np.arange(256, dtype=np.int64)[:, None]
    b = np.arange(256, dtype=np.int64)[None, :]
    assert np.array_equal((a - b) ** 2, a * a + b * b - 2 * a * b)
    assert 4 * 784 * 255 ** 2 < 2 ** 53
    tests.append({"test": "exhaustive_scalar_identity", "pairs": 65536, "pass": True})
    cases = [
        (rng.integers(0, 256, (53, 784), dtype=np.uint8), rng.integers(0, 256, (9, 784), dtype=np.uint8), 10),
        (np.zeros((17, 784), dtype=np.uint8), np.zeros((7, 784), dtype=np.uint8), 10),
        (np.full((13, 784), 255, dtype=np.uint8), np.zeros((3, 784), dtype=np.uint8), 13),
        (np.array([[0], [1], [1], [2], [0]], dtype=np.uint8), np.array([[1], [0]], dtype=np.uint8), 3),
        (np.array([[255]], dtype=np.uint8), np.array([[0]], dtype=np.uint8), 1),
    ]
    comparisons = 0
    with threadpool_limits(limits=1):
        for number, (x, q, k) in enumerate(cases):
            xi, qi = x.astype(np.int64), q.astype(np.int64)
            dist = ((qi[:, None] - xi[None, :]) ** 2).sum(axis=2)
            want = np.argsort(dist, axis=1, kind="stable")[:, :k]
            values = np.take_along_axis(dist, want, axis=1)
            for method in ("direct", "gram"):
                for batch in (1, 4, 32):
                    for workers in (1, 2, 4):
                        got, got_values = SearchIndex(x, method).search(q, k, batch, workers)
                        assert np.array_equal(got, want), (number, method, batch, workers)
                        assert np.array_equal(got_values, values)
                        comparisons += 1
        tests.append({"test": "integer_oracle_edge_cases", "configurations": comparisons, "pass": True})
        index = SearchIndex(cases[0][0], "gram")
        assert index.search(np.empty((0, 784), np.uint8))[0].shape == (0, 10)
        invalid = [lambda: index.search(cases[0][1], k=0),
                   lambda: index.search(cases[0][1], batch=0),
                   lambda: index.search(cases[0][1], workers=0),
                   lambda: index.search(cases[0][1].astype(np.float32)),
                   lambda: SearchIndex(np.empty((0, 784), np.uint8)),
                   lambda: SearchIndex(cases[0][0], "bad")]
        for call in invalid:
            try:
                call()
            except ValueError:
                pass
            else:
                raise AssertionError("invalid input accepted")
        tests.append({"test": "empty_and_invalid_inputs", "checks": 7, "pass": True})
        x, q = load_data()
        # Full, real database; verify every distance, not only returned nearest IDs.
        reference = cdist(q[:16].astype(np.float64), x.astype(np.float64), "sqeuclidean")
        gram = SearchIndex(x, "gram")
        qf = q[:16].astype(np.float64)
        actual = qf @ gram.x.T
        actual *= -2
        actual += gram.norms
        actual += np.einsum("ij,ij->i", qf, qf)[:, None]
        assert np.array_equal(reference, actual)
        tests.append({"test": "real_database_all_distances", "distances": reference.size,
                      "max_absolute_error": float(np.max(np.abs(reference - actual))), "pass": True})
    result = {"pass": True, "tests": tests,
              "scope": "uint8 image inputs and float64 arithmetic; no claim of whole-program formal proof"}
    Path(output).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("VERIFY PASS: 65536 scalar pairs; 90 oracle configurations; 7 interface checks; 960000 real distances")
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    verify(parser.parse_args().out)
