-- What is the monthly revenue, and how does it compare with the previous month? (CTE + LAG)

with monthly_revenue as (
    select
        date_trunc('month', p.paid_at) as month,
        sum(p.amount) as revenue
    from analytics.fact_payments p
    where lower(p.payment_status) = 'successful'
      and p.paid_at is not null
    group by 1
),

revenue_with_lag as (
    select
        month,
        revenue,
        lag(revenue) over (order by month) as previous_month_revenue
    from monthly_revenue
)

select
    month,
    revenue,
    previous_month_revenue,
    case
        when previous_month_revenue is null
             or previous_month_revenue = 0 then null
        else round((revenue - previous_month_revenue) / previous_month_revenue * 100, 2)
    end as revenue_change_percentage
from revenue_with_lag
order by month;



-- What are the top 5 products by revenue within each category? (window function ranking)

with product_revenue as (
    select dp.product_id, dp.product_key, dp.product_name, dp.category_name, sum(oi.line_total) as revenue
    from analytics.dim_product dp
    join analytics.fact_order_items oi
    on dp.product_key = oi.product_key
    join analytics.fact_payments p
    on oi.order_id = p.order_id
    where exists (
        select 1
        from analytics.fact_payments p
        where p.order_id = oi.order_id
          and lower(p.payment_status) = 'successful'
    )
    group by dp.product_id, dp.product_key, dp.product_name, dp.category_name
),
    product_revenue_ranked as (
    select
        product_id,
        product_key,
        category_name,
        revenue,
        row_number() over (PARTITION BY category_name order by revenue desc) as revenue_rank
    from product_revenue
)

select
    product_id,
    product_key,
    category_name,
    revenue,
    revenue_rank
from product_revenue_ranked
where revenue_rank <= 5
order by category_name, revenue_rank;




-- What is each customer's lifetime value, and which tier (Gold, Silver, Bronze) are they in? (CASE or NTILE)






















-- What is the payment success rate by payment method?
















-- How many customers are new versus returning each month?
