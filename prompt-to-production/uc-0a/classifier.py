"""
UC-0A — Complaint Classifier
Implemented from agents.md (RICE: Role/Instructions/Context/Examples)
and skills.md (classify_complaint + batch_classify skill specs).
"""
import argparse
import csv
import sys

# ── Classification Schema (agents.md → I — Instructions) ─────────────────────

ALLOWED_CATEGORIES = {
    "Pothole", "Flooding", "Streetlight", "Waste", "Noise",
    "Road Damage", "Heritage Damage", "Heat Hazard", "Drain Blockage", "Other"
}

SEVERITY_KEYWORDS = {
    "injury", "child", "school", "hospital", "ambulance",
    "fire", "hazard", "fell", "collapse"
}

# Keyword → category mapping for deterministic classification
CATEGORY_KEYWORDS = {
    "Pothole":          ["pothole", "pot hole", "pit", "crater", "sinkhole"],
    "Flooding":         ["flood", "flooded", "flooding", "waterlogged", "submerged", "inundated"],
    "Streetlight":      ["streetlight", "street light", "lamp post", "lamppost", "light", "lighting"],
    "Waste":            ["garbage", "waste", "trash", "litter", "rubbish", "overflowing bin", "dustbin", "dumping"],
    "Noise":            ["noise", "loud", "sound", "horn", "music", "blaring", "disturbance"],
    "Road Damage":      ["road damage", "road crack", "damaged road", "broken road", "road collapsed", "road collapse", "road broken", "crack"],
    "Heritage Damage":  ["heritage", "monument", "historical", "temple wall", "old building", "ancient"],
    "Heat Hazard":      ["heat", "temperature", "hot", "fire hazard", "burning"],
    "Drain Blockage":   ["drain", "sewer", "sewage", "blocked drain", "clogged", "manhole"],
}


# ── Skill: classify_complaint (skills.md) ─────────────────────────────────────

def classify_complaint(row: dict) -> dict:
    """
    Classify a single complaint row.

    Input  (agents.md C — Context):
        row : dict with at minimum a 'description' key (plain-text string).

    Output (agents.md I — Instructions):
        dict with keys: category, priority, reason, flag

    Error handling (skills.md — classify_complaint.error_handling):
        Empty / unintelligible description → Other / Low / insufficient msg / NEEDS_REVIEW
    """
    description = (row.get("description") or "").strip()

    # ── Error handling: empty / blank description ─────────────────────────────
    if not description:
        return {
            "category": "Other",
            "priority": "Low",
            "reason":   "Description insufficient for classification.",
            "flag":     "NEEDS_REVIEW",
        }

    desc_lower = description.lower()

    # ── I — Instructions step 2: determine category ───────────────────────────
    matched_category = None
    matched_keywords = []

    for category, keywords in CATEGORY_KEYWORDS.items():
        hits = [kw for kw in keywords if kw in desc_lower]
        if hits:
            # Pick category with the most keyword hits (most specific match)
            if len(hits) > len(matched_keywords):
                matched_category = category
                matched_keywords = hits

    ambiguous = matched_category is None
    if ambiguous:
        matched_category = "Other"

    # ── I — Instructions step 3: determine priority ───────────────────────────
    triggered_severity = [kw for kw in SEVERITY_KEYWORDS if kw in desc_lower]
    if triggered_severity:
        priority = "Urgent"
    elif ambiguous:
        priority = "Low"
    else:
        priority = "Standard"

    # ── I — Instructions step 4: build reason ────────────────────────────────
    if ambiguous:
        reason = (
            f"Description does not clearly match any allowed category "
            f"(no recognisable keywords found in: \"{description[:80]}\")."
        )
    else:
        kw_list = ", ".join(f"'{k}'" for k in matched_keywords)
        if triggered_severity:
            sev_list = ", ".join(f"'{k}'" for k in triggered_severity)
            reason = (
                f"The keyword(s) {kw_list} identify the category as {matched_category}; "
                f"severity keyword(s) {sev_list} trigger Urgent priority."
            )
        else:
            reason = (
                f"The keyword(s) {kw_list} clearly identify this complaint "
                f"as {matched_category} with no severity indicators present."
            )

    # ── I — Instructions step 5: set flag ────────────────────────────────────
    flag = "NEEDS_REVIEW" if ambiguous else ""

    return {
        "category": matched_category,
        "priority": priority,
        "reason":   reason,
        "flag":     flag,
    }


# ── Skill: batch_classify (skills.md) ─────────────────────────────────────────

def batch_classify(input_path: str, output_path: str):
    """
    Read input CSV, apply classify_complaint per row, write results CSV.

    Input  (skills.md — batch_classify.input):
        input_path  : path to CSV with a 'description' column (15 rows for test files).
        output_path : path for enriched output CSV.

    Output (skills.md — batch_classify.output):
        CSV at output_path with original columns + category, priority, reason, flag.

    Error handling (skills.md — batch_classify.error_handling):
        Missing/blank description → apply classify_complaint defaults, log to stderr,
        continue processing all remaining rows.
    """
    output_extra_fields = ["category", "priority", "reason", "flag"]

    with open(input_path, newline="", encoding="utf-8") as infile:
        reader = csv.DictReader(infile)
        original_fields = reader.fieldnames or []
        all_rows = list(reader)

    output_fields = list(original_fields) + [
        f for f in output_extra_fields if f not in original_fields
    ]

    results = []
    for idx, row in enumerate(all_rows, start=1):
        description = (row.get("description") or "").strip()

        classification = classify_complaint(row)

        # Warn on rows that triggered error-handling defaults (skills.md)
        if not description:
            print(
                f"WARNING: Row {idx} — empty description, defaults applied.",
                file=sys.stderr
            )

        results.append({**row, **classification})

    with open(output_path, "w", newline="", encoding="utf-8") as outfile:
        writer = csv.DictWriter(outfile, fieldnames=output_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="UC-0A Complaint Classifier")
    parser.add_argument("--input",  required=True, help="Path to test_[city].csv")
    parser.add_argument("--output", required=True, help="Path to write results CSV")
    args = parser.parse_args()

    batch_classify(args.input, args.output)
    print(f"Done. Results written to {args.output}")
