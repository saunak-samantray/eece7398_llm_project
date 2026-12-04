# Decisions for prospective registration

C1–C8 are open. The experiment owner should record the team’s decision for each row before the next model experiment. Record the chosen text, approval date, cohort, and document hash. Preserve Trial 1 as recorded.

| ID | Team decision | Recommendation | Effect on interpretation |
|---|---|---|---|
| C1 | No accepted edit before a timeout or model failure | Record the ID 0 electrical checkpoint separately. Give no agent repair credit for an unchanged baseline and publish the attempted-slot count. | Avoids rewarding baseline behavior and selectively drawing another answer. Current eligibility distinctions remain visible. |
| C2 | Candidate-dependent grader timeouts | Regrade the identical stored bytes on an unloaded, pinned host. Preregister how reproducible electrical timeouts become failures and how host failures remain unresolved. | Separates hard submissions from overloaded infrastructure without running the agent again. |
| C3 | A feedback reservation lost to infrastructure | Keep the existing charge and report infra/interrupted calls separately until the team approves a symmetric recovery rule. | A refund changes the amount of information available to B/C. |
| C4 | Required diagnosis schema | Preregister schema enforcement at submission, its budget consequences and whether incomplete records contribute to diagnosis metrics. Preserve electrical grading independently. | Rejecting a candidate for diagnosis changes both the edit trajectory and the evaluated population. |
| C5 | Task wording | Use neutral repair language that allows one or more faults, visible or withheld criteria, and condition-local tool instructions. Pilot and freeze the change across groups. | Avoids implying a fault count, promising a public violation, or revealing the other conditions to A. |
| C6 | Returning to an earlier candidate | Allow explicit selection of a previous ID only under a documented edit-cost rule. Never grant a fresh simulation of that ID. | Defines whether reversion has an edit cost and avoids incentivizing comment-only submissions. |
| C7 | Token threshold | Retain input + cache creation + output for continuity, report cache reads separately, and disclose missing usage. Keep 120,000 monitored. | Allows interpretation of caching differences without silently changing the budget. |
| C8 | Success-rate denominator | Publish scheduled and evaluable rates, numerators and reasons for missingness. Prefer scheduled as the primary conservative endpoint, subject to approval. | Stops differential missingness from being hidden by a single success percentage. |

Also record the exact model, effort/thinking, CLI build, authentication route and edit whitelist. Team approval of any later model retry requires a prospective rule independent of answer content and explicit linked attempt provenance.


## Parameters to record at sign-off

The delivered harness gives A/B/C five accepted edits each. ID 0 is the unedited start and costs zero edits. A has no simulation calls. B/C each get at most five calls per task and one reservation per candidate ID, including ID 0. A baseline measurement therefore uses one of the five calls. The model wall limit is 900 seconds. The 120,000-token threshold is monitored. Record the approved prospective budgets alongside the model ID, CLI build, reasoning settings and authentication route.

Saunak’s deterministic acceptance scope covers 97 held-out tasks. The 61 passing harness regressions on both code combinations establish local behavior. Electrical acceptance and live agent isolation require deployment evidence. The 105-test totals and individual historical failures are recorded in the handoff. Decisions here apply prospectively and leave the Trial 1 counts intact. [Regression evidence](TEAM_HANDOFF.md#regression-evidence-for-delivery)
