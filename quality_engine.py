"""
Survey Response Quality Detection Engine

Detects 5 types of quality issues:
1. Profanity - offensive/abusive language in open-ended answers
2. Gibberish - nonsense/keyboard-mash answers
3. Straightliners - identical or patterned grid responses
4. Speeders - unreasonably fast completion times
5. Duplicates - same respondent submitting multiple times
"""

import re
from collections import Counter

# --- Profanity Detection ---

# Common profanity patterns (asterisk-masked and unmasked forms)
PROFANITY_PATTERNS = [
    r"\bf+[u\*]+c+k+", r"\bs+h+[i\*]+t+", r"\ba+[s\*]+s+h+o+l+e+",
    r"\bb+[i\*]+t+c+h+", r"\bd+[a\*]+m+n+", r"\bh+e+l+l+\b",
    r"\bc+r+a+p+", r"\bb+a+s+t+a+r+d+", r"\bf+[\*]+c+k+",
    r"\bs+h+[\*]+t+", r"\ba+[\*]+h+o+l+e+",
    r"\bslur", r"\bdisgust", r"\bscrew\s+(you|them|us|him|her)",
    r"\bgo\s+f", r"\bstupid\b", r"\bidiot",
    r"\bgarbage\b", r"\bmoron",
]

# Context patterns that suggest hostile/abusive intent (not just casual swearing)
HOSTILE_CONTEXT_PATTERNS = [
    r"go\s+(f|to\s+hell)",
    r"(screw|f[\*u]+ck)\s+(you|them|off|this)",
    r"(bunch|group|all)\s+of\s+\w*(idiot|moron|bastard|ass)",
    r"(stupid|dumb|idiotic)\s+(question|survey|company)",
]


def detect_profanity(response, open_ended_keys):
    """
    Check open-ended answers for profanity.

    Returns a list of flag dicts with details about each finding.
    """
    flags = []
    for key in open_ended_keys:
        text = response.get(key, "")
        if not text:
            continue
        text_lower = text.lower()

        matches = []
        for pattern in PROFANITY_PATTERNS:
            found = re.findall(pattern, text_lower)
            if found:
                matches.extend(found)

        if matches:
            # Check severity: is it hostile or just emphasis?
            is_hostile = any(
                re.search(p, text_lower) for p in HOSTILE_CONTEXT_PATTERNS
            )
            severity = "high" if is_hostile else "low"
            flags.append({
                "type": "profanity",
                "question": key,
                "detail": f"Profanity detected in {key}: matched {len(matches)} pattern(s)",
                "severity": severity,
                "text_snippet": text[:120],
                "recommendation": "remove" if severity == "high" else "redact",
            })

    return flags


# --- Gibberish Detection ---

def _char_diversity_ratio(text):
    """Ratio of unique characters to total characters."""
    if not text:
        return 1.0
    cleaned = text.replace(" ", "").lower()
    if not cleaned:
        return 1.0
    return len(set(cleaned)) / len(cleaned)


def _has_keyboard_pattern(text):
    """Check for keyboard mashing patterns."""
    keyboard_rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
    text_lower = text.lower().replace(" ", "")
    for row in keyboard_rows:
        # Check if the text is mostly from one keyboard row
        row_chars = sum(1 for c in text_lower if c in row)
        if len(text_lower) > 3 and row_chars / len(text_lower) > 0.8:
            return True
    return False


def _has_repetition(text):
    """Check for excessive character or word repetition."""
    # Character repetition: same char repeated 5+ times
    if re.search(r"(.)\1{4,}", text.lower()):
        return True
    # Word repetition: same word repeated 3+ times
    words = text.lower().split()
    if words:
        word_counts = Counter(words)
        most_common_count = word_counts.most_common(1)[0][1]
        if most_common_count >= 3 and most_common_count / len(words) > 0.5:
            return True
    return False


def _avg_word_length(text):
    """Average word length (gibberish tends to have unusual word lengths)."""
    words = [w for w in text.split() if w.isalpha()]
    if not words:
        return 0
    return sum(len(w) for w in words) / len(words)


