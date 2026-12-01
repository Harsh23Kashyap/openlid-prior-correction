"""Separately implemented validator for results/extension/.

Sources: the raw prediction archive, PROTOCOL.md and the paper's metric definition
(per-class F1 and false positive rate, macro-averaged over classes; FPR in percent,
as in Appendix B). Nothing from src/ or scripts/ is imported.

Run: environment/.venv/bin/python -B validate/validate_extension.py [--out PATH]
"""
import argparse
import gzip
import hashlib
import json
import os

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLORES = os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache", "datasets", "flores200", "flores200_dataset")
NPZ = "results/extension/predictions-devtest.npz"
METRICS = "results/extension/metrics.json"
APPENDIX = "data/paper_appendix_b.tsv"
FREEZE = "results/freeze.json"
RECEIPT = "results/extension/receipt-predict.json.gz"
INPUTS = "environment/inputs.json"

# Fixed in PROTOCOL.md (Methods, Analysis plan) and the paper (Table 1, Section 3.3).
EXPONENT = 0.3
N_BOOT = 2000
SEED = 20261201
N_IDS = 1012
N_CLASSES = 201
EXCLUDED = {"aka_Latn", "arb_Latn", "min_Arab"}
HALF_FLOOR, DISCORDANT_FLOOR, MARGIN, TARGET = 0.0025, 50, 0.005, 0.005
TABLE1_F1, TABLE1_FPR = 0.927, 0.033
TOL = 1e-9
# Monte Carlo tolerance for an independently drawn bootstrap with the same seed and size:
# about a third of the reported half-width (0.00035), far from the 0.005 decision margins.
CI_TOL = 1e-4
ARMS = ["control", "corrected", "corrected_half"] + [f"placebo_{s}" for s in range(5)]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_appendix(path):
    with open(path, encoding="utf-8") as f:
        header = f.readline().rstrip("\n").split("\t")
        rows = [dict(zip(header, line.rstrip("\n").split("\t"))) for line in f if line.strip()]
    return {r["code"]: r for r in rows}


def counts(true, pred, k):
    tp = np.bincount(true[pred == true], minlength=k).astype(np.int64)
    fp = np.bincount(pred, minlength=k).astype(np.int64) - tp
    fn = np.bincount(true, minlength=k).astype(np.int64) - tp
    tn = len(true) - tp - fp - fn
    return tp, fp, fn, tn


def class_metrics(tp, fp, fn, tn):
    d = 2 * tp + fp + fn
    f1 = np.divide(2.0 * tp, d, out=np.zeros(len(tp)), where=d > 0)
    recall = np.divide(1.0 * tp, tp + fn, out=np.zeros(len(tp)), where=(tp + fn) > 0)
    fpr = np.divide(100.0 * fp, fp + tn, out=np.zeros(len(tp)), where=(fp + tn) > 0)
    return f1, recall, fpr


def macro_sets(true, pred, k, keep193, dialect):
    f1, recall, fpr = class_metrics(*counts(true, pred, k))
    rows = ~dialect[true]
    f1b, _, fprb = class_metrics(*counts(true[rows], pred[rows], k))
    sets = {"f1_201": f1.mean(), "fpr_201": fpr.mean(),
            "f1_193_on_201_test": f1[keep193].mean(), "fpr_193_on_201_test": fpr[keep193].mean(),
            "f1_193_dialect_tests_removed": f1b[keep193].mean(), "fpr_193_dialect_tests_removed": fprb[keep193].mean()}
    return sets, f1, recall, fpr


def per_id(ids, cls, mask, k):
    flat = ids[mask].astype(np.int64) * k + cls[mask].astype(np.int64)
    return np.bincount(flat, minlength=N_IDS * k).reshape(N_IDS, k).astype(np.float64)


