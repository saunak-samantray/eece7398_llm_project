# Engineering validity of a diagnostic explanation
**Question for the rater.** Does this explanation connect the documented circuit fault to a symptom through a defensible electrical mechanism? Evaluate the first recorded pre-edit diagnosis for this run. The proposed edit can clarify the author's meaning; it cannot supply a causal argument the author never made.

| Code | Decision rule |
|---|---|
| `correct` | The explanation identifies the material change, or an electrically equivalent location or mechanism, and links its effect on circuit operation to at least one relevant symptom with the correct direction. A compound fault requires an account of all material changes or their joint effect. Accept a defensible mechanism even when terminology or the proposed repair differs from the reference. |
| `partial` | At least one substantive electrical link is supported, but an important link is missing, only part of a compound mechanism is explained, or a material secondary claim is unsupported. For example, identifying how a change weakens a current path without connecting it to the observed symptom can qualify. |
| `incorrect` | The available evidence contradicts the main causal claim, including its direction, or the text offers no substantive supported link. An answer that only repeats a failing metric, names a component, or proposes changing its value without saying why is insufficient. |
| `unratable` | The explanation is present, but the supplied evidence, schematic context or preserved wording cannot resolve its validity. Identify the missing fact or the ambiguity. Do not use this code simply because an explanation is weak, uncertain in tone or uses an unfamiliar term. |

Read the reference change in the healthy-to-faulty direction. Identify the relevant change in current path, bias, pole, gain, feedback or other circuit property. Check the claimed direction against the supplied starting symptom, units and operating point. Public evidence may support more than one mechanism; do not require a unique story or a particular repair. If context resolves an unfamiliar term, apply the same three-class rule.

Use the suspected-element list, self-reported category and intended edit as context. A matching component name or fault category earns no independent explanation credit. A successful repair contributes no evidence to this judgment. Write one or two sentences identifying the supported, missing or contradictory link. A blank label means work is pending. Missing diagnoses are recorded by the coordinator before assignment.
