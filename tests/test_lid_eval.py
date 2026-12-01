import json
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import lid_eval as le  # noqa: E402
import run_extension  # noqa: E402
from prt import integrity  # noqa: E402


def test_per_class_counts_and_fpr_in_percent():
    true = np.array([0, 0, 1, 1, 2, 2])
    pred = np.array([0, 1, 1, 1, 2, 0])
    pc = le.per_class(true, pred, 3)
    assert pc["f1"] == pytest.approx([2 * 1 / (2 + 1 + 1), 2 * 2 / (4 + 1), 2 * 1 / (2 + 1)])
    assert pc["fpr"] == pytest.approx([100 * 1 / 4, 100 * 1 / 4, 0.0])
    assert pc["recall"] == pytest.approx([0.5, 1.0, 0.5])


def test_macro_sets_two_readings_of_the_193_set():
    codes = ["acm_Arab", "arb_Arab", "eng_Latn"]
    true = np.array([0, 0, 1, 1, 2, 2])
    pred = np.array([1, 1, 1, 1, 2, 0])
    s = le.macro_sets(true, pred, codes)
    assert s["f1_193_on_201_test"] == pytest.approx((2 * 2 / (4 + 2) + 2 * 1 / (2 + 1)) / 2)
    assert s["f1_193_dialect_tests_removed"] == pytest.approx((1.0 + 2 * 1 / (2 + 1)) / 2)
    assert s["f1_201"] < s["f1_193_on_201_test"]


def test_decide_prior_shift_moves_a_close_call_to_the_rare_class():
    logp = np.log(np.array([[0.6, 0.4], [0.9, 0.1]]))
    assert list(le.decide(logp, np.zeros(2))) == [0, 0]
    shift = le.PRIOR_EXPONENT * np.log(np.array([1e6, 1e3]))
    assert list(le.decide(logp, shift)) == [1, 0]


def test_training_log_prior_follows_line_counts():
    appendix = {"a": {"train_lines": "100"}, "b": {"train_lines": "10000"}}
    lp = le.training_log_prior(["a", "b"], appendix)
    assert lp[1] - lp[0] == pytest.approx(0.3 * np.log(100))


def test_bootstrap_of_identical_arms_gives_zero_difference():
    rng = np.random.default_rng(1)
    true = np.repeat(np.arange(4), 30)
    ids = np.tile(np.arange(30), 4)
    pred = np.where(rng.random(len(true)) < 0.8, true, rng.integers(0, 4, len(true)))
    tables = le.id_tables(true, pred, ids, 4)
    w = le.bootstrap_weights(30, 50, seed=3)
    a = le.macro_f1_weighted(w, tables, np.arange(4))
    assert np.all(a - le.macro_f1_weighted(w, tables, np.arange(4)) == 0)
    full = le.macro_f1_weighted(np.ones(30), tables, np.arange(4))
    assert full == pytest.approx(le.per_class(true, pred, 4)["f1"].mean())


def test_outcome_rule():
    assert le.outcome(0.010, 0.006, 0.010, 400) == "improvement"
    assert le.outcome(0.001, -0.001, 0.003, 400) == "tie"
    assert le.outcome(-0.010, -0.012, -0.008, 400) == "harm"
    assert le.outcome(0.010, 0.006, 0.010, 10) == "inconclusive"
    assert le.outcome(0.010, 0.001, 0.019, 400) == "inconclusive"


def test_load_split_checks_line_counts(tmp_path):
    (tmp_path / "dev").mkdir()
    (tmp_path / "dev" / "xxx_Latn.dev").write_text("a\n" * 997, encoding="utf-8")
    (tmp_path / "dev" / "yyy_Latn.dev").write_text("b c\n" * 996, encoding="utf-8")
    lines, true, ids = le.load_split("dev", ["xxx_Latn"], flores_dir=str(tmp_path))
    assert len(lines) == 997 and ids[-1] == 996 and set(true) == {0}
    with pytest.raises(ValueError):
        le.load_split("dev", ["yyy_Latn"], flores_dir=str(tmp_path))


def _fake_package(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("protocol\n")
    integrity.seal(str(tmp_path), ["PROTOCOL.md"])
    return tmp_path


def test_preflight_refuses_without_seal(tmp_path):
    assert run_extension.preflight(str(tmp_path)) == ["no seal: results/freeze.json is missing"]


def test_preflight_refuses_changed_sealed_file(tmp_path):
    pkg = _fake_package(tmp_path)
    assert run_extension.preflight(str(pkg)) == []
    (pkg / "PROTOCOL.md").write_text("edited\n")
    assert run_extension.preflight(str(pkg)) == ["changed: PROTOCOL.md"]


def test_preflight_refuses_existing_results(tmp_path):
    pkg = _fake_package(tmp_path)
    (pkg / "results" / "extension").mkdir()
    assert any("never overwritten" in p for p in run_extension.preflight(str(pkg)))


def test_seal_is_write_once(tmp_path):
    pkg = _fake_package(tmp_path)
    with pytest.raises(FileExistsError):
        integrity.seal(str(pkg), ["PROTOCOL.md"])
    assert "PROTOCOL.md" in json.loads((pkg / "results" / "freeze.json").read_text())["files"]