def bootstrap_macro(true, ids, preds, k):
    rng = np.random.default_rng(SEED)
    draws = rng.integers(0, N_IDS, size=(N_BOOT, N_IDS))
    weights = np.stack([np.bincount(d, minlength=N_IDS) for d in draws]).astype(np.float64)
    out = {}
    for name, pred in preds.items():
        hit = pred == true
        tp = weights @ per_id(ids, true, hit, k)
        fp = weights @ per_id(ids, pred, ~hit, k)
        fn = weights @ per_id(ids, true, ~hit, k)
        d = 2 * tp + fp + fn
        out[name] = np.divide(2 * tp, d, out=np.zeros_like(d), where=d > 0).mean(axis=1)
    return out


def decide(delta, lo, hi, discordant):
    if (hi - lo) / 2 > HALF_FLOOR or discordant < DISCORDANT_FLOOR:
        return "inconclusive"
    if lo > 0 and delta >= TARGET:
        return "improvement"
    if lo >= -MARGIN and hi <= MARGIN:
        return "tie"
    if hi < 0 and delta <= -TARGET:
        return "harm"
    return "inconclusive"


def top20_decision(top_idx, top_logp, logn, strength):
    score = top_logp.astype(np.float64) - strength * EXPONENT * logn[top_idx]
    best = score.argmax(axis=1)
    decision = top_idx[np.arange(len(top_idx)), best]
    # A class outside the stored top 20 has log p at most the 20th value and a shift at most the
    # smallest class's shift, so this bound proves the top-20 argmax equals the full argmax.
    bound = top_logp[:, -1].astype(np.float64) - strength * EXPONENT * logn.min()
    covered = score.max(axis=1) > bound
    for row in np.flatnonzero(~covered):
        outside = np.setdiff1d(np.arange(len(logn)), top_idx[row])
        tight = float(top_logp[row, -1]) - strength * EXPONENT * logn[outside].min()
        covered[row] = score[row].max() > tight
    return decision, covered


