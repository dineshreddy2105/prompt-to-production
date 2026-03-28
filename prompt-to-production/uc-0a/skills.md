# skills.md — UC-0A Complaint Classifier
# Structured using the R.I.C.E prompt framework: Role · Instructions · Context · Examples

---

skills:

  - name: classify_complaint

    ## R — Role
    role: >
      A single-complaint classification unit. Receives one raw description string
      and returns a structured, machine-parseable classification row.

    ## I — Instructions
    instructions: >
      1. Read the input description string.
      2. Choose category from the allowed taxonomy (exact string match required).
      3. Check for severity keywords to determine priority (Urgent / Standard / Low).
      4. Write a one-sentence reason citing specific words from the description.
      5. Set flag to NEEDS_REVIEW if classification is genuinely ambiguous; else leave blank.
    input: >
      A plain-text string — one complaint description (single CSV row, `description` column).
    output: >
      A dict with four fields:
        category : one of [Pothole, Flooding, Streetlight, Waste, Noise,
                           Road Damage, Heritage Damage, Heat Hazard,
                           Drain Blockage, Other]
        priority : one of [Urgent, Standard, Low]
        reason   : one sentence citing words from the input
        flag     : "NEEDS_REVIEW" or blank

    ## C — Context
    context: >
      Only the description text is available. No cross-row data, no external
      knowledge, no inferred location or historical data may be used.
    error_handling: >
      If description is empty or unintelligible: category → Other, priority → Low,
      reason → "Description insufficient for classification", flag → NEEDS_REVIEW.

    ## E — Examples
    examples:
      - input: "Overflowing garbage bins near the bus stand since last week."
        output:
          category: Waste
          priority: Standard
          reason: "The phrase 'overflowing garbage bins' clearly identifies a waste management issue with no severity keywords present."
          flag: ""

      - input: "Hospital ambulance route blocked by collapsed road section."
        output:
          category: Road Damage
          priority: Urgent
          reason: "The words 'hospital', 'ambulance', and 'collapsed' trigger Urgent priority for a road damage classification."
          flag: ""

  ---

  - name: batch_classify

    ## R — Role
    role: >
      A batch processing orchestrator. Reads a CSV of complaint rows, calls
      classify_complaint on each, and writes the enriched output CSV.

    ## I — Instructions
    instructions: >
      1. Load the CSV from the path supplied via --input.
      2. For each row, extract the `description` field.
      3. Pass description to classify_complaint and capture the four output fields.
      4. Append category, priority, reason, and flag columns to the row.
      5. Write all rows to the path supplied via --output.
      6. Log a stderr warning for every row that triggered error_handling defaults.
    input: >
      --input  : file path to a CSV with at minimum a `description` column
                 (city test files contain 15 rows).
      --output : file path for the enriched output CSV.
    output: >
      A CSV file at --output containing all original columns plus:
      category, priority, reason, flag.

    ## C — Context
    context: >
      Processes exactly the rows present in the input file. Does not fetch external
      data, deduplicate rows, or modify the original input file.
    error_handling: >
      On missing/blank description: apply classify_complaint defaults for that row,
      continue processing all remaining rows, log a warning to stderr per affected row.

    ## E — Examples
    examples:
      - input: "python classifier.py --input ../data/city-test-files/test_hyderabad.csv --output results_hyderabad.csv"
        output: "results_hyderabad.csv written with 15 rows; columns: description, category, priority, reason, flag."

      - input: "Row where description column is empty"
        output:
          category: Other
          priority: Low
          reason: "Description insufficient for classification"
          flag: NEEDS_REVIEW
          stderr: "WARNING: Row 7 — empty description, defaults applied."
