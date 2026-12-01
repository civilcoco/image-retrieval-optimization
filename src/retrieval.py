"""Exact top-k image search. All distances use float64 and uint8-valued inputs."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.spatial.distance import cdist


def stable_topk(distances, k):
    """Order by (squared distance, original database index), including boundary ties."""
    ids = np.empty((len(distances), k), dtype=np.int64)
    values = np.empty((len(distances), k), dtype=np.float64)
    for i, row in enumerate(distances):
        threshold = np.partition(row, k - 1)[k - 1]
        lower = np.flatnonzero(row < threshold)
        tied = np.flatnonzero(row == threshold)[:k - len(lower)]
        selected = np.concatenate((lower, tied))
        order = np.lexsort((selected, row[selected]))
        ids[i] = selected[order]
        values[i] = row[ids[i]]
    return ids, values


class SearchIndex:
    def __init__(self, images, method="direct"):
        if images.ndim != 2 or images.dtype != np.uint8 or not len(images):
            raise ValueError("database must be a nonempty 2D uint8 array")
        if method not in ("direct", "gram"):
            raise ValueError("method must be direct or gram")
        self.method = method
        self.x = np.array(images, dtype=np.float64, order="C")
        self.x.flags.writeable = False
        self.norms = np.einsum("ij,ij->i", self.x, self.x) if method == "gram" else None

    def search(self, queries, k=10, batch=32, workers=1):
        if queries.ndim != 2 or queries.dtype != np.uint8 or queries.shape[1] != self.x.shape[1]:
            raise ValueError("queries must be a matching 2D uint8 array")
        if not 1 <= k <= len(self.x) or batch < 1 or workers < 1:
            raise ValueError("invalid k, batch or workers")
        if len(queries) == 0:
            return np.empty((0, k), dtype=np.int64), np.empty((0, k), dtype=np.float64)
        q = np.asarray(queries, dtype=np.float64, order="C")

        def block(start):
            chunk = q[start:start + batch]
            if self.method == "direct":
                distances = cdist(chunk, self.x, metric="sqeuclidean")
            else:
                distances = chunk @ self.x.T
                distances *= -2
                distances += self.norms
                distances += np.einsum("ij,ij->i", chunk, chunk)[:, None]
            return stable_topk(distances, k)

        starts = range(0, len(q), batch)
        if workers == 1:
            outputs = [block(start) for start in starts]
        else:
            # Native NumPy/SciPy kernels release the GIL. x is shared read-only.
            # Pool creation and joining are intentionally included in request time.
            with ThreadPoolExecutor(max_workers=workers) as pool:
                outputs = list(pool.map(block, starts))
        return tuple(np.concatenate([o[i] for o in outputs]) for i in (0, 1))
