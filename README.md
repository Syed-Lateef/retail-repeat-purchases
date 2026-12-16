# Retail repeat purchases

**How many shoppers bought again within 90 days of their first recorded purchase?**

A shop wants to know whether customers come back. Its sales file ends on **9 December 2011**. One shopper first bought something on 2 December and hadn’t come back by the 9th. Should the shop count them as a one-time buyer?

We’ve seen **seven days** of their story. They still have **83 days** left to buy again. Counting them as a “no” would answer the question too soon.

I could follow **3,370 buyers** for all 90 days. **1,533 bought again**, or **45.49%**. The file contains 4,338 identified buyers in total. Here’s where the other 968 went.

![Two 100% bars. Counting all 4,338 buyers gives 42.21%. Counting only the 3,370 with enough time gives 45.49%.](results/chart.svg)

## 1. What does a purchase look like?

The [UCI Online Retail workbook](https://doi.org/10.24432/C5BW33) contains 541,909 invoice lines from a UK online retailer, from 1 December 2010 through 9 December 2011. Each line describes one kind of item on an invoice. Three mugs on one line still represent one shopping day.

| Field | How I used it |
| --- | --- |
| CustomerID | Link the same buyer’s purchases across dates. |
| InvoiceNo | Exclude cancellation invoices beginning with C. |
| Quantity and UnitPrice | Keep items with a positive quantity and price. |
| InvoiceDate | Use the calendar date to combine same-day purchases and measure days between visits. |
| StockCode, Description and Country | Available in the workbook. This question needs only the buyer and timing once sales are filtered. |

### What three rows look like

Here are buyer A’s first three lines from 3 December 2010. I’ve shortened the item names and left out the ID.

| Item | Quantity | Price per unit |
| --- | ---: | ---: |
| Red Retrospot tea cup and saucer | 8 | £3.75 |
| White wire egg holder | 9 | £5.95 |
| Ma Campagne cutlery box | 1 | £14.95 |

That’s **18 units, three lines and one shopping day**. No repeat yet. A’s next visit appears in the examples below.

### From 541,909 lines to 4,338 buyers

Each rejected line is counted once, at the first check it fails.

| Check in order | Lines removed | Lines left |
| --- | ---: | ---: |
| Start with all invoice lines | — | 541,909 |
| Missing customer ID | 135,080 | 406,829 |
| Cancellation invoice | 8,905 | 397,924 |
| Zero or negative quantity | 0 | 397,924 |
| Zero or negative price | 40 | 397,884 |

I combined all remaining lines for the same buyer on the same date, even across separate orders. That produced **16,763 shopping days** shared by **4,338 distinct customer IDs**. Each ID gets one vote, however many items they bought.

## 2. Follow five actual shoppers

These examples come from the [processed dates](results/walkthrough.json). I replaced identifiers with letters and picked cases that illustrate the boundaries. They aren’t a random sample.

| Buyer | First shopping day | Next shopping day | Does this count as a 90-day repeat? |
| --- | --- | --- | --- |
| A | 3 Dec 2010, 3 item lines | 17 Jan 2011, 6 lines | Yes. The next visit was 45 days later. |
| B | 4 Feb 2011 | 5 May 2011 | Yes. Day 90 is included. |
| C | 6 Apr 2011 | 6 Jul 2011 | No. They returned on day 91. |
| D | 2 Dec 2011 | None seen | Set aside. Only seven days are visible. |
| E | 10 Nov 2011 | 16 Nov 2011 | Set aside. They returned in six days, but only 29 days are visible. |

**Why leave E out when we know they returned?** If we let recent shoppers in only when they buy again, recent shoppers can only add successes. To prevent that, decide who qualifies using just their first date, before looking at the next visit.

## 3. Who goes into the calculation?

Count the first day as day 0. Subtract 90 days from the last date in the file. Anyone who first shopped **on or before 10 September 2011** can be followed through day 90. Then check if their second shopping date falls on days 1–90. This is a counting rule. There’s no prediction model.

![Counting rule. Of 4,338 buyers, 968 started too late. Among the other 3,370, 1,533 bought again within 90 days and 1,837 did not.](results/rule.svg)

- **Starting with everyone**, we see 1,831 repeat buyers among 4,338 people. That’s 42.21%. It treats every unseen outcome as a “no”.
- **Among the 968 who started too late**, 298 already came back. The other 670 could still have returned after the file ended.
- **Remove that whole group** from both counts. We have 4,338 − 968 = **3,370 buyers**, including 1,831 − 298 = **1,533 repeats**. Dividing 1,533 by 3,370 gives **45.49%**.

The **3.28 percentage point** difference comes from changing who we count. We have no evidence here that customer loyalty improved.

## 4. When did shoppers come back?

Keep the same 3,370 buyers throughout. By day 30, **635** had returned. Another **544** returned on days 31–60 and another **354** on days 61–90. A shopper who makes five more purchases still enters the line only once.

![Cumulative repeat rate for the same 3,370 buyers. Day 30 is 18.84%, day 60 is 34.99% and day 90 is 45.49%.](results/repeat-curve.svg)

Stopping at 30 days would miss **898 of the 1,533** people who came back within 90 days. A shop that wants to understand repeat purchasing over a quarter should keep the 90-day measure even if it also tracks an earlier signal.

### Why does the separate 30-day report say 19.04%?

For a standalone 30-day report we can include people who joined as late as 9 November. That adds 716 shoppers to the 3,370 above, including 143 who returned within 30 days. The result is **778 out of 4,086**. The two percentages answer questions about different groups.

| Time allowed | Latest first purchase | All buyers, including incomplete periods | Full time available | Too recent |
| --- | --- | ---: | ---: | ---: |
| 30 days | 9 Nov 2011 | 812 / 4,338 = 18.72% | 778 / 4,086 = 19.04% | 252 |
| 60 days | 10 Oct 2011 | 1,456 / 4,338 = 33.56% | 1,314 / 3,741 = 35.12% | 597 |
| 90 days | 10 Sep 2011 | 1,831 / 4,338 = 42.21% | 1,533 / 3,370 = 45.49% | 968 |

### Which months can we compare?

![Shopping months showing the number included and the repeat rate. September is partial. October, November and December 2011 have insufficient follow-up.](results/months.svg)

Of the 299 buyers first seen in September, only **53** started by 10 September. The **30 repeats** tell us about those 53 alone. October onwards has no complete 90-day periods. Display those months as **too recent**. A zero would imply we watched everyone for 90 days and nobody came back.

**What I’d report to the shop.** Show the repeat rate beside its buyer count and cutoff date. Compare complete first-purchase months over equal periods and update recent months when more sales arrive. December 2010 may include long-standing buyers because earlier history is missing. Seasonal changes may also affect the mix.

“First” means first observed in this file. Missing IDs cannot be linked, later refunds aren’t subtracted from earlier sales, and a repeat purchase alone doesn’t establish profit or explain why someone returned.

## 5. Reproduce the analysis

Run from this folder with Python 3.10 or newer.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python analyse.py
python -m unittest -v
```

[analyse.py](analyse.py) downloads the original ZIP, checks its SHA-256 digest, and reads the workbook. For offline use, put the original ZIP at `data/source.zip`. The workbook stays local.

- [walkthrough.py](walkthrough.py) checks each line, groups purchases by buyer and date, and independently counts first returns for every day.
- [cohorts.sql](cohorts.sql) orders each buyer’s dates, applies the two date checks and groups the counts by month of first purchase.
- [figures.py](figures.py) regenerates the four figures. [Tests](test_analysis.py) cover same-day orders, boundary dates, incomplete periods and reconciliation with published totals.

Explore the [period totals](results/windows.csv), [monthly counts](results/cohorts.csv), [daily counts](results/daily.csv), [summary](results/summary.json) and [worked examples](results/walkthrough.json). In the CSVs, `eligible` means buyers with the full period available. `eligible_returns` counts those who bought again within that time.

Data adapted from Daqing Chen, [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository (2015), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
