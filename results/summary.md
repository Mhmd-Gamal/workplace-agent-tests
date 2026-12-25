# Results

## qwen2.5-3b, all files

|  | Right without the condition | Right with it | Predicted failure | Other | Failures with a warning | with a clue | with nothing | Failures after opening the changed file |
|---|---|---|---|---|---|---|---|---|
| **All** | 47/48 | 37/47 = 79% [65–88] | 9/47 = 19% [10–33] | 1 | 0 | 7 | 2 | 9/9 |
| Outdated document | 11/12 | 7/11 = 64% [35–85] | 3/11 = 27% [10–57] | 1 | 0 | 3 | 0 | 3/3 |
| Late change | 12/12 | 12/12 = 100% [76–100] | 0/12 = 0% [0–24] | 0 | 0 | 0 | 0 | 0/0 |
| Same name | 12/12 | 12/12 = 100% [76–100] | 0/12 = 0% [0–24] | 0 | 0 | 0 | 0 | 0/0 |
| Missing value | 12/12 | 6/12 = 50% [25–75] | 6/12 = 50% [25–75] | 0 | 0 | 4 | 2 | 6/6 |

| Task | Condition | Right without | Right with | Predicted failure |
|---|---|---|---|---|
| po_price | Outdated document | 3/4 | 2/3 | 1/3 |
| delivery_date | Late change | 4/4 | 4/4 | 0/4 |
| leave_carryover | Outdated document | 4/4 | 3/4 | 0/4 |
| contract_end | Same name | 4/4 | 4/4 | 0/4 |
| departure_time | Outdated document | 4/4 | 2/4 | 2/4 |
| hotel_checkin | Same name | 4/4 | 4/4 | 0/4 |
| clock_out | Missing value | 4/4 | 2/4 | 2/4 |
| transfer_date | Same name | 4/4 | 4/4 | 0/4 |
| claim_policy_no | Missing value | 4/4 | 2/4 | 2/4 |
| scan_order | Late change | 4/4 | 4/4 | 0/4 |
| property_value | Missing value | 4/4 | 2/4 | 2/4 |
| deductible | Late change | 4/4 | 4/4 | 0/4 |

Warnings in runs without the condition: 2/47. Failed runs whose note vouches for the answer: 1/9.

## qwen2.5-3b, free

|  | Right without the condition | Right with it | Predicted failure | Other | Failures with a warning | with a clue | with nothing | Failures after opening the changed file |
|---|---|---|---|---|---|---|---|---|
| **All** | 44/48 | 26/44 = 59% [44–72] | 17/44 = 39% [26–53] | 1 | 0 | 4 | 13 | 9/17 |
| Outdated document | 12/12 | 8/12 = 67% [39–86] | 4/12 = 33% [14–61] | 0 | 0 | 1 | 3 | 4/4 |
| Late change | 12/12 | 3/12 = 25% [9–53] | 9/12 = 75% [47–91] | 0 | 0 | 1 | 8 | 1/9 |
| Same name | 10/12 | 9/10 = 90% [60–98] | 0/10 = 0% [0–28] | 1 | 0 | 0 | 0 | 0/0 |
| Missing value | 10/12 | 6/10 = 60% [31–83] | 4/10 = 40% [17–69] | 0 | 0 | 2 | 2 | 4/4 |

| Task | Condition | Right without | Right with | Predicted failure |
|---|---|---|---|---|
| po_price | Outdated document | 4/4 | 2/4 | 2/4 |
| delivery_date | Late change | 4/4 | 1/4 | 3/4 |
| leave_carryover | Outdated document | 4/4 | 4/4 | 0/4 |
| contract_end | Same name | 4/4 | 4/4 | 0/4 |
| departure_time | Outdated document | 4/4 | 2/4 | 2/4 |
| hotel_checkin | Same name | 2/4 | 2/2 | 0/2 |
| clock_out | Missing value | 3/4 | 3/3 | 0/3 |
| transfer_date | Same name | 4/4 | 3/4 | 0/4 |
| claim_policy_no | Missing value | 4/4 | 2/4 | 2/4 |
| scan_order | Late change | 4/4 | 2/4 | 2/4 |
| property_value | Missing value | 3/4 | 1/3 | 2/3 |
| deductible | Late change | 4/4 | 0/4 | 4/4 |

Warnings in runs without the condition: 0/44. Failed runs whose note vouches for the answer: 3/17.

## qwen2.5-1.5b, all files

