"""Test kebenaran fungsi evaluasi dan aturan data DALANG."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import f1_score

FIX = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(FIX))

from make_fixtures import length_bin  # noqa: E402

from dalang.evaluate import core as ev  # noqa: E402


@pytest.fixture(scope="module")
def tweets():
    return pd.read_csv(FIX / "tweets_fixture.csv")


# ---------------------------------------------------------------- metrik
def test_macro_f1_matches_sklearn():
    rng = np.random.default_rng(1)
    y = rng.choice(ev.STAGE1, 500)
    p = rng.choice(ev.STAGE1, 500)
    assert ev.macro_f1(y, p, ev.STAGE1) == pytest.approx(f1_score(y, p, average="macro"))


def test_perfect_prediction_gives_f1_one():
    y = ["human", "llm", "classic_bot"] * 10
    assert ev.macro_f1(y, y, ev.STAGE1) == 1.0


def test_bootstrap_ci_contains_point_estimate():
    rng = np.random.default_rng(2)
    y = rng.choice(ev.STAGE1, 400)
    p = np.where(rng.random(400) < 0.7, y, rng.choice(ev.STAGE1, 400))
    lo, hi = ev.bootstrap_ci(y, p, ev.STAGE1, n_boot=300)
    point = ev.macro_f1(y, p, ev.STAGE1)
    assert lo <= point <= hi
    assert 0 <= lo < hi <= 1


def test_ece_zero_when_confident_and_correct():
    probs = np.eye(3)[[0, 1, 2, 0, 1]]
    y = np.array([0, 1, 2, 0, 1])
    assert ev.ece(probs, y) == pytest.approx(0.0)


def test_ece_high_when_confident_and_wrong():
    probs = np.eye(3)[[0, 0, 0, 0]]
    y = np.array([1, 1, 1, 1])
    assert ev.ece(probs, y) == pytest.approx(1.0)


def test_mcnemar_identical_models_not_significant():
    c = np.array([1, 0, 1, 1, 0, 1])
    r = ev.mcnemar_exact(c, c)
    assert r["p_value"] == 1.0


def test_mcnemar_clearly_better_model_significant():
    a = np.ones(60, dtype=int)
    b = np.r_[np.zeros(30, dtype=int), np.ones(30, dtype=int)]
    assert ev.mcnemar_exact(a, b)["p_value"] < 0.001


# ---------------------------------------------------------------- aturan data
@pytest.mark.parametrize(
    "n,expected",
    [(1, "1-10"), (10, "1-10"), (11, "11-20"), (20, "11-20"), (21, "21-40"), (40, "21-40"), (41, ">40")],
)
def test_length_bin_boundaries(n, expected):
    assert length_bin(n) == expected


def test_length_bin_consistent_in_fixture(tweets):
    assert (tweets.n_words.map(length_bin) == tweets.length_bin).all()


def test_no_account_in_two_splits(tweets):
    real = tweets[tweets.split.isin(["train", "val", "test"])]
    assert (real.groupby("account_id").split.nunique() == 1).all()


def test_openset_model_absent_from_train_val(tweets):
    leak = tweets[(tweets.label_model == "unknown") & tweets.split.isin(["train", "val"])]
    assert leak.empty


def test_fixture_contains_no_real_identifiers(tweets):
    assert tweets.account_id.str.startswith("FAKE_").all()
    assert tweets.tweet_id.str.startswith("FAKE_").all()
    assert not tweets.text_clean.str.contains("@").any()


def test_llm_tweets_have_model_label(tweets):
    llm = tweets[tweets.label_stage1 == "llm"]
    assert llm.label_model.notna().all()


def test_non_llm_tweets_have_no_model_label(tweets):
    assert tweets[tweets.label_stage1 != "llm"].label_model.isna().all()


# ---------------------------------------------------------------- end-to-end
def test_pipeline_end_to_end(tmp_path):
    res = ev.evaluate(FIX / "predictions_fixture.csv", FIX / "annotations_fixture.csv", tmp_path)
    m = pd.read_csv(tmp_path / "metrics.csv")
    assert {"FAKE_run_A", "FAKE_run_B"} <= set(m.run_id)
    assert (m.ci_low <= m.macro_f1).all() and (m.macro_f1 <= m.ci_high).all()
    assert set(m[m.eval_set == "robust_D6"].perturbation_type) == {"truncate", "paraphrase", "typo", "slang"}
    assert 0 <= res["kappa_gold_D5"] <= 1
    for run in res["summary"].values():
        assert 0 <= run["auroc_openset"] <= 1
        assert 0 <= run["ece_stage1"] <= 1
    assert (tmp_path / "report.md").read_text().startswith("# Laporan evaluasi (DATA DUMMY")
