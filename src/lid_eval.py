"""OpenLID on FLORES-200*: data loading, prediction, prior-corrected decisions, per-class metrics, cluster bootstrap."""
import os

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
TOOLKIT = os.path.join(ROOT, "toolkit")
CACHE = os.path.join(ROOT, "cache")
FLORES_DIR = os.path.join(CACHE, "datasets", "flores200", "flores200_dataset")
MODEL_PATH = os.path.join(CACHE, "models", "laurievb-OpenLID-be5bd6c", "model.bin")
APPENDIX_TSV = os.path.join(PKG, "data", "paper_appendix_b.tsv")
INPUTS_JSON = os.path.join(PKG, "environment", "inputs.json")

# FLORES-200 languages that have no OpenLID class (paper Section 3.1.1).
EXCLUDED = ("aka_Latn", "arb_Latn", "min_Arab")
# The eight test sets with no NLLB class; Table 1's 193-language column leaves them out.
ARABIC_DIALECTS = ("acm_Arab", "acq_Arab", "aeb_Arab", "ajp_Arab", "apc_Arab", "ars_Arab", "ary_Arab", "arz_Arab")
CONFUSION_LOW = ARABIC_DIALECTS + ("yue_Hant",)
CONFUSION_HIGH = ("arb_Arab", "zho_Hant")
PRIOR_EXPONENT = 0.3
SPLIT_SIZES = {"dev": 997, "devtest": 1012}


def read_appendix(path=APPENDIX_TSV):
    with open(path, encoding="utf-8") as f:
        header = f.readline().rstrip("\n").split("\t")
        return {r[0]: dict(zip(header, r)) for r in (line.rstrip("\n").split("\t") for line in f if line.strip())}


def class_codes(appendix=None):
    return sorted(appendix or read_appendix())


def load_split(split, codes, flores_dir=FLORES_DIR):
    """Lines, true class index and FLORES sentence id, in code order then file order."""
    lines, labels, ids = [], [], []
    for ci, code in enumerate(codes):
        with open(os.path.join(flores_dir, split, f"{code}.{split}"), encoding="utf-8") as f:
            # split on "\n" only: str.splitlines would also break on U+2028 and U+0085 inside a sentence
            sents = f.read().rstrip("\n").split("\n")
        if len(sents) != SPLIT_SIZES[split]:
            raise ValueError(f"{code}.{split}: {len(sents)} lines, expected {SPLIT_SIZES[split]}")
        lines += sents
        labels += [ci] * len(sents)
        ids += range(len(sents))
    return lines, np.array(labels, dtype=np.int64), np.array(ids, dtype=np.int64)


def training_log_prior(codes, appendix=None):
    """log q_l up to a constant, with q_l proportional to n_l ** 0.3 (paper Section 3.3, appendix line counts)."""
    appendix = appendix or read_appendix()
    n = np.array([float(appendix[c]["train_lines"]) for c in codes])
    return PRIOR_EXPONENT * np.log(n)


def decide(logp, shift):
    return np.argmax(logp - np.asarray(shift)[None, :], axis=1)


def predict_logp(model, lines, codes, chunk=4000):
    """Full posterior over the classes for every line, as float32 log-probabilities."""
    index = {f"__label__{c}": i for i, c in enumerate(codes)}
    out = np.empty((len(lines), len(codes)), dtype=np.float32)
    for start in range(0, len(lines), chunk):
        labels, probs = model.predict(lines[start:start + chunk], k=-1)
        for j, (labs, ps) in enumerate(zip(labels, probs)):
            out[start + j, [index[x] for x in labs]] = np.log(np.maximum(ps, 1e-12))
    return out


def per_class(true, pred, n_classes):
    """Per-class F1 and false positive rate in percent, the unit of the paper's appendix."""
    tp = np.bincount(true[true == pred], minlength=n_classes).astype(float)
    n_pred = np.bincount(pred, minlength=n_classes).astype(float)
    n_true = np.bincount(true, minlength=n_classes).astype(float)
    fp, fn = n_pred - tp, n_true - tp
    denom = 2 * tp + fp + fn
    f1 = np.divide(2 * tp, denom, out=np.zeros(n_classes), where=denom > 0)
    neg = len(true) - n_true
    fpr = np.divide(100 * fp, neg, out=np.zeros(n_classes), where=neg > 0)
    recall = np.divide(tp, n_true, out=np.zeros(n_classes), where=n_true > 0)
    return {"f1": f1, "fpr": fpr, "recall": recall, "fp": fp, "tp": tp, "n_true": n_true}


def macro_sets(true, pred, codes):
    """Macro F1 and FPR for the 201-class set and two readings of the 193-class set."""
    c = len(codes)
    dial = np.array([x in ARABIC_DIALECTS for x in codes])
    full = per_class(true, pred, c)
    keep = ~dial[true]
    sub = per_class(true[keep], pred[keep], c)
    return {
        "f1_201": full["f1"].mean(), "fpr_201": full["fpr"].mean(),
        "f1_193_on_201_test": full["f1"][~dial].mean(), "fpr_193_on_201_test": full["fpr"][~dial].mean(),
        "f1_193_dialect_tests_removed": sub["f1"][~dial].mean(), "fpr_193_dialect_tests_removed": sub["fpr"][~dial].mean(),
    }


def id_tables(true, pred, ids, n_classes):
    """Per sentence id and class: true positives, predictions and true lines (the cluster bootstrap unit)."""
    n_ids = int(ids.max()) + 1
    tp, npred, ntrue = (np.zeros((n_ids, n_classes)) for _ in range(3))
    np.add.at(ntrue, (ids, true), 1)
    np.add.at(npred, (ids, pred), 1)
    hit = true == pred
    np.add.at(tp, (ids[hit], true[hit]), 1)
    return tp, npred, ntrue


def macro_f1_weighted(weights, tables, cls):
    tp, npred, ntrue = (weights @ t for t in tables)
    denom = 2 * tp + (npred - tp) + (ntrue - tp)
    f1 = np.divide(2 * tp, denom, out=np.zeros_like(denom), where=denom > 0)
    return f1[..., cls].mean(axis=-1)


def bootstrap_weights(n_ids, n_boot, seed, n_draw=None):
    rng = np.random.default_rng(seed)
    return rng.multinomial(n_draw or n_ids, np.full(n_ids, 1.0 / n_ids), size=n_boot).astype(float)


def outcome(delta, lo, hi, discordant, margin=0.005, max_half_width=0.0025, min_discordant=50):
    """Decision rule fixed in PROTOCOL.md (Analysis plan)."""
    if discordant < min_discordant or (hi - lo) / 2 > max_half_width:
        return "inconclusive"
    if lo > 0 and delta >= margin:
        return "improvement"
    if -margin < lo and hi < margin:
        return "tie"
    if hi < 0 and delta <= -margin:
        return "harm"
    return "inconclusive"
