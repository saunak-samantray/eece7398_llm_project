# Diagnosis tables: trial1-complete-2026-12-01.json
156 runs joined (0 unmatched). First diagnosis is primary; `_any` columns score all records. Every cell is k/n.
A diagnosis is **valid** when the first diagnosis localized the fault and the final edits touched what it named. Explanation validity is pending the two raters.
## Overall
| condition | runs | verified | localization | localization_any | localization_complete | localization_complete_any | category | category_any_part | edit_consistency | edit_consistency_any |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 52 | 50/52 | 51/52 | 51/52 | 42/52 | 51/52 | 41/52 | 51/52 | 51/51 | 51/51 |
| B | 52 | 51/52 | 51/52 | 51/52 | 42/52 | 51/52 | 42/52 | 52/52 | 51/52 | 52/52 |
| C | 52 | 50/52 | 51/52 | 52/52 | 41/52 | 51/52 | 42/52 | 52/52 | 51/52 | 52/52 |

## By fault category
| fault_category | condition | runs | verified | localization | localization_any | localization_complete | localization_complete_any | category | category_any_part | edit_consistency | edit_consistency_any |
|---|---|---|---|---|---|---|---|---|---|---|---|
| combined | A | 10 | 9/10 | 10/10 | 10/10 | 1/10 | 10/10 | 0/10 | 10/10 | 10/10 | 10/10 |
| combined | B | 10 | 10/10 | 10/10 | 10/10 | 1/10 | 10/10 | 0/10 | 10/10 | 10/10 | 10/10 |
| combined | C | 10 | 9/10 | 10/10 | 10/10 | 0/10 | 9/10 | 0/10 | 10/10 | 10/10 | 10/10 |
| connectivity | A | 8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| connectivity | B | 8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| connectivity | C | 8 | 7/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| parameter | A | 14 | 13/14 | 13/14 | 13/14 | 13/14 | 13/14 | 13/14 | 13/14 | 13/13 | 13/13 |
| parameter | B | 14 | 13/14 | 13/14 | 13/14 | 13/14 | 13/14 | 14/14 | 14/14 | 13/14 | 14/14 |
| parameter | C | 14 | 14/14 | 13/14 | 14/14 | 13/14 | 14/14 | 14/14 | 14/14 | 13/14 | 14/14 |
| structural | A | 20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| structural | B | 20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| structural | C | 20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |

## By generation method
| generation_method | condition | runs | verified | localization | localization_any | localization_complete | localization_complete_any | category | category_any_part | edit_consistency | edit_consistency_any |
|---|---|---|---|---|---|---|---|---|---|---|---|
| combined | A | 10 | 9/10 | 10/10 | 10/10 | 1/10 | 10/10 | 0/10 | 10/10 | 10/10 | 10/10 |
| combined | B | 10 | 10/10 | 10/10 | 10/10 | 1/10 | 10/10 | 0/10 | 10/10 | 10/10 | 10/10 |
| combined | C | 10 | 9/10 | 10/10 | 10/10 | 0/10 | 9/10 | 0/10 | 10/10 | 10/10 | 10/10 |
| fuzzed | A | 24 | 23/24 | 23/24 | 23/24 | 23/24 | 23/24 | 23/24 | 23/24 | 23/23 | 23/23 |
| fuzzed | B | 24 | 23/24 | 23/24 | 23/24 | 23/24 | 23/24 | 24/24 | 24/24 | 23/24 | 24/24 |
| fuzzed | C | 24 | 23/24 | 23/24 | 24/24 | 23/24 | 24/24 | 24/24 | 24/24 | 23/24 | 24/24 |
| rule_based | A | 18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 |
| rule_based | B | 18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 |
| rule_based | C | 18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 |

## By difficulty
| difficulty | condition | runs | verified | localization | localization_any | localization_complete | localization_complete_any | category | category_any_part | edit_consistency | edit_consistency_any |
|---|---|---|---|---|---|---|---|---|---|---|---|
| easy | A | 29 | 27/29 | 28/29 | 28/29 | 20/29 | 28/29 | 20/29 | 28/29 | 28/28 | 28/28 |
| easy | B | 29 | 28/29 | 28/29 | 28/29 | 20/29 | 28/29 | 21/29 | 29/29 | 28/29 | 29/29 |
| easy | C | 29 | 27/29 | 28/29 | 29/29 | 20/29 | 29/29 | 21/29 | 29/29 | 28/29 | 29/29 |
| hard | A | 10 | 10/10 | 10/10 | 10/10 | 9/10 | 10/10 | 9/10 | 10/10 | 10/10 | 10/10 |
| hard | B | 10 | 10/10 | 10/10 | 10/10 | 9/10 | 10/10 | 9/10 | 10/10 | 10/10 | 10/10 |
| hard | C | 10 | 10/10 | 10/10 | 10/10 | 9/10 | 9/10 | 9/10 | 10/10 | 10/10 | 10/10 |
| medium | A | 13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 12/13 | 13/13 | 13/13 | 13/13 |
| medium | B | 13 | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 | 12/13 | 13/13 | 13/13 | 13/13 |
| medium | C | 13 | 13/13 | 13/13 | 13/13 | 12/13 | 13/13 | 12/13 | 13/13 | 13/13 | 13/13 |

