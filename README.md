# How many customers came back within 90 days?

A customer who first orders a week before the dataset ends has only seven days to return. Treating that person as a 90-day non-returner makes the dashboard hard to interpret.

![Paired bars for the three repeat-purchase windows](results/chart.svg)

## What changed

Of **4,338** identified buyers, **968** lacked a full 90-day observation window. Among the remaining **3,370**, **1,533** purchased on another date within 90 days. That puts the mature-cohort rate at **45.49%**, 3.28 percentage points above the all-buyer calculation.

| Days since first observed purchase | All buyers | Fully observed buyers | Repeat buyers in that group | Full-window rate |
| ---: | ---: | ---: | ---: | ---: |
| 30 | 18.72% | 4,086 | 778 | 19.04% |
| 60 | 33.56% | 3,741 | 1,314 | 35.12% |
| 90 | 42.21% | 3,370 | 1,533 | 45.49% |

**Dashboard recommendation.** Show mature cohorts by default, display the eligible count beside each rate and label newer cohorts as incomplete. Keep early repeaters from incomplete cohorts out of both the numerator and denominator.

## How to audit the metric

1. Read 541,909 invoice lines from the UK retailer. Keep 397,884 with customer ID, positive quantity and price, excluding cancellations.
2. Collapse invoices to 16,763 unique customer-date pairs. Multiple orders on the first date count once. Use a SQL window function to find the second distinct purchase date.
3. For each time horizon, require the first observed date plus that many calendar days to fall on or before 9 December 2011. Include purchases on the boundary day.
4. Compare against all identified buyers using whatever follow-up is available. Inspect [monthly counts](results/cohorts.csv), [window totals](results/windows.csv), [quality checks](results/summary.json) and [SQL](cohorts.sql).

**Limits.** First observed purchase may be an existing customer's order. The measure counts positive purchases even if later refunded. Eligible populations vary with the horizon. Seasonality and changes in customer mix can contribute to the gap, so it cannot be attributed entirely to truncated follow-up.

## Reproduce

Use Python 3.10+ from the repository root. The only external dependency is the Excel reader and its XML helper.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python analyse.py
git diff --exit-code -- results
```

The script checks the SHA-256 of the UCI download and caches it at `data/source.zip`. For offline use place the original archive there first. Only aggregate files are committed.

## Source

Chen, D. (2015). [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Monthly cohorts and chart derived from the original transaction file.
