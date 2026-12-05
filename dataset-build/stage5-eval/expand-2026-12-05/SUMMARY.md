EXPANDED COHORT: 435 instances retained from 723 candidates

by operator
   port_order    140 retained /  178 candidates  (79%)
   mirror        136 retained /  188 candidates  (72%)
   rail           50 retained /   56 candidates  (89%)
   short          46 retained /   56 candidates  (82%)
   gate           34 retained /   56 candidates  (61%)
   value_shape    25 retained /  133 candidates  (19%)
   mismatch        4 retained /   56 candidates  (7%)

rejections
     86  value_shape  simulates and still passes every visible spec
     52  mirror       simulates and still passes every visible spec
     45  mismatch     simulates and still passes every visible spec
     37  port_order   does not simulate
     21  value_shape  does not simulate
      9  gate         does not simulate
      7  short        does not simulate
      7  gate         simulates and still passes every visible spec
      7  mismatch     does not simulate
      6  gate         duplicate of an existing instance
      6  rail         simulates and still passes every visible spec
      3  short        simulates and still passes every visible spec
      1  port_order   simulates and still passes every visible spec
      1  value_shape  duplicate of an existing instance

per circuit
   filter_F2_tow_thomas           87
   lb_opamp_43_9                  65
   lb_opamp_47_9                  62
   filter_F1_sallen_key_lp4       59
   lb_opamp_1_1                   57
   lb_opamp_33_7                  53
   lb_opamp_8_7                   52

specs broken
   gain_dB           244
   ugf_Hz            239
   pm_deg            208
   swing_V           197
   q                  86
   f0_Hz              82
   peak_gain_dB       81
   lp_dc_gain_dB      81
   f3dB_Hz            58
   gain_10k_dB        55
   att_5M_dB          54

difficulty
   easy      254
   medium    132
   hard       49

conditions failing (of nine)
   2 of 9 :    1
   4 of 9 :    3
   5 of 9 :    7
   6 of 9 :   11
   7 of 9 :    5
   8 of 9 :   13
   9 of 9 :  395

MIX, before and after  (old 258 edits, new 435 edits, combined 693)
   edit kind                             old    new  total    old %  tot %
   change a number                       126     25    151    48.8%  21.8%
   cross wires at a block boundary         0    140    140     0.0%  20.2%
   reverse a current mirror                0    136    136     0.0%  19.6%
   delete a device                        72      0     72    27.9%  10.4%
   source or bulk on the wrong rail        0     50     50     0.0%   7.2%
   two nodes shorted together              0     46     46     0.0%   6.6%
   gate on the wrong signal                0     34     34     0.0%   4.9%
   swap two terminals                     29      0     29    11.2%   4.2%
   swap transistor type                   17      0     17     6.6%   2.5%
   move one terminal                      14      0     14     5.4%   2.0%
   matched pair broken                     0      4      4     0.0%   0.6%

   wrong signal source (the literature's own category, 25-30% of real errors)
      14 of 258 = 5.4%   ->   144 of 693 = 20.8%
   all connectivity faults (broader: also port order, mirror, terminal swaps)
      43 of 258 = 16.7%   ->   449 of 693 = 64.8%
