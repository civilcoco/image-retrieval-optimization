"""Fail closed on incomplete timing groups, wrong digests or stale summaries."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np


def audit(root):
    root = Path(root)
    completion = json.loads((root / "completion.json").read_text(encoding="utf-8"))
    rows = list(csv.DictReader((root / "timings.csv").open(encoding="utf-8")))
    summary = json.loads((root / "summary.json").read_text(encoding="utf-8"))
    assert completion["pass"] and completion["measurements"] == len(rows)
    variants = set(json.loads((root / "variants.json").read_text(encoding="utf-8")))
    one_shot = json.loads((root / "one_shot.json").read_text(encoding="utf-8"))
    assert len(one_shot) == completion["one_shot_measurements"]
    for n in {r["n"] for r in one_shot}:
        for repeat in range(3):
            cells = [r for r in one_shot if r["n"] == n and r["repeat"] == repeat]
            assert len(cells) == len(variants) and {r["variant"] for r in cells} == variants
            assert all(r["seconds"] > 0 for r in cells)
    for n in {r["n"] for r in rows}:
        group = [r for r in rows if r["n"] == n]
        assert len({r["digest"] for r in group}) == 1
        assert all(r["correct"] == "True" and float(r["seconds"]) > 0 for r in group)
        for repeat in {r["repeat"] for r in group}:
            cells = [r for r in group if r["repeat"] == repeat]
            assert len(cells) == len(variants) and {r["variant"] for r in cells} == variants
        evidence = np.load(root / f"topk_{n}.npz")
        assert evidence["ids"].shape == (int(group[0]["queries"]), 10)
        for result in [s for s in summary if str(s["n"]) == n]:
            ts = [float(r["seconds"]) for r in group if r["variant"] == result["variant"]]
            assert len(ts) == result["repeats"] and np.isclose(np.median(ts), result["median_s"], rtol=0, atol=1e-12)
    if (root / "pipeline.json").exists():
        pipeline = json.loads((root / "pipeline.json").read_text(encoding="utf-8"))
        assert len(pipeline["rows"]) == 6 and len({r["digest"] for r in pipeline["rows"]}) == 1
        assert all(r["total_process_s"] > r["query_s"] for r in pipeline["rows"])
    result = {"pass": True, "timed_runs": len(rows), "summary_rows": len(summary), "complete_groups": True,
              "matching_topk_digests": True, "summary_recalculation": True}
    (root / "audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"AUDIT PASS: {len(rows)} timed runs; {len(summary)} summaries; complete groups; exact result agreement")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("--results", required=True)
    audit(parser.parse_args().results)
