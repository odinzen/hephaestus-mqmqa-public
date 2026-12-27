"""Score predictions.json against the sealed FactSage values, once (PROTOCOL.md).

    python validation/chi_weight/compare.py SEALED_DIR
    python validation/chi_weight/compare.py --selftest

The sealed file's SHA-256 must equal the committed one (SEALED_HASHES.txt), and the script will
not run over an existing comparison. Every quantity of every target gets one row: the published
value and its print precision h, the rounding effect r, the predictions at both weights under
both readings of MQM Part IV Eq. 37, the gap, whether the weight is resolvable there
(gap > 2 (h + r)), and its class. The engine as shipped is listed beside them, not scored.
Writes comparison.json and comparison.md. The sealed file's digitization_check field (which holds
published numbers used to calibrate figure axes) is never read.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COND = {t["id"]: t for t in json.loads((HERE / "conditions.json").read_text())["targets"]}


MIN_DRAWS = 30      # of the 40 perturbed runs (20 draws at each weight)


def half_digit(s):
    """Half a unit of the last printed digit; an integer printed without a point counts in ones."""
    s = s.strip()
    if "." not in s:
        return 0.5
    mant = s.lower().split("e")[0]
    exp = int(s.lower().split("e")[1]) if "e" in s.lower() else 0
    return 0.5 * 10.0 ** (exp - len(mant.split(".")[1]))


def published_quantities(entry):
    """[(quantity, value, h)] of one sealed entry, by the schema the sealing script wrote."""
    tid = entry["id"]
    if entry.get("digitized"):
        return [("T_K", float(entry["T_K"]), float(entry["read_uncertainty_K"]))]
    out = []
    if "T_K" in entry:
        out.append(("T_K", float(entry["T_K"]), half_digit(entry["T_K"])))
    comp = entry.get("composition")
    if isinstance(comp, list):
        for name, v in zip(("x_NaF", "x_Na2O", "x_SiO2"), comp):
            out.append((name, float(v), half_digit(v)))
    elif comp is not None:
        out.append(("x", float(comp), half_digit(comp)))
    if "value" in entry:
        key = "dH_kJ" if entry.get("unit") == "kJ/mol" else "p_Pa"
        out.append((key, float(entry["value"]), half_digit(entry["value"])))
    if not out:
        raise ValueError(f"{tid}: no value found in the sealed entry")
    return out


def predicted(results, tid, backend, w, q, k=0):
    try:
        rec = results[tid][backend][str(w)][str(k)]
    except KeyError:
        return None
    v = rec.get(q)
    return None if v is None or "error" in rec else float(v)


def rounding_effect(results, tid, q):
    worst, n_ok, n_bad = 0.0, 0, 0
    for w in (0.5, 1.0):
        base = predicted(results, tid, "paper", w, q)
        runs = results.get(tid, {}).get("paper", {}).get(str(w), {})
        for k, rec in runs.items():
            if k == "0":
                continue
            v = predicted(results, tid, "paper", w, q, int(k))
            if v is None or base is None:
                n_bad += 1
                continue
            n_ok += 1
            worst = max(worst, abs(v - base))
    return (worst if n_ok else math.nan), n_ok, n_bad


def classify(pub, p05, p10, h, r):
    if p05 is None or p10 is None:
        return "not computed", math.nan
    gap = abs(p05 - p10)
    tol = h + r
    if not gap > 2 * tol:
        agree = abs(p05 - pub) <= tol or abs(p10 - pub) <= tol
        return ("non-discriminating, agrees" if agree else "non-discriminating, disagrees"), gap
    if abs(p05 - pub) <= tol:
        return "0.5", gap
    if abs(p10 - pub) <= tol:
        return "1.0", gap
    return "neither (nearer " + ("0.5" if abs(p05 - pub) < abs(p10 - pub) else "1.0") + ")", gap


def score(sealed, pred):
    results = pred["results"]
    rows = []
    for entry in sealed["entries"]:
        tid = entry["id"]
        interior = COND[tid]["reciprocal_interior"]
        for q, pub, h in published_quantities(entry):
            r, n_ok, n_bad = rounding_effect(results, tid, q)
            row = {"id": tid, "quantity": q, "interior": interior, "published": pub, "h": h,
                   "r": r, "draws_ok": n_ok, "draws_failed": n_bad}
            for tag, backend in (("printed", "paper"), ("half", "paper_half"), ("engine", "engine")):
                for w in (0.5, 1.0):
                    row[f"{tag}_{w}"] = predicted(results, tid, backend, w, q)
            if row["printed_0.5"] is None and tid in pred.get("not_computed", {}):
                row["class_printed"] = "not computed (" + (COND[tid].get("note") or "gas data not printed") + ")"
                rows.append(row)
                continue
            if n_ok < MIN_DRAWS and row["printed_0.5"] is not None:
                row["class_printed"] = f"not scored (rounding estimate incomplete, {n_ok} draws)"
                rows.append(row)
                continue
            rr = 0.0 if math.isnan(r) else r
            row["class_printed"], row["gap_printed"] = classify(pub, row["printed_0.5"], row["printed_1.0"], h, rr)
            if row["half_0.5"] is not None:
                row["class_half"], row["gap_half"] = classify(pub, row["half_0.5"], row["half_1.0"], h, rr)
            for tag in ("printed", "half", "engine"):
                for w in (0.5, 1.0):
                    v = row[f"{tag}_{w}"]
                    row[f"d_{tag}_{w}"] = None if v is None else v - pub
            rows.append(row)
    return rows


def summary(rows):
    out = {}
    for reading in ("printed", "half"):
        c = {}
        for row in rows:
            k = row.get(f"class_{reading}")
            if k is None:
                continue
            c[k] = c.get(k, 0) + 1
        out[reading] = c
    return out


def markdown(rows, summ):
    f = lambda v, n=2: "" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.{n}f}"
    lines = ["| id | qty | interior | published | h | r | 0.5 | 1.0 | gap | class | half 0.5 | half 1.0 | class (half) | engine 0.5 | engine 1.0 |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        n = 4 if r["quantity"].startswith("x") else 2
        lines.append(" | ".join(["", r["id"], r["quantity"], "yes" if r["interior"] else "no",
                                 f(r["published"], n), f(r["h"], 5 if n == 4 else 2), f(r["r"], 5 if n == 4 else 2),
                                 f(r.get("printed_0.5"), n), f(r.get("printed_1.0"), n), f(r.get("gap_printed"), n),
                                 r.get("class_printed", ""), f(r.get("half_0.5"), n), f(r.get("half_1.0"), n),
                                 r.get("class_half", ""), f(r.get("engine_0.5"), n), f(r.get("engine_1.0"), n), ""]).strip())
    lines += ["", "Counts by class:", "", "```", json.dumps(summ, indent=1), "```"]
    return "\n".join(lines) + "\n"


def run(sealed_dir, out_dir=HERE, pred_path=HERE / "predictions.json", hashes=HERE / "SEALED_HASHES.txt"):
    out_json = Path(out_dir) / "comparison.json"
    if out_json.exists():
        raise SystemExit(f"{out_json} exists: the comparison runs once")
    path = Path(sealed_dir) / "factsage_published.json"
    want = Path(hashes).read_text().split()[0]
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != want:
        raise SystemExit(f"sealed file hash {got} is not the committed {want}")
    sealed = json.loads(path.read_text())
    sealed = {k: v for k, v in sealed.items() if k != "digitization_check"}
    rows = score(sealed, json.loads(Path(pred_path).read_text()))
    summ = summary(rows)
    out_json.write_text(json.dumps({"sealed_sha256": got, "summary": summ, "rows": rows}, indent=1))
    (Path(out_dir) / "comparison.md").write_text(markdown(rows, summ))
    return rows, summ


def selftest():
    """Invented sealed files from the predictions themselves: published = the 0.5 prediction must
    class 0.5 wherever the gap resolves, = the 1.0 prediction must class 1.0, far off must class
    neither, and a tampered file or a second run must be refused."""
    import tempfile
    pred = json.loads((HERE / "predictions.json").read_text())
    res = pred["results"]

    def invent(pick):
        entries = []
        for tid in sorted(COND):
            if tid not in res or "0" not in res[tid].get("paper", {}).get("0.5", {}):
                continue
            rec = res[tid]["paper"]["0.5"]["0"]
            if "error" in rec:
                continue
            e = {"id": tid, "digitized": COND[tid]["digitized"], "source": "invented"}
            v = lambda q: pick(tid, q)
            if COND[tid]["digitized"]:
                e.update(T_K=v("T_K"), read_uncertainty_K=2.0, x_section=0.5)
            elif "dH_kJ" in rec:
                e.update(value=f"{v('dH_kJ'):.2f}", unit="kJ/mol")
            else:
                e["T_K"] = f"{v('T_K'):.1f}"
                if "x_NaF" in rec:
                    e["composition"] = [f"{v(q):.4f}" for q in ("x_NaF", "x_Na2O", "x_SiO2")]
                elif "x" in rec:
                    e["composition"] = f"{v('x'):.4f}"
            entries.append(e)
        return {"entries": entries, "digitization_check": "must not be read"}
    ok = True
    for name, pick, want in (
            ("at 0.5", lambda t, q: predicted(res, t, "paper", 0.5, q), "0.5"),
            ("at 1.0", lambda t, q: predicted(res, t, "paper", 1.0, q), "1.0"),
            ("far off", lambda t, q: predicted(res, t, "paper", 0.5, q) + (500.0 if q in ("T_K", "dH_kJ") else 0.3),
             "neither")):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "factsage_published.json").write_text(json.dumps(invent(pick)))
            h = d / "hashes.txt"
            h.write_text(hashlib.sha256((d / "factsage_published.json").read_bytes()).hexdigest() + "  x\n")
            rows, _ = run(d, d, hashes=h)
            resolving = [r for r in rows if str(r.get("class_printed", "")).split(" ")[0] in ("0.5", "1.0", "neither")]
            bad = [r["id"] + ":" + r["quantity"] for r in resolving if not r["class_printed"].startswith(want)]
            print(f"selftest {name}: {len(resolving)} resolving rows, {len(bad)} misclassed {bad[:5]}")
            ok &= not bad and bool(resolving)
            try:
                run(d, d, hashes=h)
                print("selftest: a second run was not refused")
                ok = False
            except SystemExit:
                pass
            (d / "comparison.json").unlink()
            (d / "factsage_published.json").write_text(json.dumps(invent(pick)) + " ")
            try:
                run(d, d, hashes=h)
                print("selftest: a tampered file was not refused")
                ok = False
            except SystemExit:
                pass
    print("selftest", "passed" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    rows, summ = run(sys.argv[1])
    print(json.dumps(summ, indent=1))
