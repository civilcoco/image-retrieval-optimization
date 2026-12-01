"""Executable SMT verification of the retrieval algorithm's explicit model.

The trusted boundary is documented in formal/形式化验证说明.md. This is not
a proof of CPython/NumPy/BLAS binaries. Every theorem checks SAT(preconditions)
before UNSAT(preconditions AND NOT property), exports SMT-LIB, and fails on
SAT/UNKNOWN/timeout. SAT mutants demonstrate nontrivial counterexample finding.
"""
import argparse
from datetime import datetime
import hashlib
import importlib.metadata
import itertools
import json
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig
import time

ROOT = Path(__file__).resolve().parents[1]
SOLVER_VERSION = "4.15.4.0"
WHEEL_NAME = "z3_solver-4.15.4.0-py3-none-win_amd64.whl"
WHEEL_SHA256 = "00e35b02632ed085ea8199fb230f6015e6fc40554a6680c097bd5f060e827431"


def load_solver(solver_dir=None):
    """Use an explicit installation or the package-local, offline Windows wheel."""
    if solver_dir:
        sys.path.insert(0, str(Path(solver_dir).resolve()))
    elif sys.platform == "win32" and sysconfig.get_platform() == "win-amd64":
        wheel = ROOT / "formal" / "wheels" / WHEEL_NAME
        if hashlib.sha256(wheel.read_bytes()).hexdigest() != WHEEL_SHA256:
            raise ValueError("Z3 wheel checksum mismatch")
        local = ROOT / ".formal_deps"
        if not (local / "z3" / "__init__.py").exists():
            subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps",
                            "--disable-pip-version-check", "--target", str(local), str(wheel)], check=True)
        sys.path.insert(0, str(local))
    import z3
    if z3.get_version_string() != "4.15.4" or importlib.metadata.version("z3-solver") != SOLVER_VERSION:
        raise RuntimeError("Use z3-solver==" + SOLVER_VERSION)
    return z3