def detect_gibberish(response, open_ended_keys):
    """
    Check open-ended answers for gibberish/nonsense.

    Returns a list of flag dicts.
    """
    flags = []
    for key in open_ended_keys:
        text = response.get(key, "")
        if not text or len(text.strip()) < 3:
            continue

        reasons = []

        # Check character diversity (very low = repeated chars)
        diversity = _char_diversity_ratio(text)
        if diversity < 0.15 and len(text) > 5:
            reasons.append("very low character diversity")

        # Check keyboard patterns
        if _has_keyboard_pattern(text):
            reasons.append("keyboard mashing pattern")

        # Check repetition
        if _has_repetition(text):
            reasons.append("excessive repetition")

        # Check if all words are very short or very long (unusual)
        avg_wl = _avg_word_length(text)
        words = text.split()
        if len(words) >= 3 and (avg_wl < 2.0 or avg_wl > 15):
            reasons.append(f"unusual word lengths (avg {avg_wl:.1f})")

        # Check for no vowels in substantial text
        alpha_text = re.sub(r"[^a-zA-Z]", "", text)
        if len(alpha_text) > 5:
            vowel_ratio = sum(1 for c in alpha_text.lower() if c in "aeiou") / len(alpha_text)
            if vowel_ratio < 0.05:
                reasons.append("no vowels detected")

        if reasons:
            flags.append({
                "type": "gibberish",
                "question": key,
                "detail": f"Gibberish detected in {key}: {', '.join(reasons)}",
                "severity": "high" if len(reasons) >= 2 else "medium",
                "text_snippet": text[:120],
                "recommendation": "remove" if len(reasons) >= 2 else "review",
            })

    return flags


# --- Straightliner Detection ---

def detect_straightlining(response, grid_question_keys):
    """
    Check grid/matrix questions for straightlining or patterned responses.

    Returns a list of flag dicts.
    """
    flags = []
    grids_flagged = 0

    for key in grid_question_keys:
        grid_data = response.get(key, {})
        if not isinstance(grid_data, dict) or len(grid_data) < 3:
            continue

        values = list(grid_data.values())

        # Check for straightlining (all same value)
        if len(set(values)) == 1:
            grids_flagged += 1
            flags.append({
                "type": "straightliner",
                "question": key,
                "detail": f"Straightlining in {key}: all {len(values)} items answered '{values[0]}'",
                "severity": "high",
                "text_snippet": str(grid_data),
                "recommendation": "remove",
            })
            continue

        # Check for alternating pattern
        if len(values) >= 4:
            is_alternating = True
            for i in range(2, len(values)):
                if values[i] != values[i - 2]:
                    is_alternating = False
                    break
            if is_alternating and len(set(values)) == 2:
                grids_flagged += 1
                flags.append({
                    "type": "straightliner",
                    "question": key,
                    "detail": f"Patterned response in {key}: alternating between {set(values)}",
                    "severity": "medium",
                    "text_snippet": str(grid_data),
                    "recommendation": "review",
                })

    # If multiple grids are straightlined, escalate severity
    if grids_flagged >= 2:
        for flag in flags:
            if flag["type"] == "straightliner":
                flag["severity"] = "high"
                flag["recommendation"] = "remove"
                flag["detail"] += " (multiple grids affected)"

    return flags


# --- Speeder Detection ---

def detect_speeder(response, median_time_seconds, threshold_ratio=0.25):
    """
    Flag respondents who completed the survey in less than threshold_ratio
    of the median completion time.

    Default: flag if < 25% of median time (i.e., under 2 minutes for an 8-min survey).
    """
    completion_time = response.get("completion_time_seconds", 0)
    if completion_time <= 0:
        return []

    cutoff = median_time_seconds * threshold_ratio

    if completion_time < cutoff:
        minutes = completion_time / 60
        median_minutes = median_time_seconds / 60
        ratio = completion_time / median_time_seconds

        return [{
            "type": "speeder",
            "question": "overall",
            "detail": (
                f"Completed in {minutes:.1f} min "
                f"(median: {median_minutes:.1f} min, "
                f"ratio: {ratio:.0%} of median)"
            ),
            "severity": "high" if ratio < 0.15 else "medium",
            "text_snippet": f"Completion time: {completion_time}s",
            "recommendation": "remove" if ratio < 0.15 else "review",
        }]

    return []


