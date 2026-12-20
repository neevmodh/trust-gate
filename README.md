# Trust Gate

Zero silent errors for Indian document extraction with Patram 1.5.
Entry for the Patram Innovision Hackathon by BharatGen, Track 3.

Every extracted field gets a status: `accept`, `review` or `abstain`. We report accuracy
among accepted fields against the share sent to a person.

Status: work in progress. See [APPROACH.md](APPROACH.md) for the design and plan.

## Quick start

```
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Data rules

Only synthetic or public documents. All ID numbers in this repo are generated and checksum-valid
but fake. No real Aadhaar, PAN, bank or medical data.
