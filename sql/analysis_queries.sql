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
with value_of_each_customer as (
    select dc.customer_id, dc.first_name, dc.last_name, sum(fp.amount) as customer_value
    from analytics.dim_customer dc
    left join analytics.fact_payments fp
    on dc.customer_key = fp.customer_key
    where lower(fp.payment_status) = 'successful'
    group by dc.customer_id, dc.first_name, dc.last_name
)

select customer_id, first_name, last_name, customer_value,
	case ntile(3) over (
        order by customer_value desc
        )
            when 1 then 'Gold'
            when 2 then 'Silver'
            when 3 then 'Bronze'
    end as customer_tier
from value_of_each_customer 
order by customer_value desc;


-- What is the payment success rate by payment method?

select fp.payment_method, count(*) filter(
	where fp.payment_status = 'successful'
) as successful_payment,
count(*) as total_payments,
round(count(*) filter (
	where fp.payment_status = 'successful') * 100 / nullif(count(*), 0), 2 ) as success_rate
from analytics.fact_payments fp
group by fp.payment_method
order by success_rate desc;


-- How many customers are new versus returning each month?

with customer_first_order as (
	 select
        foi.customer_key,
        dd.full_date as order_date,
        date_trunc('month', dd.full_date) as month,
        min(dd.full_date) over (
            partition by foi.customer_key
        ) as first_order_date
    from analytics.fact_order_items foi
    join analytics.dim_date dd
        on foi.order_date_key = dd.date_key
),
monthly_customer_activity as (
	select distinct 
		customer_key,
		month,
		date_trunc('month', first_order_date) as first_order_month
	from customer_first_order
)

select
	month,
	count(distinct customer_key) as total_customer,
	
	count(distinct customer_key) filter (
		where month = first_order_month
	) as new_customer,
	
	count(distinct customer_key) filter (
		where month > first_order_month
	) as returning_customer	
    
from monthly_customer_activity
group by month
order by month;
