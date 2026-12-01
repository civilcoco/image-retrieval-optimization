"""Measure fresh-process startup through data validation/decode and final top-k."""
import argparse
import json
from pathlib import Path
import random
import subprocess
import sys
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", required=True)
    parser.add_argument("--child", choices=["direct_1", "gram_w"])
    args = parser.parse_args()
    root = Path(args.results)
    config = json.loads((root / "selected.json").read_text(encoding="utf-8"))
    if args.child:
        # Imports belong to the parent-measured total, outside internal phase counters.
        from data import load_data
        from retrieval import SearchIndex
        from experiment import digest
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            start = time.perf_counter(); x, q = load_data()
            data_s = time.perf_counter() - start
            method, workers = ("direct", 1) if args.child == "direct_1" else ("gram", config["workers"])
            start = time.perf_counter(); index = SearchIndex(x, method)
            prepare_s = time.perf_counter() - start
            start = time.perf_counter(); result = index.search(q[:128], batch=config["batch"], workers=workers)
            query_s = time.perf_counter() - start
        print(json.dumps({"data_s": data_s, "prepare_s": prepare_s, "query_s": query_s, "digest": digest(result)}))
        return
    rows = []; rng = random.Random(791)
    for rep in range(3):
        names = ["direct_1", "gram_w"]; rng.shuffle(names)
        for name in names:
            start = time.perf_counter()
            completed = subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).resolve()),
                                        "--results", str(root), "--child", name], text=True,
                                       encoding="utf-8", capture_output=True, check=True)
            elapsed = time.perf_counter() - start
            row = json.loads(completed.stdout.strip().splitlines()[-1])
            row.update(variant=name, repeat=rep, total_process_s=elapsed)
            rows.append(row)
            print("PIPELINE", rep + 1, name, round(elapsed, 4), "s", flush=True)
    assert len({r["digest"] for r in rows}) == 1
    # This is fresh-process timing, NOT a claim that the OS filesystem cache is cold.
    (root / "pipeline.json").write_text(json.dumps({"rows": rows, "n": 60000, "queries": 128,
        "scope": "fresh Python process; imports + checksummed local gzip loading + decode + index + top-k; OS page cache uncontrolled; network download excluded"}, indent=2), encoding="utf-8")
    print("PIPELINE PASS: 6 fresh processes, identical top-k IDs and distances")


if __name__ == "__main__":
    main()
