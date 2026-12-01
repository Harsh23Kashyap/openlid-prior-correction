"""Clean rerun of the sealed extension into results/rerun/, in the same locked environment.

Usage: cd toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python -B <pkg>/scripts/rerun_extension.py
Bytecode is neither read nor written: -B, PYTHONDONTWRITEBYTECODE=1 and an empty PYTHONPYCACHEPREFIX,
so no __pycache__ from the first run is used. Unsealed driver; the sealed files are not edited.
"""
import json
import os
import sys
import tempfile

if not (sys.flags.dont_write_bytecode and os.environ.get("PYTHONPYCACHEPREFIX")):
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["PYTHONPYCACHEPREFIX"] = tempfile.mkdtemp(prefix="rerun-pycache-")
    os.execv(sys.executable, [sys.executable, "-B", os.path.abspath(__file__)])

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
sys.path.insert(0, HERE)
import lid_eval as le  # noqa: E402
import run_extension as rx  # noqa: E402

sys.path.insert(0, le.TOOLKIT)
from prt import integrity  # noqa: E402

OUT_REL = os.path.join("results", "rerun")


def main():
    problems = integrity.check_seal(le.PKG)
    if problems:
        sys.exit("refusing to start:\n" + "\n".join(map(str, problems)))
    with open(le.INPUTS_JSON) as f:
        if integrity.sha256_file(le.MODEL_PATH) != json.load(f)["model"]["sha256"]:
            sys.exit("model.bin sha256 differs from environment/inputs.json")
    out_dir = os.path.join(le.PKG, OUT_REL)
    os.makedirs(out_dir)
    progress = os.path.join(out_dir, "progress.jsonl")
    npz = os.path.join(out_dir, "predictions-devtest.npz")
    env = dict(rx.CLEAN_ENV, PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=os.environ["PYTHONPYCACHEPREFIX"])
    integrity.append_progress(progress, {"step": "predict", "state": "start"})
    rec = integrity.run_with_receipt(
        [sys.executable, "-B", os.path.join(le.PKG, "scripts", "predict.py"), "--split", "devtest", "--arms", "all", "--out", npz],
        os.path.join(out_dir, "receipt-predict.json.gz"), cwd=le.PKG, timeout=3600, env=env,
        inputs=(le.MODEL_PATH, le.APPENDIX_TSV))
    integrity.append_progress(progress, {"step": "predict", "state": "end", "returncode": rec["returncode"], "seconds": rec["seconds"]})
    if rec["returncode"] != 0:
        sys.exit(f"predict.py exited {rec['returncode']}; receipt kept in {OUT_REL}")
    result = rx.analyse(np.load(npz, allow_pickle=False))
    with integrity.open_new(os.path.join(out_dir, "metrics.json")) as f:
        json.dump(result, f, indent=1)
    integrity.append_progress(progress, {"step": "analysis", "state": "end", "outcome": result["primary"]["outcome"]})
    print(json.dumps(result["primary"], indent=1))


if __name__ == "__main__":
    main()
