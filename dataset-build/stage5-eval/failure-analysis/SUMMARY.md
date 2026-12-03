# Failure analysis: trial1-complete-2026-12-01.json
156 runs analysed; 6 cases (unverified, or right fix with wrong reason); 1 alternative repairs; 0 runs could not be diffed.

## Labels per condition (cases only; a case may carry several)
| label | A | B | C | rule |
|---|---|---|---|---|
| budget exhaustion | 1 | 1 | 2 | timed out, or used 5/5 candidate edits, or used every simulator call |
| incorrect localization | 1 | 1 | 0 | no diagnosis record localized the fault |
| ineffective parameter change | 0 | 0 | 0 | a parameter part was edited but not restored, and specs the faulty circuit failed still fail at nominal |
| invalid connectivity | 1 | 0 | 1 | a connectivity part was rewired to neither the faulty nor the reference wiring |
| partial recovery | 1 | 1 | 1 | some fault parts restored but not all, or fewer specs fail at nominal than in the faulty circuit (including none at nominal but some at other points) |
| no recovery / made worse | 1 | 0 | 1 | as many or more specs fail at nominal as in the faulty circuit |
| visible pass, hidden fail | 0 | 0 | 0 | passes every visible check, fails a hidden check |

## Cases
| circuit | instance | condition | verified | cell | labels | part_status | other_edits | faulty_failing_nominal | final_failing_nominal | failing_points | timed_out | edits | sim_calls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fan_smc | fz5-parameter | A | False | wrong fix, wrong reason | budget exhaustion; incorrect localization; no recovery / made worse | parameter:still faulty |  | gain_dB pm_deg ugf_Hz | gain_dB pm_deg ugf_Hz | 9/9 | True | 0 | 0 |
| fan_smc | fz5-parameter | B | False | wrong fix, wrong reason | budget exhaustion; incorrect localization; partial recovery | parameter:still faulty | CURRENT_0_BIAS | gain_dB pm_deg ugf_Hz | pm_deg | 9/9 | True | 2 | 3 |
| fan_smc | fz5-parameter | C | True | right fix, wrong reason | budget exhaustion | parameter:restored |  | gain_dB pm_deg ugf_Hz |  | 0/9 | True | 2 | 3 |
| lb_opamp_47_9 | cb3-combined | A | False | wrong fix, right reason | invalid connectivity; partial recovery | connectivity:changed otherwise; structural:restored |  | gain_dB pm_deg swing_V ugf_Hz | gain_dB pm_deg swing_V ugf_Hz | 9/9 | False | 2 | 0 |
| lb_opamp_47_9 | fz6-connectivity | C | False | wrong fix, right reason | invalid connectivity; no recovery / made worse | connectivity:changed otherwise |  | gain_dB pm_deg swing_V ugf_Hz | gain_dB pm_deg swing_V ugf_Hz | 9/9 | False | 3 | 2 |
| lb_opamp_43_9 | cb1-combined | C | False | wrong fix, right reason | budget exhaustion; partial recovery | parameter:restored; parameter:still faulty | NormalTransistorPmos18 XNormalTransistorPmos18 param_wNormalTransistorPmos18 | gain_dB pm_deg swing_V ugf_Hz |  | 5/9 | True | 2 | 2 |

## Alternative repairs (verified, fault not restored or equivalent)
| circuit | instance | condition | part_status | other_edits |
|---|---|---|---|---|
| bias_B1_beta_multiplier | cb3-combined | C | connectivity:still faulty; parameter:restored |  |
