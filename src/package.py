"""Audit deliverables, write checksums, and create one self-contained submission ZIP."""
import hashlib
import json
from pathlib import Path
import zipfile

from pypdf import PdfReader

from audit import audit
from data import ROOT


def main():
    audit(ROOT / "results" / "reference")
    verification = json.loads((ROOT / "verification.json").read_text(encoding="utf-8"))
    assert verification["pass"] and all(test["pass"] for test in verification["tests"])
    source_hashes = json.loads((ROOT / "results" / "reference" / "source_hashes.json").read_text(encoding="utf-8"))
    for name, expected in source_hashes.items():
        assert hashlib.sha256((ROOT / "src" / name).read_bytes()).hexdigest() == expected, name
    proof_root = ROOT / "formal" / "results" / "reference"
    proof = json.loads((proof_root / "results.json").read_text(encoding="utf-8"))
    replay = json.loads((proof_root / "replay.json").read_text(encoding="utf-8"))
    proof_env = json.loads((proof_root / "env.json").read_text(encoding="utf-8"))
    assert proof["pass"] and proof["theorems_unsat"] == 26 and proof["mutants_sat"] == 5
    assert proof["nonvacuity_checks_sat"] == 31 and len(proof["obligations"]) == 31
    assert replay["pass"] and replay["queries"] == 62 and len(replay["outcomes"]) == 62
    outcomes = {r["file"]: r["result"] for r in replay["outcomes"]}
    for obligation in proof["obligations"]:
        assert obligation["preconditions"] == "sat"
        assert obligation["result"] == ("sat" if obligation["group"] == "negative" else "unsat")
        for item in obligation["files"]:
            assert hashlib.sha256((proof_root / item["file"]).read_bytes()).hexdigest() == item["sha256"]
            assert outcomes[item["file"]] == item["expected"]
    assert proof["implementation_bridge"]["topk_exhaustive_cases"] == 6015
    for name, expected in proof_env["source_sha256"].items():
        assert hashlib.sha256((ROOT / "src" / name).read_bytes()).hexdigest() == expected, name
    wheel = ROOT / "formal" / "wheels" / "z3_solver-4.15.4.0-py3-none-win_amd64.whl"
    assert hashlib.sha256(wheel.read_bytes()).hexdigest() == proof_env["wheel_sha256"]
    pdf = PdfReader(ROOT / "output" / "研究报告.pdf")
    text = "\n".join(page.extract_text() for page in pdf.pages)
    assert 10 <= len(pdf.pages) <= 11, len(pdf.pages)
    for title in ["负载与基线", "两层优化", "实验环境", "实验结果", "瓶颈分析", "正确性", "相关工作", "复现方法"]:
        assert title in text, title
    assert "�" not in text and len(text) > 7000
    assert "Z3" in text and "UNSAT" in text and "形式化" in text
    assert all(len(page.extract_text()) > 100 for page in pdf.pages)
    (ROOT / "delivery_check.json").write_text(json.dumps({"pass": True, "pdf_pages": len(pdf.pages),
        "pdf_text_characters": len(text), "core_sources_match_experiment": True,
        "formal_theorems_unsat": 26, "formal_negative_controls_sat": 5, "formal_cli_replay_queries": 62,
        "note": "PDF appearance is inspected separately via rendered page images"}, ensure_ascii=False, indent=2), encoding="utf-8")
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and not {"__pycache__", ".formal_deps"}.intersection(p.parts) and p.name != "SHA256SUMS.txt")
    checksums = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    manifest = ROOT / "SHA256SUMS.txt"
    manifest.write_text("\n".join(f"{sha}  {name}" for name, sha in checksums.items()) + "\n", encoding="utf-8")
    destination = ROOT.parent / "L8课程项目_图像检索优化.zip"
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files + [manifest]:
            z.write(p, (Path(ROOT.name) / p.relative_to(ROOT)).as_posix())
    with zipfile.ZipFile(destination) as z:
        assert z.testzip() is None
        for name, sha in checksums.items():
            assert hashlib.sha256(z.read(ROOT.name + "/" + name)).hexdigest() == sha
    print(f"PACKAGE PASS: {len(files) + 1} files; {len(pdf.pages)} PDF pages; all ZIP CRC and SHA-256 checks passed")
    print("FORMAL DELIVERY PASS: 26 UNSAT; 5 SAT mutants; 62 CLI replays; unchanged measured retrieval source")
    print("ZIP", destination, "BYTES", destination.stat().st_size)


if __name__ == "__main__":
    main()