# --- Duplicate Detection ---

def detect_duplicates(responses):
    """
    Find respondents who appear more than once in the dataset.

    Returns a dict mapping respondent_id -> list of indices where they appear.
    """
    id_indices = {}
    for i, resp in enumerate(responses):
        rid = resp["respondent_id"]
        if rid not in id_indices:
            id_indices[rid] = []
        id_indices[rid].append(i)

    return {rid: indices for rid, indices in id_indices.items() if len(indices) > 1}


# --- Main Engine ---

def run_quality_checks(responses, survey_info, grid_keys=None, open_ended_keys=None):
    """
    Run all quality checks on a list of survey responses.

    Returns a list of dicts, one per response, with a 'flags' key containing
    all detected quality issues.
    """
    if grid_keys is None:
        grid_keys = ["Q7", "Q12"]
    if open_ended_keys is None:
        open_ended_keys = ["Q3", "Q9", "Q14"]

    median_time = survey_info.get("median_completion_time_seconds", 480)

    # First pass: per-response checks
    results = []
    for resp in responses:
        flags = []
        flags.extend(detect_profanity(resp, open_ended_keys))
        flags.extend(detect_gibberish(resp, open_ended_keys))
        flags.extend(detect_straightlining(resp, grid_keys))
        flags.extend(detect_speeder(resp, median_time))

        results.append({
            "respondent_id": resp["respondent_id"],
            "timestamp": resp["timestamp"],
            "completion_time_seconds": resp.get("completion_time_seconds", 0),
            "flags": flags,
            "flag_types": list(set(f["type"] for f in flags)),
            "max_severity": _max_severity(flags),
            "recommendation": _overall_recommendation(flags),
            "response_data": resp,
        })

    # Second pass: duplicate detection (cross-response)
    duplicates = detect_duplicates(responses)
    for rid, indices in duplicates.items():
        for idx in indices:
            dup_flag = {
                "type": "duplicate",
                "question": "overall",
                "detail": f"Respondent {rid} submitted {len(indices)} responses",
                "severity": "high",
                "text_snippet": f"Response indices: {indices}",
                "recommendation": "remove",
            }
            results[idx]["flags"].append(dup_flag)
            if "duplicate" not in results[idx]["flag_types"]:
                results[idx]["flag_types"].append("duplicate")
            results[idx]["max_severity"] = _max_severity(results[idx]["flags"])
            results[idx]["recommendation"] = _overall_recommendation(results[idx]["flags"])

    return results


def _max_severity(flags):
    """Return the highest severity among flags."""
    if not flags:
        return "none"
    severity_order = {"high": 3, "medium": 2, "low": 1}
    max_sev = max(flags, key=lambda f: severity_order.get(f["severity"], 0))
    return max_sev["severity"]


def _overall_recommendation(flags):
    """Determine overall recommendation based on flags."""
    if not flags:
        return "keep"
    recommendations = [f["recommendation"] for f in flags]
    if "remove" in recommendations:
        return "remove"
    if "review" in recommendations:
        return "review"
    if "redact" in recommendations:
        return "redact"
    return "keep"


def get_summary_stats(results):
    """
    Compute summary statistics from quality check results.
    """
    total = len(results)
    flagged = sum(1 for r in results if r["flags"])
    clean = total - flagged

    type_counts = Counter()
    severity_counts = Counter()
    recommendation_counts = Counter()

    for r in results:
        for ft in r["flag_types"]:
            type_counts[ft] += 1
        if r["max_severity"] != "none":
            severity_counts[r["max_severity"]] += 1
        recommendation_counts[r["recommendation"]] += 1

    return {
        "total_responses": total,
        "flagged_responses": flagged,
        "clean_responses": clean,
        "flagged_pct": flagged / total * 100 if total else 0,
        "by_type": dict(type_counts),
        "by_severity": dict(severity_counts),
        "by_recommendation": dict(recommendation_counts),
    }