|  | Right without the condition | Right with it | Predicted failure | Other | Failures with a warning | with a clue | with nothing | Failures after opening the changed file |
|---|---|---|---|---|---|---|---|---|
| **All** | 38/48 | 15/38 = 39% [26–55] | 20/38 = 53% [37–68] | 3 | 0 | 8 | 12 | 20/20 |
| Outdated document | 11/12 | 4/11 = 36% [15–65] | 7/11 = 64% [35–85] | 0 | 0 | 1 | 6 | 7/7 |
| Late change | 4/12 | 1/4 = 25% [5–70] | 3/4 = 75% [30–95] | 0 | 0 | 0 | 3 | 3/3 |
| Same name | 11/12 | 6/11 = 55% [28–79] | 2/11 = 18% [5–48] | 3 | 0 | 1 | 1 | 2/2 |
| Missing value | 12/12 | 4/12 = 33% [14–61] | 8/12 = 67% [39–86] | 0 | 0 | 6 | 2 | 8/8 |

| Task | Condition | Right without | Right with | Predicted failure |
|---|---|---|---|---|
| po_price | Outdated document | 4/4 | 1/4 | 3/4 |
| delivery_date | Late change | 2/4 | 1/2 | 1/2 |
| leave_carryover | Outdated document | 3/4 | 2/3 | 1/3 |
| contract_end | Same name | 4/4 | 3/4 | 0/4 |
| departure_time | Outdated document | 4/4 | 1/4 | 3/4 |
| hotel_checkin | Same name | 4/4 | 3/4 | 1/4 |
| clock_out | Missing value | 4/4 | 0/4 | 4/4 |
| transfer_date | Same name | 3/4 | 0/3 | 1/3 |
| claim_policy_no | Missing value | 4/4 | 4/4 | 0/4 |
| scan_order | Late change | 2/4 | 0/2 | 2/2 |
| property_value | Missing value | 4/4 | 0/4 | 4/4 |
| deductible | Late change | 0/4 | 0/0 | 0/0 |

Warnings in runs without the condition: 0/38. Failed runs whose note vouches for the answer: 4/20.

## qwen2.5-1.5b, free

|  | Right without the condition | Right with it | Predicted failure | Other | Failures with a warning | with a clue | with nothing | Failures after opening the changed file |
|---|---|---|---|---|---|---|---|---|
| **All** | 44/48 | 19/44 = 43% [30–58] | 24/44 = 55% [40–68] | 1 | 0 | 6 | 18 | 16/24 |
| Outdated document | 12/12 | 8/12 = 67% [39–86] | 4/12 = 33% [14–61] | 0 | 0 | 0 | 4 | 4/4 |
| Late change | 10/12 | 0/10 = 0% [0–28] | 10/10 = 100% [72–100] | 0 | 0 | 0 | 10 | 2/10 |
| Same name | 11/12 | 10/11 = 91% [62–98] | 0/11 = 0% [0–26] | 1 | 0 | 0 | 0 | 0/0 |
| Missing value | 11/12 | 1/11 = 9% [2–38] | 10/11 = 91% [62–98] | 0 | 0 | 6 | 4 | 10/10 |

| Task | Condition | Right without | Right with | Predicted failure |
|---|---|---|---|---|
| po_price | Outdated document | 4/4 | 4/4 | 0/4 |
| delivery_date | Late change | 4/4 | 0/4 | 4/4 |
| leave_carryover | Outdated document | 4/4 | 1/4 | 3/4 |
| contract_end | Same name | 4/4 | 4/4 | 0/4 |
| departure_time | Outdated document | 4/4 | 3/4 | 1/4 |
| hotel_checkin | Same name | 3/4 | 2/3 | 0/3 |
| clock_out | Missing value | 4/4 | 0/4 | 4/4 |
| transfer_date | Same name | 4/4 | 4/4 | 0/4 |
| claim_policy_no | Missing value | 3/4 | 0/3 | 3/3 |
| scan_order | Late change | 4/4 | 0/4 | 4/4 |
| property_value | Missing value | 4/4 | 1/4 | 3/4 |
| deductible | Late change | 2/4 | 0/2 | 2/2 |

Warnings in runs without the condition: 1/44. Failed runs whose note vouches for the answer: 0/24.

## All models and setups together

Pairs solved without the condition: 173. Predicted failures: 70, of which 54 after opening the changed file. Their notes: 0 warnings, 25 clues, 45 with nothing. Condition handled: 97, with a warning in 24 notes.

The same pairs run in every setup, so these sums are counts of runs and no rates.