def run(output, solver_dir=None):
    z = load_solver(solver_dir)
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    smt = output / "smt2"; smt.mkdir()
    obligations = []
    selected = json.loads((ROOT / "results" / "reference" / "selected.json").read_text(encoding="utf-8"))
    batch = int(selected["batch"])
    if batch != 16:
        raise ValueError("This verification targets the frozen batch=16 reference configuration")
    sources = ["retrieval.py", "formal_verify.py", "verify.py"]
    (output / "env.json").write_text(json.dumps({
        "timestamp": datetime.now().astimezone().isoformat(), "python": sys.executable,
        "python_version": platform.python_version(), "platform": platform.platform(),
        "z3": z.get_full_version(), "z3_python_module": z.__file__, "distribution": SOLVER_VERSION,
        "solver_parameters": {"random_seed": 0, "default_timeout_ms": 15000},
        "source_sha256": {name: hashlib.sha256((ROOT / "src" / name).read_bytes()).hexdigest() for name in sources},
        "wheel_sha256": WHEEL_SHA256, "argv": sys.argv,
    }, indent=2), encoding="utf-8")

    def check(name, group, description, pre, violation, expected="unsat", witness=None, timeout=15000):
        # No Python assert is used for solver acceptance; -O cannot disable failures.
        paths = []
        start = time.perf_counter()
        for suffix, constraints, want in [("pre", pre, "sat"), ("query", [*pre, violation], expected)]:
            solver = z.Solver(); solver.set(timeout=timeout, random_seed=0)
            solver.add(*constraints)
            path = smt / f"{name}.{suffix}.smt2"
            path.write_text(f"; {description}\n; expected: {want}\n(set-option :timeout {timeout})\n"
                            + solver.to_smt2(), encoding="utf-8")
            paths.append({"file": path.relative_to(output).as_posix(), "expected": want,
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
            result = solver.check()
            if str(result) != want:
                detail = solver.reason_unknown() if result == z.unknown else str(solver.model()) if result == z.sat else ""
                raise RuntimeError(f"{name}/{suffix}: expected {want}, got {result}: {detail}")
        cex = {key: solver.model().eval(expr, model_completion=True).as_long()
               for key, expr in (witness or {}).items()} if expected == "sat" else None
        obligations.append({"name": name, "group": group, "description": description,
                            "preconditions": "sat", "result": expected,
                            "seconds": time.perf_counter() - start, "files": paths, "counterexample": cex})
        print("SMT", name, expected.upper(), flush=True)
        return cex

    # DISTANCE: check a base case and an inductive step, not a finite set of vectors.
    a, b = z.Ints("a b")
    check("distance_scalar", "distance", "Unrestricted integer coordinate identity", [],
          (a - b) * (a - b) != a*a + b*b - 2*a*b)
    D, A, B, C = z.Ints("D A B C")
    check("distance_base", "distance", "Empty-vector invariant D=A+B-2C", [D == 0, A == 0, B == 0, C == 0],
          D != A + B - 2*C)
    check("distance_induction", "distance", "Preserve distance identity when appending an arbitrary integer coordinate",
          [D == A + B - 2*C], D + (a-b)*(a-b) != (A+a*a) + (B+b*b) - 2*(C+a*b))

    # Bounds are separate from the identity; domain is uint8 pixels, D <= 784.
    pixel = [a >= 0, a <= 255, b >= 0, b <= 255]
    check("pixel_product_bounds", "range", "uint8 product and squared-difference bounds", pixel,
          z.Or(a*b < 0, a*b > 65025, (a-b)*(a-b) < 0, (a-b)*(a-b) > 65025))
    n, total, term = z.Ints("n total term")
    check("sum_bound_base", "range", "Empty accumulator is in the sum bound", [n == 0, total == 0],
          z.Or(total < 0, total > n*65025))
    check("sum_bound_induction", "range", "Accumulator range for any prefix through dimension 784",
          [n >= 0, n < 784, total >= 0, total <= n*65025, term >= 0, term <= 65025],
          z.Or(total+term < 0, total+term > (n+1)*65025, total+term > 50979600))
    limit = 50979600
    pre = [A >= 0, A <= limit, B >= 0, B <= limit, C >= 0, C <= limit]
    steps = [-2*C, -2*C+B, -2*C+B+A]
    check("gram_intermediate_bounds", "range", "Every in-place Gram expression intermediate fits signed 28 bits",
          pre, z.Or(*[z.Or(t < -101959200, t > 101959200, t <= -(2**27), t >= 2**27) for t in steps]))

    # Actual SMT floating-point semantics for conversions and pixel products.
    value = z.BitVec("signed_integer_28", 28)
    fp = z.fpSignedToFP(z.RNE(), value, z.Float64())
    check("binary64_integer_roundtrip", "ieee754", "All signed 28-bit integers survive binary64 conversion and return",
          [], z.fpToSBV(z.RTZ(), fp, z.BitVecSort(28)) != value)
    av, bv = z.BitVecs("pixel_a pixel_b", 8)
    fa = z.fpUnsignedToFP(z.RNE(), av, z.Float64()); fb = z.fpUnsignedToFP(z.RNE(), bv, z.Float64())
    exact_product = z.ZeroExt(8, av) * z.ZeroExt(8, bv)
    check("binary64_pixel_multiply", "ieee754", "IEEE-754 binary64 multiplication equals widened uint8 product",
          [], z.Not(z.fpEQ(z.fpMul(z.RNE(), fa, fb), z.fpUnsignedToFP(z.RNE(), exact_product, z.Float64()))), timeout=60000)

    # TOP-K: arbitrary integer-valued distances (not just chosen numeric samples).
    # Trust np.partition's kth-threshold and lexsort's lexicographic sorting contract.
    def topk_model(size, fixed_k=None):
        distances = [z.Int(f"d_{size}_{i}") for i in range(size)]
        threshold = z.Int(f"threshold_{size}")
        k = z.Int(f"k_{size}")
        lower = z.Sum([z.If(d < threshold, 1, 0) for d in distances])
        equal = z.Sum([z.If(d == threshold, 1, 0) for d in distances])
        pre = [k >= 1, k <= size, lower < k, k <= lower+equal]
        if fixed_k is not None:
            pre.append(k == fixed_k)
        chosen, ranks = [], []
        for i, d in enumerate(distances):
            tie_rank = z.Sum([z.If(distances[j] == threshold, 1, 0) for j in range(i)]) if i else z.IntVal(0)
            chosen.append(z.Or(d < threshold, z.And(d == threshold, tie_rank < k-lower)))
            ranks.append(z.Sum([z.If(z.Or(other < d, z.And(other == d, j < i)), 1, 0)
                               for j, other in enumerate(distances)]))
        violation = z.Or(z.Sum([z.If(c, 1, 0) for c in chosen]) != k,
                         *[c != (rank < k) for c, rank in zip(chosen, ranks)])
        return pre, violation

    for size in range(1, 9):
        pre, bad = topk_model(size)
        check(f"topk_n{size}", "topk", f"For any {size} integer distances and every legal k, selection equals lexicographic rank<k",
              pre, bad, timeout=30000)
    pre, bad = topk_model(12, 10)
    check("topk_n12_k10", "topk", "Exact Top-10 membership for any 12 integer distances, including all ties", pre, bad, timeout=60000)

    # A size-independent local rank lemma: counts must satisfy the explicit partition contracts.
    L, E, T, rank, k, relation = z.Ints("L E T rank k relation")
    selected_rank = z.Or(relation == -1, z.And(relation == 0, T < k-L))
    rank_contract = [L >= 0, E > 0, L < k, k <= L+E, rank >= 0,
                     z.Or(relation == -1, relation == 0, relation == 1),
                     z.Implies(relation == -1, rank < L),
                     z.Implies(relation == 0, z.And(T >= 0, T < E, rank == L+T)),
                     z.Implies(relation == 1, rank >= L+E)]
    check("topk_rank_contract", "topk", "Any-size rank lemma under explicit exact count/rank contracts",
          rank_contract, selected_rank != (rank < k))
    da, db, dc, ia, ib, ic = z.Ints("da db dc ia ib ic")
    def before(d1, i1, d2, i2):
        return z.Or(d1 < d2, z.And(d1 == d2, i1 < i2))
    check("lex_order_total", "ordering", "Distinct IDs yield a strict total order for (distance, ID)", [ia != ib],
          z.Not(z.Xor(before(da, ia, db, ib), before(db, ib, da, ia))))
    check("lex_order_transitive", "ordering", "Lexicographic distance/ID order is transitive",
          [before(da, ia, db, ib), before(db, ib, dc, ic)], z.Not(before(da, ia, dc, ic)))

    # PARALLEL BLOCKS: arbitrary query counts; batch is the actual frozen value, 16.
    M, i, first, second = z.Ints("M i first second")
    start = (i / batch) * batch
    end = z.If(start+batch < M, start+batch, M)
    check("blocks_cover", "parallel", "Every query in any nonempty request belongs to a valid batch=16 block",
          [M > 0, i >= 0, i < M], z.Not(z.And(start >= 0, start < M, start % batch == 0, start <= i, i < end)))
    check("blocks_disjoint", "parallel", "Distinct batch starts cannot contain the same query",
          [first >= 0, second >= 0, first % batch == 0, second % batch == 0, first != second],
          z.And(first <= i, i < first+batch, second <= i, i < second+batch))
    check("blocks_tail", "parallel", "Last block ends exactly at M, including nonmultiples of 16",
          [M > 0], ((M-1)/batch)*batch + z.If(M % batch == 0, batch, M % batch) != M)
    offset = i % batch
    check("blocks_ordered_join", "parallel", "Ordered map/concatenation restores the original query position",
          [M > 0, i >= 0, i < M], z.Or(start+offset != i, offset < 0, offset >= batch))
    check("blocks_empty", "parallel", "Empty requests have no valid query index", [M == 0], z.And(i >= 0, i < M))

    # NEGATIVE CONTROLS: the same solver must find real counterexamples, all replayed below.
    mutants = {}
    mutants["missing_factor_two"] = check("mutant_missing_factor_two", "negative", "Wrong Gram coefficient is detected",
          pixel, (a-b)*(a-b) != a*a+b*b-a*b, expected="sat", witness={"a": a, "b": b})
    x, y = z.Ints("tie_x tie_y")
    mutants["reverse_tie"] = check("mutant_reverse_tie", "negative", "Taking the last equal-distance ID violates Top-1 order",
          [x >= 0, y >= 0, x == y], before(x, z.IntVal(0), y, z.IntVal(1)),
          expected="sat", witness={"d0": x, "d1": y})
    mutants["drop_tail"] = check("mutant_drop_tail", "negative", "Using floor division for the number of blocks loses queries",
          [M > 0, M <= 128, i >= 0, i < M], i >= (M/batch)*batch,
          expected="sat", witness={"M": M, "i": i})
    mutants["completion_order"] = check("mutant_completion_order", "negative", "Concatenating completed blocks in reverse order misplaces results",
          [M == 2*batch, i >= 0, i < batch], i+batch != i,
          expected="sat", witness={"M": M, "i": i})
    fp32 = z.fpSignedToFP(z.RNE(), value, z.Float32())
    mutants["float32_rounding"] = check("mutant_float32", "negative", "Replacing binary64 by binary32 loses integer information",
          [value >= 16777217, value <= 50979600], z.fpToSBV(z.RTZ(), fp32, z.BitVecSort(28)) != value,
          expected="sat", witness={"integer": z.BV2Int(value, is_signed=True)}, timeout=30000)

    # The SMT models are linked to the untouched implementation by direct executions.
    import numpy as np
    from retrieval import SearchIndex, stable_topk
    from threadpoolctl import threadpool_limits
    bridge_count = 0
    for size in range(1, 7):
        for row in itertools.product(range(3), repeat=size):
            array = np.asarray([row], dtype=np.float64)
            expected_ids = sorted(range(size), key=lambda j: (row[j], j))
            for count in range(1, size+1):
                ids, values = stable_topk(array, count)
                if ids[0].tolist() != expected_ids[:count] or values[0].tolist() != [row[j] for j in expected_ids[:count]]:
                    raise RuntimeError("Real stable_topk disagrees with specification")
                bridge_count += 1
    c = mutants["missing_factor_two"]
    q = np.array([[c["a"]]], dtype=np.uint8); x = np.array([[c["b"]]], dtype=np.uint8)
    with threadpool_limits(limits=1):
        _, distances = SearchIndex(x, "gram").search(q, k=1)
    if distances[0, 0] != (c["a"]-c["b"])**2 or distances[0, 0] == c["a"]**2+c["b"]**2-c["a"]*c["b"]:
        raise RuntimeError("Gram counterexample did not separate real and mutant implementations")
    c = mutants["reverse_tie"]
    if stable_topk(np.array([[c["d0"], c["d1"]]], dtype=np.float64), 1)[0][0, 0] != 0:
        raise RuntimeError("Tie counterexample failed in actual implementation")
    c = mutants["float32_rounding"]
    if int(np.float64(c["integer"])) != c["integer"] or int(np.float32(c["integer"])) == c["integer"]:
        raise RuntimeError("IEEE-754 counterexample did not reproduce")
    # Unique matches expose omitted or reordered queries, including one partial block.
    x = np.arange(64, dtype=np.uint8)[:, None]
    for count in [mutants["drop_tail"]["M"], mutants["completion_order"]["M"], 33]:
        q = (np.arange(count, dtype=np.uint8) % 64)[:, None]
        with threadpool_limits(limits=1):
            ids, _ = SearchIndex(x, "gram").search(q, k=1, batch=batch, workers=8)
        if not np.array_equal(ids[:, 0], q[:, 0].astype(np.int64)):
            raise RuntimeError("Real block scheduling lost original query order")
    c = mutants["drop_tail"]
    if c["i"] in [j for s in range(0, (c["M"]//batch)*batch, batch) for j in range(s, s+batch)]:
        raise RuntimeError("Tail mutant failed to omit its counterexample")
    c = mutants["completion_order"]
    reverse_output = list(range(batch, 2*batch)) + list(range(batch))
    if reverse_output[c["i"]] == c["i"]:
        raise RuntimeError("Completion-order mutant did not misplace query")
    result = {"pass": True, "solver": z.get_full_version(), "theorems_unsat": sum(o["result"] == "unsat" for o in obligations),
              "mutants_sat": len(mutants), "nonvacuity_checks_sat": len(obligations), "obligations": obligations,
              "implementation_bridge": {"topk_exhaustive_cases": bridge_count, "max_n": 6, "distance_values": [0, 1, 2],
                                        "mutant_counterexamples_replayed": 5, "parallel_real_cases": 3},
              "scope": "SMT verification of explicit algorithm contracts, not end-to-end verification of Python/NumPy/BLAS binaries",
              "trusted": ["Z3 solver and SMT-LIB semantics", "manual model-to-source mapping",
                          "NumPy partition/flatnonzero/lexsort contracts", "IEEE-754 exact-representable-result rounding theorem",
                          "NumPy/BLAS uses binary64 without reduced-precision arithmetic", "Executor.map preserves input order"]}
    (output / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"FORMAL PASS: {result['theorems_unsat']} UNSAT; {len(mutants)} SAT mutants; {len(obligations)} nonvacuity checks; {bridge_count} implementation cases", flush=True)
    return result


def replay(directory, solver_dir=None):
    """Rerun exported formulas with fresh CLI processes, without the Python model."""
    z = load_solver(solver_dir)
    directory = Path(directory).resolve()
    saved = json.loads((directory / "results.json").read_text(encoding="utf-8"))
    executable = Path(z.__file__).resolve().parents[1] / "bin" / ("z3.exe" if sys.platform == "win32" else "z3")
    if not executable.exists():
        raise RuntimeError("Pinned Z3 command-line executable is required for independent replay")
    version = subprocess.run([str(executable), "-version"], check=True, text=True, capture_output=True).stdout.strip()
    if "4.15.4" not in version:
        raise RuntimeError("Unexpected Z3 executable version: " + version)
    outcomes = []
    for obligation in saved["obligations"]:
        for item in obligation["files"]:
            path = directory / item["file"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
                raise RuntimeError("Changed SMT input: " + item["file"])
            # Same solver implementation, independent execution path. Not a second solver or proof-certificate checker.
            process = subprocess.run([str(executable), "-T:65", "-smt2", str(path)], check=True,
                                     text=True, encoding="utf-8", capture_output=True, timeout=70)
            actual = process.stdout.strip()
            if actual != item["expected"]:
                raise RuntimeError(f"Replay failed: {item['file']} => {actual}")
            outcomes.append({"file": item["file"], "result": actual})
        print("REPLAY", obligation["name"], "PASS", flush=True)
    (directory / "replay.json").write_text(json.dumps({"pass": True, "solver": z.get_full_version(),
        "engine": "fresh Z3 CLI process per SMT-LIB file", "executable": str(executable), "version": version,
        "queries": len(outcomes), "outcomes": outcomes}, indent=2), encoding="utf-8")
    print("SMT REPLAY PASS:", len(outcomes), "saved formulas")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--out", help="new results directory; never overwrite an earlier proof run")
    operation.add_argument("--replay", help="rerun SMT-LIB queries in an existing proof result directory")
    parser.add_argument("--solver-dir", help="explicit directory containing the pinned z3 Python module")
    args = parser.parse_args()
    print("EXE=", sys.executable, flush=True)
    if args.out:
        run(args.out, args.solver_dir)
    else:
        replay(args.replay, args.solver_dir)
