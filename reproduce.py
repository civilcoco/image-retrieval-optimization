"""One command: formal proof, runtime verification, benchmark, and audit."""
import argparse
from datetime import datetime
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def run(script, *args):
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "src" / script), *map(str, args)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="small functional rerun, not a performance conclusion")
    parser.add_argument("--formal-only", action="store_true", help="SMT proofs + saved formula replay; skip performance runs")
    args = parser.parse_args()
    print("EXE=", sys.executable, flush=True)
    run_id = datetime.now().strftime("rerun_%Y%m%d_%H%M%S_%f")
    proof_results = ROOT / "formal" / "results" / run_id
    run("formal_verify.py", "--out", proof_results)
    run("formal_verify.py", "--replay", proof_results)
    if args.formal_only:
        print("REPRODUCE FORMAL PASS", proof_results)
        sys.exit(0)
    results = ROOT / "results" / run_id
    run("verify.py", "--out", ROOT / "verification_rerun.json")
    extra = ["--sizes", "1000", "--queries", "16", "--repeats", "3"] if args.smoke else []
    run("experiment.py", "--out", results, "--config", ROOT / "results" / "reference" / "selected.json", *extra)
    if not args.smoke:
        run("pipeline.py", "--results", results)
    run("audit.py", "--results", results)
    print("REPRODUCE PASS", results)
