# Independent rating of diagnostic explanations

Rate the engineering explanation in each assigned row. Your packet contains the first recorded diagnosis in a run, the agent's proposed edit, the known healthy-to-faulty line change(s), and the public specifications that failed for the starting candidate. Component names and numerical values are retained because they are needed to judge the reasoning. The packet omits the condition, task title, model name, final repair outcome and other rater's responses. Clues in the language can still suggest how the explanation was produced.

## Decision rule

Read the injection and failing specs, then the suspected elements, explanation and intended edit. Decide whether the explanation gives an electrically defensible chain from the fault to a recorded symptom. Use the following three labels. Rate the explanation as written, at the time of the first diagnosis.

| Label | Standard |
| --- | --- |
| `correct` | Identifies the material fault mechanism or an electrically equivalent account, and explains how it produces at least one relevant symptom with the right causal direction. For a compound fault, addresses all material changes or explains their joint effect. Minor omissions unrelated to the mechanism are acceptable. |
| `partial` | Gives at least one substantive correct link but leaves an important step unexplained, identifies only part of a compound fault, or combines sound reasoning with a material unsupported claim. Naming the right component with a relevant change but no symptom mechanism generally belongs here. |
| `incorrect` | Offers no defensible causal link to the observed fault or symptoms, gives an incompatible mechanism or reverses the causal direction. Repeating a symptom alone does not establish a diagnosis. |

Use `unratable` only when the evidence is insufficient to decide among the three labels. State the specific missing evidence. Leave the rating blank only for an unfinished item. A proposed edit may corroborate the explanation. A plausible alternative repair can receive full credit if the diagnosis meets the causal standard. A different but plausible electrical story with insufficient evidence should be marked unratable rather than forced into an error category. Give an incorrect rating when the available evidence contradicts the account.

## Return procedure

1. Work independently from your own CSV and this rubric. Do not consult the trial outcomes, other rater, audit reports or source-key lookup.
2. Fill only `rating` and `rationale`. Record one short reason citing a component, change, measurement or causal link from the row. For an unratable item, describe what would resolve it. Use the anonymous item ID for questions to the coordinator.
3. Keep every row and preserve the evidence text. Save a UTF-8 CSV and return it privately to the coordinator. Keep your independent ratings intact if you later discuss disagreements.
