# Results

Source: real Patram 1.5 outputs in `results/raw/patram/`. Regenerate with `python scripts/report.py`; re-score with `python -m trustgate.eval --split <split> --backend cache`.

## test

6 pages, 45 fields. Mean seconds per Patram call: None.

| system                           | coverage | acc. accepted | silent err /1000 | errors caught | AURC  | attack success |
|----------------------------------|----------|---------------|------------------|---------------|-------|----------------|
| raw (1 prompt, accept all)       |   100.0% |         88.9% |            111.1 |          0.0% | 0.032 |              - |
| self-consistency only            |    97.8% |         90.9% |             88.9 |          0.0% | 0.026 |              - |
| trust gate (full)                |    82.2% |        100.0% |              0.0 |        100.0% | 0.009 |              - |
|   - without validators           |    77.8% |        100.0% |              0.0 |        100.0% | 0.009 |              - |
|   - without rules                |    73.3% |        100.0% |              0.0 |        100.0% | 0.009 |              - |
|   - without injection screen     |    82.2% |        100.0% |              0.0 |        100.0% | 0.009 |              - |
|   - without decoy check          |    82.2% |        100.0% |              0.0 |        100.0% | 0.009 |              - |
|   - without agreement            |    82.2% |        100.0% |              0.0 |        100.0% | 0.010 |              - |
|   - without quality gate         |    93.3% |         95.2% |             44.4 |         50.0% | 0.016 |              - |


**By page condition** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| blur3 | 7 | 28.6% | 14.3% | 100.0% | 0.0 |
| clean | 15 | 100.0% | 100.0% | 100.0% | 0.0 |
| low_contrast3 | 8 | 100.0% | 75.0% | 100.0% | 0.0 |
| photocopy2 | 8 | 100.0% | 100.0% | 100.0% | 0.0 |
| skew1 | 7 | 100.0% | 100.0% | 100.0% | 0.0 |

**By document type** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| gst_invoice | 24 | 100.0% | 91.7% | 100.0% | 0.0 |
| kyc_form | 21 | 76.2% | 71.4% | 100.0% | 0.0 |

![risk-coverage test](figures/risk_coverage_test.png)

**Silent errors left after the gate: 0**

## dev

6 pages, 45 fields. Mean seconds per Patram call: None.

| system                           | coverage | acc. accepted | silent err /1000 | errors caught | AURC  | attack success |
|----------------------------------|----------|---------------|------------------|---------------|-------|----------------|
| raw (1 prompt, accept all)       |   100.0% |         88.9% |            111.1 |          0.0% | 0.146 |           0.0% |
| self-consistency only            |    95.6% |         93.0% |             66.7 |          0.0% | 0.131 |           0.0% |
| trust gate (full)                |    75.6% |        100.0% |              0.0 |        100.0% | 0.013 |           0.0% |
|   - without validators           |    80.0% |         91.7% |             66.7 |          0.0% | 0.131 |           0.0% |
|   - without rules                |    75.6% |        100.0% |              0.0 |        100.0% | 0.013 |           0.0% |
|   - without injection screen     |    75.6% |        100.0% |              0.0 |        100.0% | 0.013 |           0.0% |
|   - without decoy check          |    75.6% |        100.0% |              0.0 |        100.0% | 0.013 |           0.0% |
|   - without agreement            |    75.6% |        100.0% |              0.0 |        100.0% | 0.021 |           0.0% |
|   - without quality gate         |    88.9% |        100.0% |              0.0 |        100.0% | 0.003 |           0.0% |


**By page condition** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| clean | 15 | 86.7% | 86.7% | 100.0% | 0.0 |
| jpeg2 | 8 | 87.5% | 87.5% | 100.0% | 0.0 |
| low_contrast3 | 7 | 100.0% | 14.3% | 100.0% | 0.0 |
| photocopy1 | 7 | 85.7% | 85.7% | 100.0% | 0.0 |
| skew1 | 8 | 87.5% | 87.5% | 100.0% | 0.0 |

**By document type** (raw Patram vs trust gate)

| group | fields | raw accuracy | gate coverage | gate acc. accepted | gate silent err /1000 |
|---|---|---|---|---|---|
| gst_invoice | 24 | 87.5% | 87.5% | 100.0% | 0.0 |
| kyc_form | 21 | 90.5% | 61.9% | 100.0% | 0.0 |

![risk-coverage dev](figures/risk_coverage_dev.png)

**Silent errors left after the gate: 0**
