# Coordinator protocol for human diagnosis evaluation

**Status: prepared, awaiting two independent human raters.** The outcome being rated is the validity of the first recorded explanation. Automated localization, category match, edit consistency and electrical success are separate outcomes. The Proposal calls for two human raters and agreement on a stratified sample. [Proposal](../../../docs/proposal-reference.tex#L68) · [Rater rubric](RUBRIC.md)

## Sample and blinding

The final archive contains 204 diagnosis records in 155 of the 156 condition runs. Select the first recorded diagnosis per run if its explanation is nonblank. Eligible counts are 51 A, 52 B and 52 C. Within each condition, rank eligible runs by SHA-256 of the UTF-8 string formed by joining `jingshu-qa-v1`, circuit, instance and condition with vertical bars. Take the first ten. The fixed 30 items cover six circuits and 26 distinct tasks. This condition-balanced sample was chosen for feasible independent review. First-only sampling avoids giving multi-edit runs more weight. Later reasoning, the run without a diagnosis, and task-level causal comparisons are outside the estimand.

Both raters receive the same 30 anonymous item IDs in different deterministic order. The unchanged electrical terms, candidate explanations and intended edits are accompanied by independently sourced injection evidence and failing public specifications from the release. These fields let a rater judge causality without seeing the repair verdict. Blinding is to recorded condition and outcome; domain cues can suggest circuit or feedback type. The mapping is reproducible and is not a security boundary. [Packet builder and scorer](evaluate.py)

Send each rater only their blank CSV and the rubric. Keep the repository, the other packet, the source key and all completed sheets with the coordinator until both independent returns are locked. The templates contain zero human labels or rationales. Work on copies outside the repository and keep names, completed ratings and post-rating adjudications out of the public delivery unless separately approved.

## Commands

Run from the repository root. The shipped [R1](blank/R1.csv) and [R2](blank/R2.csv) templates are ready to distribute. To regenerate them, choose a **new** output directory. The command refuses an existing directory so completed work cannot be overwritten.

```bash
python3 -B contributions/jingshu/diagnosis-evaluation/evaluate.py prepare NEW_PACKET_DIRECTORY
```

For coordinator-only provenance, the following prints each anonymous ID, circuit, task, condition and source diagnosis number to standard output. Do not include this output in rater packets.

```bash
python3 -B contributions/jingshu/diagnosis-evaluation/evaluate.py key
```

After locking both independent CSVs, run the following with paths to the returned copies. The scorer joins on item ID, checks packet roles, coverage, unchanged evidence, allowed labels and a rationale for every nonblank choice. A blank or unratable choice by either rater excludes the pair and is counted explicitly. Duplicate IDs, omitted rows or edited evidence stop scoring.

```bash
python3 -B contributions/jingshu/diagnosis-evaluation/evaluate.py score RETURNED_R1.csv RETURNED_R2.csv
```

## Agreement and reporting

Use **unweighted Cohen's kappa** as the primary agreement measure. Each off-diagonal disagreement has equal weight. Rows of the 3 × 3 table represent R1 and columns represent R2, both ordered correct, partial, incorrect. For N doubly rated items, observed agreement is the diagonal sum divided by N. Expected agreement is the sum of row-total × corresponding column-total products divided by N². Kappa equals (observed − expected) / (1 − expected).

Report assigned, paired, unratable and still pending counts, the contingency table and both marginals, observed agreement, expected agreement and kappa. With no complete pairs, all three statistics are undefined. If expected agreement is one, report the observed/expected agreements and an undefined kappa. This independent scorer avoids the known constant-label defect in the original diagnosis utility. It emits JSON null with a reason in either degenerate case. Until all rows are returned, flag any complete-case summaries as interim. [Regression evidence](../grader-regression-tests/COVERAGE.md)

Store both original returns and the pre-adjudication output. If consensus labels are needed, record disagreements, discussion and consensus separately. Do not substitute consensus labels into the agreement calculation. Interpret class distributions and agreement descriptively; 30 items include repeat tasks and share six designs. Any later subgroup or uncertainty analysis must disclose clustering and its small sample size.
