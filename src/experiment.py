"""Randomized paired measurements. Timing contains distance, top-k, and pool setup."""
import argparse
import contextlib
import csv
from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import random
import sys
import time

import numpy as np
import psutil
import scipy
import threadpoolctl
from threadpoolctl import threadpool_info, threadpool_limits

from data import load_data
from retrieval import SearchIndex


def save_json(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def environment():
    config = io.StringIO()
    with contextlib.redirect_stdout(config):
        np.show_config()
    cpu = platform.processor()
    if sys.platform == "win32":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0]
    process = psutil.Process()
    return {"timestamp": datetime.now().astimezone().isoformat(), "python": sys.executable,
            "python_version": platform.python_version(), "platform": platform.platform(), "cpu": cpu,
            "cores_physical": psutil.cpu_count(logical=False), "cores_logical": psutil.cpu_count(),
            "memory_bytes": psutil.virtual_memory().total, "affinity": process.cpu_affinity() if hasattr(process, "cpu_affinity") else None,
            "numpy": np.__version__, "scipy": scipy.__version__, "threadpoolctl": threadpoolctl.__version__,
            "psutil": psutil.__version__, "blas": threadpool_info(), "numpy_config": config.getvalue(),
            "thread_env": {k: os.environ.get(k) for k in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"]},
            "timer": "time.perf_counter", "blas_threads_controlled_to": 1}


def digest(result):
    return hashlib.sha256(result[0].tobytes() + result[1].tobytes()).hexdigest()


def tune(x, q, out):
    # Development queries never overlap formal query IDs 0..127.
    index = SearchIndex(x[:10000], "gram")
    configs = [(b, w) for b in (8, 16, 32, 64) for w in (1, 2, 4, 8)]
    rows = []
    rng = random.Random(113)
    for b, w in configs:
        index.search(q[9000:9128], batch=b, workers=w)
    for rep in range(3):
        order = configs.copy()
        rng.shuffle(order)
        for b, w in order:
            start = time.perf_counter()
            result = index.search(q[9000:9128], batch=b, workers=w)
            rows.append({"repeat": rep, "batch": b, "workers": w, "seconds": time.perf_counter() - start,
                         "digest": digest(result)})
    assert len({r["digest"] for r in rows}) == 1
    with (out / "tuning.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    med = {(b, w): float(np.median([r["seconds"] for r in rows if r["batch"] == b and r["workers"] == w])) for b, w in configs}
    # Freeze a shared batch size so changing workers is a clean ablation.
    batch, workers = min(med, key=med.get)
    selected = {"batch": batch, "workers": workers, "development_database": 10000,
                "development_query_range": [9000, 9128], "selection": "minimum median of 3 development repeats",
                "medians": [{"batch": b, "workers": w, "seconds": med[b, w]} for b, w in configs]}
    save_json(out / "selected.json", selected)
    print("TUNING selected", batch, workers, "median", med[batch, workers], flush=True)
    return selected


def summarize(rows):
    summary = []
    rng = np.random.default_rng(1126)
    for n in sorted({r["n"] for r in rows}):
        subset = [r for r in rows if r["n"] == n]
        for name in dict.fromkeys(r["variant"] for r in subset):
            selected = sorted((r for r in subset if r["variant"] == name), key=lambda r: r["repeat"])
            base = sorted((r for r in subset if r["variant"] == "direct_1"), key=lambda r: r["repeat"])
            ts = np.array([r["seconds"] for r in selected])
            ratios = np.array([a["seconds"] / b["seconds"] for a, b in zip(base, selected)])
            samples = rng.choice(ratios, size=(10000, len(ratios)), replace=True)
            low, high = np.quantile(np.median(samples, axis=1), [0.025, 0.975])
            summary.append({"n": n, "queries": selected[0]["queries"], "variant": name, "repeats": len(ts),
                            "median_s": float(np.median(ts)), "min_s": float(ts.min()), "max_s": float(ts.max()),
                            "qps": float(selected[0]["queries"] / np.median(ts)),
                            "median_paired_speedup": float(np.median(ratios)), "speedup_ci95": [float(low), float(high)]})
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--sizes", default="10000,30000,60000")
    parser.add_argument("--queries", type=int, default=128)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--config", help="previously frozen selected.json; otherwise tune on separate queries")
    args = parser.parse_args()
    if not 1 <= args.queries <= 1000 or args.repeats < 3:
        parser.error("queries must be 1..1000 and repeats >=3")
    sizes = [int(v) for v in args.sizes.split(",")]
    if any(n < 10 or n > 60000 for n in sizes):
        parser.error("database sizes must be 10..60000")
    out = Path(args.out).resolve(); out.mkdir(parents=True, exist_ok=False)
    save_json(out / "env.json", environment())
    save_json(out / "command.json", {"argv": sys.argv, "seed": 814, "queries": [0, args.queries],
                                    "database_selection": "first N official training images", "sizes": sizes,
                                    "timing_scope": "resident index: query conversion + distances + deterministic top-k + thread pool lifetime"})
    source_dir = Path(__file__).parent
    save_json(out / "source_hashes.json", {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source_dir.glob("*.py")})
    x, q = load_data(); rng = random.Random(814)
    rows, setup, one_shot, breakdown = [], [], [], []
    with threadpool_limits(limits=1):
        selected = json.loads(Path(args.config).read_text(encoding="utf-8")) if args.config else tune(x, q, out)
        save_json(out / "selected.json", selected)
        save_json(out / "effective_threadpools.json", threadpool_info())
        b, w = selected["batch"], selected["workers"]
        variants = {"direct_1": ("direct", b, 1), "direct_w": ("direct", b, w),
                    "gram_1": ("gram", b, 1), "gram_w": ("gram", b, w), "gram_querywise": ("gram", 1, 1)}
        save_json(out / "variants.json", variants)
        with (out / "timings.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, ["n", "queries", "repeat", "order", "variant", "seconds", "cpu_seconds", "rss_after_bytes", "digest", "correct"])
            writer.writeheader()
            for n in sizes:
                indexes = {}
                for method in ("direct", "gram"):
                    start = time.perf_counter(); indexes[method] = SearchIndex(x[:n], method)
                    setup.append({"n": n, "method": method, "seconds": time.perf_counter() - start,
                                  "index_array_bytes": indexes[method].x.nbytes + (indexes[method].norms.nbytes if method == "gram" else 0)})
                baseline = indexes["direct"].search(q[:args.queries], batch=b)
                for name, (method, batch, workers) in variants.items():
                    warm = indexes[method].search(q[:args.queries], batch=batch, workers=workers)
                    assert np.array_equal(warm[0], baseline[0]) and np.array_equal(warm[1], baseline[1])
                for rep in range(args.repeats):
                    order = list(variants); rng.shuffle(order)
                    for position, name in enumerate(order):
                        method, batch, workers = variants[name]
                        cpu = time.process_time(); start = time.perf_counter()
                        result = indexes[method].search(q[:args.queries], batch=batch, workers=workers)
                        elapsed = time.perf_counter() - start; cpu_elapsed = time.process_time() - cpu
                        assert np.array_equal(result[0], baseline[0]) and np.array_equal(result[1], baseline[1])
                        row = {"n": n, "queries": args.queries, "repeat": rep, "order": position, "variant": name,
                               "seconds": elapsed, "cpu_seconds": cpu_elapsed,
                               "rss_after_bytes": psutil.Process().memory_info().rss, "digest": digest(result), "correct": True}
                        rows.append(row); writer.writerow(row); f.flush()
                    print("MEASURE", n, "repeat", rep + 1, "PASS", flush=True)
                np.savez_compressed(out / f"topk_{n}.npz", ids=baseline[0], distances=baseline[1])
                # Instrument components only after primary measurements, on full fixed query set.
                from retrieval import stable_topk
                from scipy.spatial.distance import cdist
                for method in ("direct", "gram"):
                    for rep in range(3):
                        idx = indexes[method]; qf = q[:args.queries].astype(np.float64)
                        start = time.perf_counter()
                        if method == "direct":
                            d = cdist(qf, idx.x, "sqeuclidean")
                        else:
                            d = qf @ idx.x.T; d *= -2; d += idx.norms
                            d += np.einsum("ij,ij->i", qf, qf)[:, None]
                        distance_s = time.perf_counter() - start
                        start = time.perf_counter(); stable_topk(d, 10)
                        breakdown.append({"n": n, "method": method, "repeat": rep, "distance_s": distance_s,
                                          "topk_s": time.perf_counter() - start,
                                          "scope": "single worker; all queries in one batch; separate diagnostic"})
                del d, indexes
                for rep in range(3):
                    order = list(variants); rng.shuffle(order)
                    for name in order:
                        method, batch, workers = variants[name]
                        start = time.perf_counter(); index = SearchIndex(x[:n], method)
                        result = index.search(q[:args.queries], batch=batch, workers=workers)
                        elapsed = time.perf_counter() - start
                        assert np.array_equal(result[0], baseline[0]) and np.array_equal(result[1], baseline[1])
                        one_shot.append({"n": n, "variant": name, "repeat": rep, "seconds": elapsed,
                                         "scope": "in-memory uint8 to float64 + index norms + full search; disk/download excluded"})
                        del index
    save_json(out / "setup.json", setup); save_json(out / "one_shot.json", one_shot)
    save_json(out / "breakdown.json", breakdown)
    save_json(out / "summary.json", summarize(rows))
    save_json(out / "completion.json", {"pass": True, "measurements": len(rows), "one_shot_measurements": len(one_shot),
                                       "all_topk_ids_and_distances_equal": True})
    print("EXPERIMENT PASS", len(rows), "timed runs;", len(one_shot), "one-shot runs", flush=True)


if __name__ == "__main__":
    main()