def check_all(data, metrics, appendix, with_bootstrap=True):
    checks = []
    recomputed = {}

    def add(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    codes = [str(c) for c in data["codes"]]
    k = len(codes)
    true, ids = data["true"].astype(np.int64), data["ids"].astype(np.int64)
    n = len(true)
    arrays_ok = all(len(data[a]) == n for a in ARMS + ["top_idx", "top_logp", "corrected_rank"])
    add("array lengths agree", arrays_ok, f"{n} rows in every array: {arrays_ok}")

    class_ok = k == N_CLASSES and len(set(codes)) == k and set(codes) == set(appendix) and not EXCLUDED & set(codes)
    add("class set", class_ok,
        f"{len(set(codes))} unique codes of {k}; equal to the {len(appendix)} Appendix B codes: {set(codes) == set(appendix)}; "
        f"excluded codes present: {sorted(EXCLUDED & set(codes))}")
    if not class_ok:
        return checks, recomputed

    in_range = bool(true.min() >= 0 and true.max() < k and ids.min() >= 0 and ids.max() < N_IDS)
    key = true * N_IDS + ids
    per_key = np.bincount(key, minlength=k * N_IDS) if in_range else np.array([])
    complete = in_range and n == k * N_IDS and len(per_key) == k * N_IDS and bool((per_key == 1).all())
    add("cohort membership", complete,
        f"{n} lines against {N_CLASSES} x {N_IDS} = {N_CLASSES * N_IDS}; each (class, sentence id) pair once: {complete}")
    add("row order", in_range and n == k * N_IDS and bool((key == np.arange(k * N_IDS)).all()),
        "rows sorted by class index, then sentence id")
    if not (arrays_ok and in_range):
        return checks, recomputed

    top_idx, top_logp = data["top_idx"].astype(np.int64), data["top_logp"]
    add("top-20 log-probabilities sorted", bool((np.diff(top_logp.astype(np.float64), axis=1) <= 0).all()),
        "each row in descending order")
    add("control is the raw argmax", bool((data["control"] == top_idx[:, 0]).all()),
        f"{int((data['control'] != top_idx[:, 0]).sum())} of {n} lines differ from the top-ranked label")

    n_lines = np.array([float(appendix[c]["train_lines"]) for c in codes])
    logn = np.log(n_lines)
    for arm, strength in (("corrected", 1.0), ("corrected_half", 0.5)):
        decision, covered = top20_decision(top_idx, top_logp, logn, strength)
        mism = int((decision != data[arm]).sum())
        recomputed[f"{arm}_lines_not_provable_from_top20"] = int((~covered).sum())
        add(f"{arm} decisions from top-20 scores and Appendix B counts", mism == 0,
            f"{mism} of {n} lines differ from argmax(log p minus {strength * EXPONENT:g} log n_l) over the stored top 20; "
            f"lines where the stored top 20 cannot rule out a class outside them: {int((~covered).sum())}")

    pos = np.where(top_idx == data["corrected"].astype(np.int64)[:, None])
    rank = np.full(n, -1)
    rank[pos[0]] = pos[1]
    stored_rank = metrics["secondary"]["corrected_label_rank_in_control_order"]
    rank_ok = bool((rank == data["corrected_rank"].astype(np.int64)).all()) and int(rank.max()) == stored_rank["max"] \
        and int((rank >= 19).sum()) == stored_rank["lines_at_rank_19_or_deeper"] and rank.min() >= 0
    add("corrected label rank", rank_ok, f"max rank {int(rank.max())} (stored {stored_rank['max']}); "
        f"{int((rank >= 19).sum())} lines at rank 19 or deeper (stored {stored_rank['lines_at_rank_19_or_deeper']})")

    add("run sizes", metrics["lines"] == n and metrics["classes"] == k and metrics["sentence_ids"] == N_IDS
        and metrics["n_boot"] == N_BOOT and metrics["seed"] == SEED,
        f"lines {metrics['lines']}, classes {metrics['classes']}, ids {metrics['sentence_ids']}, "
        f"n_boot {metrics['n_boot']}, seed {metrics['seed']}")

    dialect = np.array([appendix[c].get("f1_nllb", "") in ("", "-") for c in codes])
    dialect_codes = [c for c, d in zip(codes, dialect) if d]
    add("8 Arabic dialect classes from Appendix B", len(dialect_codes) == 8 and all(c.endswith("_Arab") and c != "arb_Arab" for c in dialect_codes),
        f"rows without NLLB values: {dialect_codes}")
    keep193 = ~dialect

    per_arm = {}
    sets_ok, worst = True, 0.0
    for arm in ARMS:
        sets, f1, recall, fpr = macro_sets(true, data[arm].astype(np.int64), k, keep193, dialect)
        per_arm[arm] = (f1, recall, fpr)
        stored = metrics["secondary"]["macro_sets"][arm]
        for name, value in sets.items():
            worst = max(worst, abs(value - stored[name]))
            sets_ok &= abs(value - stored[name]) <= TOL
        recomputed[f"{arm}_f1_201"] = sets["f1_201"]
    add("macro F1 and FPR, 8 arms x 6 class sets", sets_ok, f"largest absolute difference from metrics.json {worst:.3g}")

    pc_worst, pc_ok = 0.0, True
    for i, c in enumerate(codes):
        for arm in ("control", "corrected"):
            for j, name in enumerate(("f1", "recall", "fpr")):
                diff = abs(per_arm[arm][j][i] - metrics["per_class"][c][arm][name])
                pc_worst = max(pc_worst, diff)
                pc_ok &= diff <= TOL
    add("per-class F1, recall, FPR", pc_ok and len(metrics["per_class"]) == k,
        f"201 classes x 2 arms x 3 measures; largest absolute difference {pc_worst:.3g}")

    delta = per_arm["corrected"][0].mean() - per_arm["control"][0].mean()
    recomputed["primary_endpoint"] = delta
    prim = metrics["primary"]
    add("primary endpoint Delta macro F1", abs(delta - prim["delta_macro_f1_201"]) <= TOL,
        f"recomputed {delta:.9f}, stored {prim['delta_macro_f1_201']:.9f}")

    ctrl_ok, corr_ok = data["control"] == data["true"], data["corrected"] == data["true"]
    discordant = int((ctrl_ok != corr_ok).sum())
    control_only, corrected_only = int((ctrl_ok & ~corr_ok).sum()), int((corr_ok & ~ctrl_ok).sum())
    recomputed.update(discordant_lines=discordant, control_only_correct=control_only, corrected_only_correct=corrected_only)
    add("discordant line counts", (discordant, control_only, corrected_only) ==
        (prim["discordant_lines"], prim["control_only_correct"], prim["corrected_only_correct"]),
        f"recomputed {discordant} = {control_only} control only + {corrected_only} corrected only; stored "
        f"{prim['discordant_lines']} = {prim['control_only_correct']} + {prim['corrected_only_correct']}")

    sec = metrics["secondary"]
    deltas = {"half_correction": per_arm["corrected_half"][0].mean() - per_arm["control"][0].mean()}
    deltas.update({f"placebo_{s}": per_arm[f"placebo_{s}"][0].mean() - per_arm["control"][0].mean() for s in range(5)})
    stored_deltas = {"half_correction": sec["half_correction"]["delta_macro_f1_201"]}
    stored_deltas.update({f"placebo_{s}": sec["placebo"][f"placebo_{s}"]["delta_macro_f1_201"] for s in range(5)})
    worst_d = max(abs(deltas[a] - stored_deltas[a]) for a in deltas)
    add("secondary Delta values (half correction, 5 placebos)", worst_d <= TOL, f"largest absolute difference {worst_d:.3g}")

    low = np.array([d or c == "yue_Hant" for c, d in zip(codes, dialect)])
    hub = np.array([c in ("arb_Arab", "zho_Hant") for c in codes])
    mech = metrics["mechanism"]
    mech_ok, notes = True, []
    for arm in ("control", "corrected"):
        f1, recall, _ = per_arm[arm]
        pred = data[arm].astype(np.int64)
        fp_hub = int(sum(((pred == i) & (true != i)).sum() for i in np.flatnonzero(hub)))
        r_low = recall[low].mean()
        other = f1[~low & ~hub].mean()
        mech_ok &= abs(r_low - mech["mean_recall_low_count_confusion_classes"][arm]) <= TOL
        mech_ok &= fp_hub == mech["false_positives_into_arb_Arab_and_zho_Hant"][arm]
        mech_ok &= abs(other - mech["mean_f1_other_192_classes"][arm]) <= TOL
        notes.append(f"{arm}: recall over {int(low.sum())} low-count classes {r_low:.6f}, false positives into arb_Arab and zho_Hant {fp_hub}, "
                     f"mean F1 over {int((~low & ~hub).sum())} other classes {other:.6f}")
    add("mechanism measures", mech_ok, "; ".join(notes) + " (the stored key says 192; AMENDMENT-1.md records it as 190)")

    fid = metrics["fidelity"]
    ctrl_f1 = per_arm["control"][0]
    app_f1 = np.array([float(appendix[c]["f1_ours"]) for c in codes])
    mad = float(np.abs(ctrl_f1 - app_f1).mean())
    fid_ok = abs(abs(ctrl_f1.mean() - TABLE1_F1) - fid["abs_diff_vs_table1"]["f1_201"]) <= TOL \
        and abs(abs(per_arm["control"][2].mean() - TABLE1_FPR) - fid["abs_diff_vs_table1"]["fpr_201"]) <= TOL \
        and abs(mad - fid["mean_abs_per_class_f1_diff_vs_appendix_b"]) <= TOL
    add("devtest replay against Table 1 and Appendix B", fid_ok,
        f"control F1 {ctrl_f1.mean():.4f} against 0.927, FPR {per_arm['control'][2].mean():.4f} against 0.033, "
        f"mean absolute per-class F1 difference {mad:.6f}")

    if with_bootstrap:
        boot = bootstrap_macro(true, ids, {a: data[a].astype(np.int64) for a in ARMS}, k)
        ci_worst, ci_ok, exact = 0.0, True, True
        cis = {}
        for arm, stored in [("corrected", prim["ci95"]), ("corrected_half", sec["half_correction"]["ci95"])] + \
                [(f"placebo_{s}", sec["placebo"][f"placebo_{s}"]["ci95"]) for s in range(5)]:
            lo, hi = np.percentile(boot[arm] - boot["control"], [2.5, 97.5])
            cis[arm] = [float(lo), float(hi)]
            diff = max(abs(lo - stored[0]), abs(hi - stored[1]))
            ci_worst = max(ci_worst, diff)
            ci_ok &= diff <= CI_TOL
            exact &= diff <= TOL
        recomputed["ci95_independent_bootstrap"] = cis["corrected"]
        add("bootstrap intervals (independent draw, same seed and size)", ci_ok,
            f"primary [{cis['corrected'][0]:.5f}, {cis['corrected'][1]:.5f}] against stored [{prim['ci95'][0]:.5f}, {prim['ci95'][1]:.5f}]; "
            f"largest endpoint difference over 7 intervals {ci_worst:.2g} (tolerance {CI_TOL:g}); identical to 1e-9: {exact}")
        lo, hi = cis["corrected"]
    else:
        lo, hi = prim["ci95"]
    out = decide(delta, lo, hi, discordant)
    recomputed["outcome"] = out
    add("decision rule", out == prim["outcome"],
        f"Delta {delta:.5f}, interval [{lo:.5f}, {hi:.5f}], half-width {(hi - lo) / 2:.5f}, {discordant} discordant: "
        f"{out} (stored {prim['outcome']})")
    return checks, recomputed


def file_checks():
    checks = []
    freeze = json.load(open(os.path.join(PKG, FREEZE)))["files"]
    for rel in ("PROTOCOL.md", APPENDIX):
        h = sha256(os.path.join(PKG, rel))
        checks.append({"name": f"sealed hash of {rel}", "ok": h == freeze[rel], "detail": f"sha256 {h[:12]} against freeze.json {freeze[rel][:12]}"})
    receipt = json.load(gzip.open(os.path.join(PKG, RECEIPT)))
    model_sha = json.load(open(os.path.join(PKG, INPUTS)))["model"]["sha256"]
    seen = {os.path.basename(p): h for p, h in receipt["input_sha256"].items()}
    ok = seen.get("model.bin") == model_sha and seen.get("paper_appendix_b.tsv") == freeze[APPENDIX] and receipt["returncode"] == 0
    checks.append({"name": "prediction receipt hashes", "ok": ok,
                   "detail": f"model.bin and paper_appendix_b.tsv hashes in the receipt equal inputs.json and freeze.json: {ok}; return code {receipt['returncode']}"})
    sizes = {}
    for split, ext in (("devtest", "devtest"), ("dev", "dev")):
        lens = set()
        for code in json.load(open(os.path.join(PKG, METRICS)))["per_class"]:
            with open(os.path.join(FLORES, split, f"{code}.{ext}"), "rb") as f:
                lens.add(f.read().rstrip(b"\n").count(b"\n") + 1)
        sizes[split] = sorted(lens)
    checks.append({"name": "split", "ok": sizes["devtest"] == [N_IDS] and N_IDS not in sizes["dev"],
                   "detail": f"FLORES-200 line counts over the 201 classes: devtest {sizes['devtest']}, dev {sizes['dev']}; "
                             f"the archive's {N_IDS} ids match devtest only"})
    return checks


def corruptions(data, metrics):
    rng = np.random.default_rng(7)
    cases = []

    def case(name, d=None, m=None):
        cases.append((name, d if d is not None else data, m if m is not None else metrics))

    d = dict(data)
    d["corrected"] = np.roll(data["corrected"], 1)
    case("reorder: corrected column shifted one row against the others", d)
    perm = rng.permutation(len(data["true"]))
    case("reorder: all rows shuffled together", {k: (v[perm] if k != "codes" else v) for k, v in data.items()})
    m = json.loads(json.dumps(metrics))
    m["primary"]["delta_macro_f1_201"] += 0.0005
    case("score change: stored primary Delta raised by 0.0005", m=m)
    m = json.loads(json.dumps(metrics))
    m["per_class"]["yue_Hant"]["corrected"]["f1"] += 0.01
    case("score change: one stored per-class F1 raised by 0.01", m=m)
    row = int(np.flatnonzero(data["control"] != data["corrected"])[0])
    d = dict(data)
    d["top_logp"] = data["top_logp"].copy()
    d["top_logp"][row, 0] += 5.0
    case("score change: one line's top log-probability raised by 5", d)
    keep = data["ids"] != 17
    case("membership change: all 201 lines of sentence id 17 dropped", {k: (v[keep] if k != "codes" else v) for k, v in data.items()})
    d = dict(data)
    d["ids"] = data["ids"].copy()
    d["ids"][5] = 6
    case("membership change: one line's sentence id replaced by a neighbour's", d)
    d = dict(data)
    d["codes"] = data["codes"].copy()
    d["codes"][list(data["codes"]).index("zul_Latn")] = "aka_Latn"
    case("membership change: one class replaced by the excluded aka_Latn", d)
    row = int(np.flatnonzero(data["control"] == data["true"])[0])
    d = dict(data)
    d["true"] = data["true"].copy()
    d["true"][row] = (int(data["true"][row]) + 1) % N_CLASSES
    case("label flip: one true label", d)
    d = dict(data)
    d["control"] = data["control"].copy()
    d["control"][row] = (int(data["control"][row]) + 1) % N_CLASSES
    case("label flip: one control decision", d)
    d = dict(data)
    d["corrected"] = data["corrected"].copy()
    d["corrected"][row] = (int(data["corrected"][row]) + 1) % N_CLASSES
    case("label flip: one corrected decision", d)
    return cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(PKG, "results", "extension-validation.json"))
    args = ap.parse_args()
    with np.load(os.path.join(PKG, NPZ), allow_pickle=False) as z:
        data = {k: z[k] for k in z.files}
    metrics = json.load(open(os.path.join(PKG, METRICS)))
    appendix = load_appendix(os.path.join(PKG, APPENDIX))

    checks = file_checks()
    content, recomputed = check_all(data, metrics, appendix)
    checks += content
    tests = []
    for name, d, m in corruptions(data, metrics):
        found, _ = check_all(d, m, appendix, with_bootstrap=False)
        failed = [c["name"] for c in found if not c["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed})
    record = {
        "validator": "validate/validate_extension.py",
        "label": "separately implemented local validation",
        "inputs": {rel: sha256(os.path.join(PKG, rel)) for rel in (NPZ, METRICS, APPENDIX, "PROTOCOL.md", FREEZE, RECEIPT)},
        "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
        "checks": checks,
        "corruption_tests": tests,
        "corruption_note": "corrupted copies are checked in memory with every content check except the bootstrap",
        "recomputed": recomputed,
        "not_checked": ["fastText predictions themselves (PROTOCOL.md, Validation scope)",
                        "placebo decisions against scores: the permutations are not stored, so only their metrics are recomputed",
                        f"{recomputed.get('corrected_lines_not_provable_from_top20')} of {len(data['true'])} corrected decisions: "
                        "a class outside the stored top 20 cannot be ruled out from stored values alone; the decision equals "
                        "the top-20 argmax"],
    }
    with open(args.out, "x", encoding="utf-8") as f:
        json.dump(record, f, indent=1)
    print(f"passed {record['passed']}: {sum(c['ok'] for c in checks)} of {len(checks)} checks, "
          f"{sum(t['rejected'] for t in tests)} of {len(tests)} corruptions rejected -> {args.out}")


if __name__ == "__main__":
    main()