## By circuit
| circuit | condition | runs | verified | localization | localization_any | localization_complete | localization_complete_any | category | category_any_part | edit_consistency | edit_consistency_any |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bias_B1_beta_multiplier | A | 8 | 8/8 | 8/8 | 8/8 | 7/8 | 8/8 | 6/8 | 8/8 | 8/8 | 8/8 |
| bias_B1_beta_multiplier | B | 8 | 8/8 | 8/8 | 8/8 | 7/8 | 8/8 | 6/8 | 8/8 | 8/8 | 8/8 |
| bias_B1_beta_multiplier | C | 8 | 8/8 | 8/8 | 8/8 | 6/8 | 7/8 | 6/8 | 8/8 | 8/8 | 8/8 |
| fan_smc | A | 7 | 6/7 | 6/7 | 6/7 | 5/7 | 6/7 | 5/7 | 6/7 | 6/6 | 6/6 |
| fan_smc | B | 7 | 6/7 | 6/7 | 6/7 | 5/7 | 6/7 | 6/7 | 7/7 | 6/7 | 7/7 |
| fan_smc | C | 7 | 7/7 | 6/7 | 7/7 | 5/7 | 7/7 | 6/7 | 7/7 | 6/7 | 7/7 |
| filter_F2_tow_thomas | A | 10 | 10/10 | 10/10 | 10/10 | 9/10 | 10/10 | 9/10 | 10/10 | 10/10 | 10/10 |
| filter_F2_tow_thomas | B | 10 | 10/10 | 10/10 | 10/10 | 9/10 | 10/10 | 9/10 | 10/10 | 10/10 | 10/10 |
| filter_F2_tow_thomas | C | 10 | 10/10 | 10/10 | 10/10 | 9/10 | 10/10 | 9/10 | 10/10 | 10/10 | 10/10 |
| lb_opamp_43_9 | A | 11 | 11/11 | 11/11 | 11/11 | 8/11 | 11/11 | 8/11 | 11/11 | 11/11 | 11/11 |
| lb_opamp_43_9 | B | 11 | 11/11 | 11/11 | 11/11 | 8/11 | 11/11 | 8/11 | 11/11 | 11/11 | 11/11 |
| lb_opamp_43_9 | C | 11 | 10/11 | 11/11 | 11/11 | 8/11 | 11/11 | 8/11 | 11/11 | 11/11 | 11/11 |
| lb_opamp_47_9 | A | 11 | 10/11 | 11/11 | 11/11 | 8/11 | 11/11 | 8/11 | 11/11 | 11/11 | 11/11 |
| lb_opamp_47_9 | B | 11 | 11/11 | 11/11 | 11/11 | 8/11 | 11/11 | 8/11 | 11/11 | 11/11 | 11/11 |
| lb_opamp_47_9 | C | 11 | 10/11 | 11/11 | 11/11 | 8/11 | 11/11 | 8/11 | 11/11 | 11/11 | 11/11 |
| ref_R1_bandgap | A | 5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| ref_R1_bandgap | B | 5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| ref_R1_bandgap | C | 5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |

## Verified repair x valid diagnosis
| condition | cell | count | tasks |
|---|---|---|---|
| A | right fix, right reason | 50/52 |  |
| A | right fix, wrong reason | 0/52 |  |
| A | wrong fix, right reason | 1/52 | lb_opamp_47_9/cb3-combined |
| A | wrong fix, wrong reason | 1/52 | fan_smc/fz5-parameter |
| B | right fix, right reason | 51/52 |  |
| B | right fix, wrong reason | 0/52 |  |
| B | wrong fix, right reason | 0/52 |  |
| B | wrong fix, wrong reason | 1/52 | fan_smc/fz5-parameter |
| C | right fix, right reason | 49/52 |  |
| C | right fix, wrong reason | 1/52 | fan_smc/fz5-parameter |
| C | wrong fix, right reason | 2/52 | lb_opamp_47_9/fz6-connectivity; lb_opamp_43_9/cb1-combined |
| C | wrong fix, wrong reason | 0/52 |  |

## Localization with and without a `* removed` comment
24 of 52 tasks start from a netlist with such a comment.

| condition | netlist | runs | verified | localization | localization_any |
|---|---|---|---|---|---|
| A | removed comment | 24 | 23/24 | 24/24 | 24/24 |
| A | no comment | 28 | 27/28 | 27/28 | 27/28 |
| B | removed comment | 24 | 24/24 | 24/24 | 24/24 |
| B | no comment | 28 | 27/28 | 27/28 | 27/28 |
| C | removed comment | 24 | 24/24 | 24/24 | 24/24 |
| C | no comment | 28 | 26/28 | 27/28 | 28/28 |
