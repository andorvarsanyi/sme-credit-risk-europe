# About the data

The lender, its clients and loans are **invented**. [`scripts/generate_data.py`](../scripts/generate_data.py) creates all files with a fixed random seed.

## Files in `raw/`

| File | One row is | Rows |
|---|---|---|
| `loans.csv` | one loan with what the lender knew when it was granted | 26,135 |
| `events.csv` | one loan that paid late, defaulted or was repaid early | 5,155 |
| `countries.csv` | one country | 10 |

`model/` holds the cleaned tables for Power BI as Parquet files, including the probability from the scorecard.

## Errors put in on purpose, and how they are handled

| Error | Rows | Treatment |
|---|---|---|
| Loans exported twice | 120 | duplicates removed |
| Test entries with an amount of 1 euro | 15 | removed |
| Interest rates with a decimal comma | all | converted |
| Sector names in capitals | about 1.5% | one spelling |
| Country codes in small letters with a space | about 1% | one spelling |

## Patterns built in on purpose

* The risk of a loan depends on debt, interest cover, late payments, age and size of the firm, sector and country.
* The current grade uses only size, age and debt, plus noise. It ignores late payments and interest cover.
* The margin depends on the grade and on security, but not on the sector.
* Defaults rise from the middle of 2022, most of all in construction and hospitality. There is a small bump in 2020.
* Few loans default in the first months. The risk is highest after one to two years.
* Most defaults show a late payment one to four months before. Some late loans recover.
* Secured loans lose much less when they default.

## Assumptions

The lender's cost of money per year (0.4% to 3.4%), the price list by grade, running costs of 0.8% of the balance per year and the share lost at default are assumptions. They are not taken from a real bank.
