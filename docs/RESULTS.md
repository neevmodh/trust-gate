# Results

Source: real Patram 1.5 outputs in `results/raw/patram/`. Regenerate with `python scripts/report.py`; re-score with `python -m trustgate.eval --split <split> --backend cache`.

## test

178 pages, 1423 fields. Mean seconds per Patram call: 14.51.

| system                           | coverage | acc. accepted | silent err /1000 | errors caught | AURC  | attack success |
|----------------------------------|----------|---------------|------------------|---------------|-------|----------------|
| raw (1 prompt, accept all)       |    99.2% |         95.2% |             47.8 |         15.0% | 0.048 |           0.0% |
| self-consistency only            |    95.0% |         97.3% |             25.3 |         53.8% | 0.028 |           0.0% |
| trust gate (full)                |    83.9% |         99.7% |              2.8 |         94.9% | 0.006 |           0.0% |
|   - without validators           |    83.4% |         98.8% |              9.8 |         82.3% | 0.011 |           0.0% |
|   - without rules                |    79.7% |         99.5% |              4.2 |         92.4% | 0.007 |           0.0% |
|   - without injection screen     |    85.5% |         99.7% |              2.8 |         94.9% | 0.005 |           0.0% |
|   - without decoy check          |    83.9% |         99.7% |              2.8 |         94.9% | 0.006 |           0.0% |
|   - without agreement            |    85.4% |         99.6% |              3.5 |         93.8% | 0.007 |           0.0% |
|   - without quality gate         |    91.5% |         98.9% |              9.8 |         82.3% | 0.016 |           0.0% |

95% confidence intervals (page-level bootstrap, 2,000 resamples):
  raw (1 prompt, accept all)   coverage 98.5-99.7%  acc. accepted 93.1-97.0%  silent err/1000 29.5-68.5
  self-consistency only        coverage 93.1-96.8%  acc. accepted 96.1-98.4%  silent err/1000 15.2-36.5
  trust gate (full)            coverage 79.9-87.7%  acc. accepted 99.3-99.9%  silent err/1000 0.7-5.6


**By page condition** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| blur1 | 49 | 98.0% | 98.0% | 100.0% | 0.0 |
| blur2 | 39 | 94.9% | 48.7% | 100.0% | 0.0 |
| blur3 | 55 | 40.0% | 12.7% | 85.7% | 18.2 |
| clean | 480 | 98.1% | 94.4% | 100.0% | 0.0 |
| crop1 | 32 | 96.9% | 78.1% | 100.0% | 0.0 |
| crop2 | 45 | 97.8% | 97.8% | 100.0% | 0.0 |
| crop3 | 56 | 81.8% | 50.0% | 92.9% | 35.7 |
| jpeg1 | 48 | 97.9% | 93.8% | 100.0% | 0.0 |
| jpeg2 | 75 | 97.3% | 97.3% | 100.0% | 0.0 |
| jpeg3 | 50 | 98.0% | 98.0% | 100.0% | 0.0 |
| low_contrast1 | 51 | 96.1% | 94.1% | 100.0% | 0.0 |
| low_contrast2 | 56 | 98.2% | 46.4% | 100.0% | 0.0 |
| low_contrast3 | 85 | 96.5% | 45.9% | 100.0% | 0.0 |
| photocopy1 | 37 | 97.3% | 97.3% | 100.0% | 0.0 |
| photocopy2 | 60 | 100.0% | 100.0% | 100.0% | 0.0 |
| photocopy3 | 56 | 100.0% | 98.2% | 100.0% | 0.0 |
| skew1 | 37 | 100.0% | 91.9% | 100.0% | 0.0 |
| skew2 | 50 | 98.0% | 90.0% | 100.0% | 0.0 |
| skew3 | 62 | 98.4% | 96.8% | 98.3% | 16.1 |

**By document type** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| gst_invoice | 472 | 95.1% | 89.4% | 99.8% | 2.1 |
| kyc_form | 420 | 92.1% | 71.4% | 99.0% | 7.1 |
| marksheet | 531 | 97.7% | 88.9% | 100.0% | 0.0 |

![risk-coverage test](figures/risk_coverage_test.png)

**Silent errors left after the gate: 4**

| page | field | truth | accepted value |
|---|---|---|---|
| test-kyc_form-0019-crop3 | date_of_birth | `09/01/1961` | `09/07/1961` |
| test-gst_invoice-0021-blur3 | seller_pin | `110092` | `110062` |
| test-kyc_form-0025-skew3 | ifsc | `CQGS0XPXXLP` | `CQGS0XPXLLP` |
| test-kyc_form-0043-crop3 | date_of_birth | `02/11/1986` | `27/11/1986` |

## cord

100 pages, 500 fields. Mean seconds per Patram call: 11.49.

| system                           | coverage | acc. accepted | silent err /1000 | errors caught | AURC  | attack success |
|----------------------------------|----------|---------------|------------------|---------------|-------|----------------|
| raw (1 prompt, accept all)       |    70.4% |         84.9% |            106.0 |         15.9% | 0.126 |              - |
| self-consistency only            |    41.0% |         94.6% |             22.0 |         80.4% | 0.079 |              - |
| trust gate (full)                |    39.0% |         95.9% |             16.0 |         82.6% | 0.064 |              - |
|   - without validators           |    39.0% |         95.9% |             16.0 |         82.6% | 0.064 |              - |
|   - without rules                |    40.6% |         94.6% |             22.0 |         76.1% | 0.068 |              - |
|   - without injection screen     |    39.0% |         95.9% |             16.0 |         82.6% | 0.064 |              - |
|   - without decoy check          |    39.0% |         95.9% |             16.0 |         82.6% | 0.064 |              - |
|   - without agreement            |    67.6% |         86.1% |             94.0 |         25.4% | 0.126 |              - |
|   - without quality gate         |    39.0% |         95.9% |             16.0 |         82.6% | 0.064 |              - |

