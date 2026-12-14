# Data Quality Assessment

Before building the warehouse models, I checked the data in the Supabase `shop` schema to understand its condition and identify anything that could affect the analysis.

The checks covered missing values, duplicates, inconsistent statuses, unusual numerical values, dates, relationships between tables and a few financial comparisons.

The source contained seven tables with 7,565 records in total.

| Table | Records |
|---|---:|
| categories | 8 |
| customers | 310 |
| addresses | 465 |
| products | 48 |
| orders | 1,500 |
| order_items | 3,651 |
| payments | 1,583 |
| **Total** | **7,565** |

## What I found in the source data

### Missing values

Some columns had a noticeable number of missing values. The most obvious example was `addresses.postal_code`, which was empty for all 465 address records.

There were also missing email addresses and phone numbers in the customers table, as well as missing transaction references and payment dates in the payments table.

| Table | Column | Missing records |
|---|---|---:|
| addresses | postal_code | 465 |
| customers | email | 15 |
| customers | phone | 12 |
| payments | transaction_ref | 85 |
| payments | paid_at | 302 |
| products | cost_price | 5 |

I left these values as NULL instead of trying to fill them with information that wasn't available in the source. In the staging models, blank strings are also converted to NULL where appropriate.

### Duplicate values

I also checked for repeated values in columns that would normally be expected to identify records.

The customer data contained 10 groups of duplicate normalised email addresses, involving 20 records. In the payments table, the transaction reference `txn-duplicate-ref` appeared in seven records.

I didn't remove these records. A repeated email or transaction reference is worth investigating, but it does not automatically mean that the records themselves are duplicates. Removing them without checking could result in losing valid data.

### Numerical values that needed attention

A few numerical values did not look typical for an ordinary retail transaction.

- Five records in `order_items` had negative quantities.
- One order had a negative `total_amount` of -5,500.
- Fifteen orders had a total amount of zero.
- Five products had no recorded `cost_price`.

The negative order belonged to order ID 300. I also found that it had no successful payment record.

I kept the original values rather than changing them. Negative quantities and amounts could have a business explanation, such as returns or adjustments, but the source data alone wasn't enough to establish that.

### Order status values

The `orders` table used different spellings and capitalisation for the same completed status.

| Status in source | Records |
|---|---:|
| completed | 822 |
| Completed | 69 |
| COMPLETE | 68 |

I handled this in dbt using a seed called `order_status_mapping`. It maps these variations to a consistent `completed` value. Other status values are also normalised in the staging model.

### Payment records

The payment table contained four different statuses:

| Status | Records |
|---|---:|
| successful | 1,222 |
| failed | 217 |
| pending | 85 |
| refunded | 59 |
| **Total** | **1,583** |

I kept these statuses separate because they represent different payment outcomes. In particular, failed, pending and refunded transactions should not be treated as successful collections when calculating payment-based revenue.

### Date values

The date checks also picked up some values in the future:

- Six orders had future `order_date` values.
- Fifteen order item records had future `created_at` and `updated_at` timestamps.

The future timestamps observed were `2026-12-13 05:26:23+0100`.

I did not change these dates. They were retained as they appeared in the source and documented as anomalies.

## Financial checks

I wanted to check whether the financial values in the different tables agreed with one another. I therefore compared order totals with successful payment amounts, and order totals with the sum of their associated order items.

### Comparing orders with payments

Five orders had a successful payment amount that was 500 lower than the recorded order total.

| Order ID | Order total | Successful payment | Difference |
|---:|---:|---:|---:|
| 175 | 52,000.00 | 51,500.00 | 500.00 |
| 350 | 39,500.00 | 39,000.00 | 500.00 |
| 525 | 141,300.00 | 140,800.00 | 500.00 |
| 700 | 16,200.00 | 15,700.00 | 500.00 |
| 1050 | 71,600.00 | 71,100.00 | 500.00 |

Order 300 was another case worth noting because it had a negative total of -5,500 and no successful payment.

I left these differences unchanged. The source does not explain why the five payment amounts are lower, so I did not assume that either the order totals or payment amounts were incorrect.

### Comparing orders with order items

I also compared each order's recorded total with the sum of its order item values.

Two orders showed a difference of 1,500:

| Order ID | Difference |
|---:|---:|
| 600 | 1,500.00 |
| 1200 | 1,500.00 |

These discrepancies were kept separate from the payment differences because they involve a different comparison. They may need further investigation, but I did not make adjustments to the source values.

## Decisions made in the warehouse

During the modelling stage, I created two fact tables: `fact_order_items` and `fact_payments`. They serve different purposes, so it was important to be clear about which one to use for each analysis.

`fact_order_items` contains one row per order item. It is useful for analysing products, quantities, discounts and item-level sales values.

`fact_payments` contains one row per payment record. I used it for payment analysis and successful payment collection calculations because it captures the individual transactions and their statuses.

This distinction matters because an order can contain several items and can also have multiple payment records. Joining both fact tables directly on `order_id` can multiply rows and inflate totals if the different levels of detail are not accounted for.

For monthly payment collection analysis, I used successful payment records with a non-null `paid_at` value:

```sql
SUM(amount)
WHERE payment_status = 'successful'
  AND paid_at IS NOT NULL
```

This measures successful payment collections recorded in the warehouse. I have not treated it as net accounting revenue because refunded payments and other financial adjustments would need to be considered separately.

For product-level analysis, I used `fact_order_items`, applying payment qualification where required rather than directly summing payment amounts across order item rows.

## Transformations and testing

Most of the standardisation was done in the dbt staging models. This included trimming whitespace, converting status values to lowercase, turning blank strings into NULL and applying the order status mapping seed.

I deliberately did not attempt to correct every unusual value found during the audit. The aim was to make the data more consistent for analysis without silently changing information from the source.

I also added dbt tests to check the resulting models. These included:

- `not_null` checks for required fields.
- `unique` checks for key columns.
- `relationships` checks between related models.
- `accepted_values` checks for categorical fields.

All 27 dbt data tests passed.

## Final observations

There were missing values, repeated identifiers, inconsistent statuses and a number of numerical and financial differences that needed to be understood before analysis.

I handled these issues by standardising values where appropriate, retaining questionable source records and adding tests to validate the transformed models.

This means the warehouse provides a more consistent structure for analysis while still preserving visibility into the issues found in the original data.