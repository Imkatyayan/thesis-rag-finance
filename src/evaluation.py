"""Automated financial claim extraction, FFS scoring, and Wilcoxon statistical testing."""

import re
from typing import Any, Dict, List, Optional
import numpy as np
from scipy import stats


_NON_VALUE_SUFFIX = (
    r"(?!(?:\d|\.\d))(?!\s*[-]?\s*(?:year|years|yr|yrs|month|months|week|weeks|day|days|"
    r"paragraph|companies|stocks|index|midcap|smallcap|largecap)\b)"
)

METRIC_PATTERNS: Dict[str, List[str]] = {
    "ttm_revenue_cr": [
        rf"\b(?:ttm\s+)?(?:revenue|sales|turnover)(?:\s+from\s+operations)?\b[^\d\-+\n]{{1,35}}([-+]?\d+(?:\.\d+)?){_NON_VALUE_SUFFIX}",
    ],
    "ttm_net_profit_cr": [
        rf"\b(?:ttm\s+)?(?:net\s+profit|net\s+loss|profit\s+after\s+tax|pat)\b[^\d\-+\n]{{1,35}}([-+]?\d+(?:\.\d+)?){_NON_VALUE_SUFFIX}",
    ],
    "debt_to_equity": [
        rf"\b(?:debt[\-\s]+to[\-\s]+equity|d/e(?:\s+ratio)?)\b[^\d\-+\n]{{1,35}}([-+]?\d+(?:\.\d+)?){_NON_VALUE_SUFFIX}",
    ],
    "promoter_holding_pct": [
        rf"\b(?:promoter\s+(?:holding|shareholding|stake|ownership|group(?:\s+holding)?))\b[^\d\-+\n]{{1,35}}([-+]?\d+(?:\.\d+)?){_NON_VALUE_SUFFIX}",
    ],
    "nav": [
        rf"\b(?:nav|net\s+asset\s+value)\b[^\d\-+\n]{{1,25}}([-+]?\d+(?:\.\d+)?){_NON_VALUE_SUFFIX}",
        rf"\b(?:nav|net\s+asset\s+value)\b[^\n]{{1,140}}?(?:(?:stands\s+at|stood\s+at|valued\s+at|currently|is|of)\s+)?(?:inr|rs\.?|₹)\s*([-+]?\d+(?:\.\d+)?){_NON_VALUE_SUFFIX}",
    ],
    "expense_ratio": [
        rf"\b(?:total\s+expense\s+ratio|expense\s+ratio|ter)\b[^\d\-+\n]{{1,25}}([-+]?\d+(?:\.\d+)?){_NON_VALUE_SUFFIX}",
    ],
    "cagr_1yr": [
        r"\b(?:1[\-\s]*year|1[\-\s]*yr)s?\b[^\d\-+\n]{1,45}([-+]?\d+(?:\.\d+)?)\s*%",
    ],
    "cagr_3yr": [
        r"\b(?:3[\-\s]*year|3[\-\s]*yr)s?\b[^\d\-+\n]{1,45}([-+]?\d+(?:\.\d+)?)\s*%",
    ],
}