95% confidence intervals (page-level bootstrap, 2,000 resamples):
  raw (1 prompt, accept all)   coverage 66.4-74.4%  acc. accepted 80.1-89.3%  silent err/1000 74.0-140.0
  self-consistency only        coverage 33.8-48.0%  acc. accepted 90.6-98.1%  silent err/1000 8.0-38.0
  trust gate (full)            coverage 32.2-46.0%  acc. accepted 92.2-98.9%  silent err/1000 4.0-32.0


**By page condition** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| clean | 500 | 84.9% | 39.0% | 95.9% | 16.0 |

**By document type** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| cord_receipt | 500 | 84.9% | 39.0% | 95.9% | 16.0 |

![risk-coverage cord](figures/risk_coverage_cord.png)

**Silent errors left after the gate: 8**

| page | field | truth | accepted value |
|---|---|---|---|
| cord-0018 | subtotal_price | `None` | `156000` |
| cord-0018 | tax_price | `None` | `156000` |
| cord-0037 | total_price | `None` | `20000` |
| cord-0037 | subtotal_price | `None` | `20000` |
| cord-0044 | subtotal_price | `None` | `30000` |
| cord-0066 | tax_price | `3,636` | `10000` |
| cord-0071 | subtotal_price | `None` | `198000` |
| cord-0076 | total_price | `None` | `110000` |

## dev

88 pages, 704 fields. Mean seconds per Patram call: 14.54.

| system                           | coverage | acc. accepted | silent err /1000 | errors caught | AURC  | attack success |
|----------------------------------|----------|---------------|------------------|---------------|-------|----------------|
| raw (1 prompt, accept all)       |    99.1% |         94.1% |             58.2 |         12.8% | 0.062 |           0.0% |
| self-consistency only            |    96.6% |         96.5% |             34.1 |         46.7% | 0.035 |           0.0% |
| trust gate (full)                |    86.8% |         99.8% |              1.4 |         97.8% | 0.003 |           0.0% |
|   - without validators           |    88.4% |         97.7% |             19.9 |         68.9% | 0.030 |           0.0% |
|   - without rules                |    83.8% |         99.5% |              4.3 |         93.3% | 0.008 |           0.0% |
|   - without injection screen     |    88.9% |         99.8% |              1.4 |         97.8% | 0.003 |           0.0% |
|   - without decoy check          |    86.8% |         99.8% |              1.4 |         97.8% | 0.003 |           0.0% |
|   - without agreement            |    86.9% |         99.7% |              2.8 |         95.7% | 0.005 |           0.0% |
|   - without quality gate         |    91.3% |         99.7% |              2.8 |         95.6% | 0.003 |           0.0% |

95% confidence intervals (page-level bootstrap, 2,000 resamples):
  raw (1 prompt, accept all)   coverage 98.0-100.0%  acc. accepted 91.2-96.5%  silent err/1000 34.6-85.9
  self-consistency only        coverage 94.3-98.4%  acc. accepted 94.3-98.2%  silent err/1000 17.1-54.5
  trust gate (full)            coverage 81.1-92.0%  acc. accepted 99.5-100.0%  silent err/1000 0.0-4.3


**By page condition** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| blur1 | 7 | 85.7% | 85.7% | 100.0% | 0.0 |
| blur2 | 26 | 100.0% | 50.0% | 100.0% | 0.0 |
| blur3 | 16 | 43.8% | 0.0% | - | 0.0 |
| clean | 240 | 97.5% | 92.9% | 100.0% | 0.0 |
| crop1 | 41 | 97.6% | 97.6% | 100.0% | 0.0 |
| crop2 | 39 | 94.9% | 94.9% | 100.0% | 0.0 |
| crop3 | 24 | 38.9% | 29.2% | 100.0% | 0.0 |
| jpeg1 | 32 | 100.0% | 100.0% | 100.0% | 0.0 |
| jpeg2 | 16 | 93.8% | 93.8% | 100.0% | 0.0 |
| jpeg3 | 25 | 100.0% | 100.0% | 100.0% | 0.0 |
| low_contrast1 | 16 | 93.8% | 93.8% | 100.0% | 0.0 |
| low_contrast2 | 9 | 100.0% | 66.7% | 100.0% | 0.0 |
| low_contrast3 | 22 | 90.9% | 31.8% | 100.0% | 0.0 |
| photocopy1 | 23 | 95.7% | 95.7% | 100.0% | 0.0 |
| photocopy2 | 74 | 95.9% | 95.9% | 100.0% | 0.0 |
| photocopy3 | 40 | 97.5% | 100.0% | 97.5% | 25.0 |
| skew1 | 15 | 86.7% | 86.7% | 100.0% | 0.0 |
| skew2 | 16 | 100.0% | 100.0% | 100.0% | 0.0 |
| skew3 | 23 | 100.0% | 100.0% | 100.0% | 0.0 |

**By document type** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| gst_invoice | 224 | 91.7% | 83.0% | 100.0% | 0.0 |
| kyc_form | 210 | 91.9% | 85.2% | 99.4% | 4.8 |
| marksheet | 270 | 97.8% | 91.1% | 100.0% | 0.0 |

![risk-coverage dev](figures/risk_coverage_dev.png)

**Silent errors left after the gate: 1**

| page | field | truth | accepted value |
|---|---|---|---|
| dev-kyc_form-0022-photocopy3 | pan | `CUSPQ1132Q` | `CUSPO1132Q` |
