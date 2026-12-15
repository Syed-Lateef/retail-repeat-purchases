# How many shoppers bought something again within 90 days?

## 1. The problem

An online shop wants to know how often a first sale leads to another purchase. The team looks at its sales records and asks **what percentage of customers came back within 90 days?**

Imagine two shoppers. One bought something in January. The other placed their first order on 2 December. The sales file ends on 9 December.

We can check a full 90 days for the January shopper. For the December shopper, we can see just seven days. If they haven't bought again by then, it's too early to say what they'll do over the next 83 days.

**How much does the answer change when every shopper gets the same amount of time to return?**

## 2. What's in the data?

The public [UCI Online Retail dataset](https://doi.org/10.24432/C5BW33) contains **541,909 invoice lines** from a UK online retailer between 1 December 2010 and 9 December 2011.

Each row describes one item on an invoice. An order with a mug, a notebook and a pen can take up three rows even though the shopper checked out once.

| Fields in the spreadsheet | What they tell us |
| --- | --- |
| `CustomerID` | Which purchases belong to the same shopper |
| `InvoiceNo`, `InvoiceDate` | Which order an item belongs to, when it was placed and whether the invoice was a cancellation |
| `Quantity`, `UnitPrice` | How many units were sold and how much each cost |
| `StockCode`, `Description`, `Country` | What the shopper bought and their country. These details aren't needed to count return visits. |

## 3. How I counted a repeat purchase

1. **Keep purchases we can trace.** I removed cancellations, rows without a customer ID and items with zero or negative quantity or price. That left 397,884 invoice lines.
2. **Count shopping days.** If someone placed two orders on Monday and another on Friday, Friday counts as their first return. I found 16,763 shopping days across 4,338 identified buyers.
3. **Compare two ways of counting.** First, include everyone and count the returns visible before the file ends. Then include only shoppers whose first recorded purchase left at least 90 days to observe them.
4. **Repeat for 30 and 60 days.** A shopper who comes back on the last day of each period still counts.

Even if the December shopper returned after three days, I left them out of the full 90-day group. Including only December shoppers who came back quickly would push the rate up unfairly.

## 4. What the code does

[analyse.py](analyse.py) reads the Excel file and makes one entry per shopper per shopping day. [cohorts.sql](cohorts.sql) finds each shopper's first two purchase dates and checks how much time remains before the file ends. Python then divides the number who returned by the number of shoppers included in each comparison.

<details>
<summary>Run the analysis on macOS or Linux</summary>

From the project folder, use Python 3.10 or newer. The first three commands create a separate Python environment and install the Excel reader. The last command runs the analysis.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python analyse.py
```

The script downloads and checks the public ZIP, saves it at `data/source.zip` and rebuilds the files in `results/`. For offline use, place the original ZIP there first. Only summary counts and rates are published.

</details>

## 5. What I found

Of the 4,338 shoppers, 968 first appeared too close to the end of the file to follow for 90 days. That left **3,370 shoppers**. Of those, **1,533 bought again within 90 days**.

**1,533 ÷ 3,370 = 45.49%**, or about 45 out of every 100 shoppers.

| Time to return | All buyers | Buyers with full period | Repeat buyers in that group | Repeat rate in that group |
| --- | ---: | ---: | ---: | ---: |
| 30 days | 18.72% | 4,086 | 778 | 19.04% |
| 60 days | 33.56% | 3,741 | 1,314 | 35.12% |
| 90 days | 42.21% | 3,370 | 1,533 | 45.49% |

![The gap between the two ways of counting grows from 0.32 percentage points at 30 days to 3.28 points at 90 days.](results/chart.svg)

**What should the shop report?** Show the 90-day rate alongside the number of shoppers who had the full 90 days. Mark newer shoppers as still being observed. The difference of 3.28 percentage points comes from changing who we count. It doesn't mean the shop improved customer loyalty.

The file starts in December 2010, so a shopper's first recorded order could be a repeat visit from an earlier year. Seasonal buying habits may also differ across groups. A later refund doesn't erase a purchase from this count.

[Compare the three periods](results/windows.csv) · [See counts by first purchase month](results/cohorts.csv) · [View the calculation summary](results/summary.json)

## Data credit

Chen, D. (2015). [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The tables and chart are derived from the original invoice lines.