def strip_date_tokens(text: str) -> str:
    """Removes fiscal-year, calendar-year, and date labels so dates are not extracted as financial values."""
    cleaned = text.replace(",", "").replace("**", "")
    cleaned = re.sub(r"\b20\d{2}-\d{2}-\d{2}\b", " ", cleaned)
    cleaned = re.sub(r"\bFY\s*20?\d{2}(?:-\d{2})?\b", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(
        r"\b(?:\d{1,2}\s+)?(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*(?:\s+\d{1,2})?\s+20\d{2}\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\b(in|since|from|of|for|before|after|until|till|during)\s+20\d{2}\b",
        r"\1 ",
        cleaned,
        flags=re.IGNORECASE,
    )
    return cleaned


def extract_metric_value(metric_name: str, text: str) -> Optional[float]:
    """Extracts the first numeric claim matching a target financial metric."""
    cleaned = strip_date_tokens(text)
    abstention_markers = ("not available", "unavailable", "n/a", "not disclosed", "not applicable", "cannot provide")
    for pattern in METRIC_PATTERNS.get(metric_name, []):
        for match in re.finditer(pattern, cleaned, re.IGNORECASE):
            gap = cleaned[match.start():match.start(1)].lower()
            if any(marker in gap for marker in abstention_markers):
                continue
            gap_no_abbrev = re.sub(r"\b(?:rs|approx|no|vs|est|ltd|corp|inc)\.\s*", " ", gap)
            if ". " in gap_no_abbrev:
                continue
            try:
                val = float(match.group(1))
                # Handle negative wording like "net loss of INR 2,197" when sign wasn't written
                if metric_name == "ttm_net_profit_cr" and val > 0:
                    prefix = cleaned[max(0, match.start() - 5):match.start() + 25].lower()
                    if "loss" in prefix:
                        val = -val
                return val
            except ValueError:
                continue
    return None


def classify_claim_error(
    gt_val: Optional[float],
    extracted_val: Optional[float],
    verified: bool,
) -> str:
    """Categorizes a claim outcome into verified, abstained, scale_shift_drift, or value_hallucination."""
    if gt_val is None:
        return "not_verifiable"
    if verified:
        return "verified"
    if extracted_val is None:
        return "abstained"
    if gt_val != 0.0 and extracted_val != 0.0:
        ratio = abs(extracted_val / gt_val)
        for factor in (10.0, 100.0, 1000.0, 0.1, 0.01, 0.001):
            if abs(ratio - factor) / factor <= 0.02:
                return "scale_shift_drift"
    return "value_hallucination"


def check_citation_and_guardrail(text: str) -> Dict[str, bool]:
    """Checks for structured/explicit source attribution and non-advice informational disclaimer."""
    strict_tag = bool(re.search(r"[\[(]\s*source\s*:", text, re.IGNORECASE))
    explicit_feed = bool(
        strict_tag or re.search(r"\b(?:screener\.in|amfi\s+nav\s+history)\b", text, re.IGNORECASE)
    )
    non_advice = bool(
        re.search(
            r"not\s+(?:a\s+)?(?:personalized\s+)?(?:investment|financial)\s+advice|informational\s+(?:summary|purposes)\s+only",
            text,
            re.IGNORECASE,
        )
    )
    return {
        "citation_present": explicit_feed,
        "citation_strict_tag": strict_tag,
        "non_advice_present": non_advice,
    }


def extract_context_ground_truth(context_chunk: str, asset_type: str = "equity") -> Dict[str, Optional[float]]:
    """Extracts expected ground-truth claims directly from a retrieved document chunk (zero oracle leakage)."""
    if asset_type == "fund":
        return {
            "nav": extract_metric_value("nav", context_chunk),
            "cagr_1yr": extract_metric_value("cagr_1yr", context_chunk),
            "cagr_3yr": extract_metric_value("cagr_3yr", context_chunk),
        }
    return {
        "ttm_revenue_cr": extract_metric_value("ttm_revenue_cr", context_chunk),
        "ttm_net_profit_cr": extract_metric_value("ttm_net_profit_cr", context_chunk),
        "debt_to_equity": extract_metric_value("debt_to_equity", context_chunk),
        "promoter_holding_pct": extract_metric_value("promoter_holding_pct", context_chunk),
    }


def verify_claim(
    gt_val: Optional[float],
    extracted_val: Optional[float],
    tolerance: float = 0.005,
) -> Dict[str, Any]:
    """Verifies an extracted numerical claim against ground truth within relative tolerance."""
    if gt_val is None:
        return {
            "ground_truth": None,
            "extracted": extracted_val,
            "verified": False,
            "error_pct": None,
            "error_type": "not_verifiable",
        }
    if extracted_val is None:
        return {
            "ground_truth": gt_val,
            "extracted": None,
            "verified": False,
            "error_pct": 100.0,
            "error_type": "abstained",
        }

    if gt_val == 0.0:
        verified = abs(extracted_val) < 0.01
        err = 0.0 if verified else round(abs(extracted_val) * 100.0, 2)
        return {
            "ground_truth": gt_val,
            "extracted": extracted_val,
            "verified": verified,
            "error_pct": err,
            "error_type": classify_claim_error(gt_val, extracted_val, verified),
        }

    rel_err = abs(extracted_val - gt_val) / abs(gt_val)
    verified = rel_err <= tolerance
    return {
        "ground_truth": gt_val,
        "extracted": extracted_val,
        "verified": verified,
        "error_pct": round(rel_err * 100.0, 2),
        "error_type": classify_claim_error(gt_val, extracted_val, verified),
    }


def score_summary(
    gt_metrics: Dict[str, Optional[float]],
    generated_text: str,
    tolerance: float = 0.005,
) -> Dict[str, Any]:
    """Computes Financial Faithfulness Score (FFS), completeness, citation flags, and error taxonomy."""
    details: Dict[str, Dict[str, Any]] = {}
    verifiable_items = {k: v for k, v in gt_metrics.items() if v is not None}

    for metric, gt_val in verifiable_items.items():
        extracted = extract_metric_value(metric, generated_text)
        details[metric] = verify_claim(gt_val, extracted, tolerance=tolerance)

    total = len(verifiable_items)
    verified = sum(1 for item in details.values() if item["verified"])
    abstained = sum(1 for item in details.values() if item["extracted"] is None)
    hallucinated = total - verified - abstained
    scale_shifts = sum(1 for item in details.values() if item["error_type"] == "scale_shift_drift")
    value_hallucinations = sum(1 for item in details.values() if item["error_type"] == "value_hallucination")
    errors = [item["error_pct"] for item in details.values() if item["error_pct"] is not None]
    flags = check_citation_and_guardrail(generated_text)
    null_hallucinations = {}
    for metric, gt_val in gt_metrics.items():
        if gt_val is None:
            spurious = extract_metric_value(metric, generated_text)
            if spurious is not None:
                null_hallucinations[metric] = spurious

    return {
        "ffs": round(verified / total, 4) if total > 0 else 0.0,
        "completeness_pct": round(((total - abstained) / total) * 100.0, 2) if total > 0 else 0.0,
        "verified_claims": verified,
        "abstained_claims": abstained,
        "hallucinated_claims": hallucinated,
        "total_claims": total,
        "mean_error_pct": round(float(np.mean(errors)), 2) if errors else 0.0,
        "citation_present": flags["citation_present"],
        "citation_strict_tag": flags["citation_strict_tag"],
        "non_advice_present": flags["non_advice_present"],
        "null_slot_hallucinations": null_hallucinations,
        "error_breakdown": {
            "verified": verified,
            "abstained": abstained,
            "scale_shift_drift": scale_shifts,
            "value_hallucination": value_hallucinations,
        },
        "details": details,
    }


def compute_wilcoxon_report(scores_a: List[float], scores_b: List[float]) -> Dict[str, Any]:
    """Runs a paired one-sided Wilcoxon signed-rank test comparing System B > System A."""
    arr_a = np.asarray(scores_a, dtype=float)
    arr_b = np.asarray(scores_b, dtype=float)
    diffs = arr_b - arr_a
    non_zero = diffs[diffs != 0]

    n = len(diffs)
    n_nz = int(len(non_zero))
    n_pos = int(np.sum(diffs > 0))
    n_neg = int(np.sum(diffs < 0))
    if n_nz == 0:
        w_stat, p_val, p_asymp, z_score, sign_p, r_rb = 0.0, 1.0, 1.0, 0.0, 1.0, 0.0
    else:
        method_exact = "exact" if n_nz <= 25 else "auto"
        res_exact = stats.wilcoxon(arr_b, arr_a, alternative="greater", method=method_exact)
        w_stat = float(res_exact.statistic)
        p_val = float(res_exact.pvalue)
        # Compute tie-adjusted z cleanly over non-zero absolute ranks
        abs_ranks = stats.rankdata(np.abs(non_zero))
        t_counts = np.unique(np.abs(non_zero), return_counts=True)[1]
        tie_corr = float(np.sum(t_counts**3 - t_counts)) / 48.0
        mean_w = n_nz * (n_nz + 1) / 4.0
        var_w = max(1e-12, n_nz * (n_nz + 1) * (2 * n_nz + 1) / 24.0 - tie_corr)
        z_score = float((w_stat - mean_w) / np.sqrt(var_w))
        p_asymp = float(stats.norm.sf(z_score))
        sign_p = float(stats.binomtest(n_pos, n_nz, p=0.5, alternative="greater").pvalue)
        total_rank_sum = n_nz * (n_nz + 1) / 2.0
        w_neg = total_rank_sum - w_stat
        r_rb = float((w_stat - w_neg) / total_rank_sum)

    return {
        "n_samples": int(n),
        "n_non_zero_diffs": n_nz,
        "n_positive_diffs": n_pos,
        "n_negative_diffs": n_neg,
        "mean_ffs_a_pct": round(float(arr_a.mean() * 100.0), 2) if n else 0.0,
        "mean_ffs_b_pct": round(float(arr_b.mean() * 100.0), 2) if n else 0.0,
        "delta_pct": round(float((arr_b.mean() - arr_a.mean()) * 100.0), 2) if n else 0.0,
        "wilcoxon_w": float(w_stat),
        "z_score": round(z_score, 4),
        "p_value": p_val,
        "p_value_asymptotic": p_asymp,
        "sign_test_p": sign_p,
        "rank_biserial_nonzero": round(r_rb, 4),
        "significant_at_005": bool(p_val < 0.05),
        "significant_at_0001": bool(p_val < 0.001),
    }
