from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


ANSWERS = {
    "Count premium customers by country from customers.": """
customers = pl.read_csv("/app/data/customers.csv", try_parse_dates=True)

result = (
    customers
    .filter(pl.col("is_premium"))
    .group_by("country")
    .agg(pl.len().alias("premium_customers"))
    .sort("premium_customers", descending=True)
)
""".strip(),
    "Compute total revenue and average discount_amount for completed orders grouped by channel from orders.": """
orders = pl.read_csv("/app/data/orders.csv", try_parse_dates=True)

result = (
    orders
    .filter(pl.col("status") == "completed")
    .group_by("channel")
    .agg(
        pl.col("amount").sum().alias("total_revenue"),
        pl.col("discount_amount").mean().alias("avg_discount_amount"),
    )
)
""".strip(),
    "Find the top 10 brands by average base_price among active products from products.": """
products = pl.read_csv("/app/data/products.csv", try_parse_dates=True)

result = (
    products
    .filter(pl.col("is_active"))
    .group_by("brand")
    .agg(pl.col("base_price").mean().alias("avg_base_price"))
    .sort("avg_base_price", descending=True)
    .head(10)
)
""".strip(),
    "Count events grouped by event_type and device from events.": """
events = pl.read_csv("/app/data/events.csv", try_parse_dates=True)

result = (
    events
    .group_by(["event_type", "device"])
    .agg(pl.len().alias("event_count"))
)
""".strip(),
    "Compute total quantity and gross sales per product_id from order_items where gross_sales = quantity * unit_price.": """
order_items = pl.read_csv("/app/data/order_items.csv", try_parse_dates=True)

result = (
    order_items
    .with_columns((pl.col("quantity") * pl.col("unit_price")).alias("gross_sales"))
    .group_by("product_id")
    .agg(
        pl.col("quantity").sum().alias("total_quantity"),
        pl.col("gross_sales").sum().alias("gross_sales"),
    )
)
""".strip(),
    "For each customer segment, compute completed order count, total revenue, and average order amount using customers and orders.": """
customers = pl.read_csv("/app/data/customers.csv", try_parse_dates=True)
orders = pl.read_csv("/app/data/orders.csv", try_parse_dates=True)

result = (
    orders
    .filter(pl.col("status") == "completed")
    .join(customers, on="customer_id", how="inner")
    .group_by("segment")
    .agg(
        pl.len().alias("completed_order_count"),
        pl.col("amount").sum().alias("total_revenue"),
        pl.col("amount").mean().alias("avg_order_amount"),
    )
)
""".strip(),
    "Compute net sales by category using order_items and products where net_sales = quantity * unit_price - item_discount.": """
order_items = pl.read_csv("/app/data/order_items.csv", try_parse_dates=True)
products = pl.read_csv("/app/data/products.csv", try_parse_dates=True)

result = (
    order_items
    .join(products.select(["product_id", "category"]), on="product_id", how="inner")
    .with_columns((pl.col("quantity") * pl.col("unit_price") - pl.col("item_discount")).alias("net_sales"))
    .group_by("category")
    .agg(pl.col("net_sales").sum().alias("net_sales"))
)
""".strip(),
    "Compute average number of sessions per customer grouped by is_premium using customers and events.": """
customers = pl.read_csv("/app/data/customers.csv", try_parse_dates=True)
events = pl.read_csv("/app/data/events.csv", try_parse_dates=True)

sessions_per_customer = (
    events
    .group_by("customer_id")
    .agg(pl.col("session_id").n_unique().alias("session_count"))
)

result = (
    customers
    .join(sessions_per_customer, on="customer_id", how="inner")
    .group_by("is_premium")
    .agg(pl.col("session_count").mean().alias("avg_sessions_per_customer"))
)
""".strip(),
    "Compute daily revenue for completed orders and a 7-day rolling average from orders.": """
orders = pl.read_csv("/app/data/orders.csv", try_parse_dates=True)

daily = (
    orders
    .filter(pl.col("status") == "completed")
    .with_columns(pl.col("order_date").dt.date().alias("day"))
    .group_by("day")
    .agg(pl.col("amount").sum().alias("daily_revenue"))
    .sort("day")
)

result = daily.with_columns(
    pl.col("daily_revenue").rolling_mean(window_size=7).alias("rolling_7d_avg_revenue")
)
""".strip(),
    "Find top 20 customers by lifetime_value with at least 5 completed orders using customers and orders.": """
customers = pl.read_csv("/app/data/customers.csv", try_parse_dates=True)
orders = pl.read_csv("/app/data/orders.csv", try_parse_dates=True)

qualified = (
    orders
    .filter(pl.col("status") == "completed")
    .group_by("customer_id")
    .agg(pl.len().alias("completed_order_count"))
    .filter(pl.col("completed_order_count") >= 5)
)

result = (
    qualified
    .join(customers.select(["customer_id", "lifetime_value"]), on="customer_id", how="inner")
    .sort("lifetime_value", descending=True)
    .head(20)
)
""".strip(),
    "Compute brand share of quantity sold within each category using products and order_items.": """
products = pl.read_csv("/app/data/products.csv", try_parse_dates=True)
order_items = pl.read_csv("/app/data/order_items.csv", try_parse_dates=True)

brand_qty = (
    order_items
    .join(products.select(["product_id", "category", "brand"]), on="product_id", how="inner")
    .group_by(["category", "brand"])
    .agg(pl.col("quantity").sum().alias("brand_quantity"))
)

category_qty = (
    brand_qty
    .group_by("category")
    .agg(pl.col("brand_quantity").sum().alias("category_quantity"))
)

result = (
    brand_qty
    .join(category_qty, on="category", how="inner")
    .with_columns(
        (pl.col("brand_quantity") / pl.col("category_quantity")).alias("brand_share")
    )
)
""".strip(),
    "Compute time difference in seconds between consecutive events per customer from events.": """
events = pl.read_csv("/app/data/events.csv", try_parse_dates=True)

result = (
    events
    .sort(["customer_id", "event_time"])
    .with_columns(
        (
            pl.col("event_time").cast(pl.Int64).diff().over("customer_id") / 1_000_000
        ).alias("seconds_since_previous_event")
    )
)
""".strip(),
    "Compute conversion rate per country as customers with completed orders divided by customers with events using customers, orders, and events.": """
customers = pl.read_csv("/app/data/customers.csv", try_parse_dates=True)
orders = pl.read_csv("/app/data/orders.csv", try_parse_dates=True)
events = pl.read_csv("/app/data/events.csv", try_parse_dates=True)

customers_with_orders = (
    orders
    .filter(pl.col("status") == "completed")
    .select("customer_id")
    .unique()
    .join(customers.select(["customer_id", "country"]), on="customer_id", how="inner")
    .group_by("country")
    .agg(pl.len().alias("customers_with_completed_orders"))
)

customers_with_events = (
    events
    .select("customer_id")
    .unique()
    .join(customers.select(["customer_id", "country"]), on="customer_id", how="inner")
    .group_by("country")
    .agg(pl.len().alias("customers_with_events"))
)

result = (
    customers_with_orders
    .join(customers_with_events, on="country", how="inner")
    .with_columns(
        (
            pl.col("customers_with_completed_orders") / pl.col("customers_with_events")
        ).alias("conversion_rate")
    )
)
""".strip(),
    "Find top 3 products by net sales within each category using products and order_items.": """
products = pl.read_csv("/app/data/products.csv", try_parse_dates=True)
order_items = pl.read_csv("/app/data/order_items.csv", try_parse_dates=True)

sales = (
    order_items
    .join(products.select(["product_id", "category"]), on="product_id", how="inner")
    .with_columns((pl.col("quantity") * pl.col("unit_price") - pl.col("item_discount")).alias("net_sales"))
    .group_by(["category", "product_id"])
    .agg(pl.col("net_sales").sum().alias("net_sales"))
)

result = (
    sales
    .with_columns(
        pl.col("net_sales").rank("dense", descending=True).over("category").alias("rank_in_category")
    )
    .filter(pl.col("rank_in_category") <= 3)
    .sort(["category", "rank_in_category", "product_id"])
)
""".strip(),
    "Compute median order amount and 90th percentile payment_delay_days per segment and month using customers and orders.": """
customers = pl.read_csv("/app/data/customers.csv", try_parse_dates=True)
orders = pl.read_csv("/app/data/orders.csv", try_parse_dates=True)

result = (
    orders
    .join(customers.select(["customer_id", "segment"]), on="customer_id", how="inner")
    .with_columns(pl.col("order_date").dt.truncate("1mo").alias("month"))
    .group_by(["segment", "month"])
    .agg(
        pl.col("amount").median().alias("median_order_amount"),
        pl.col("payment_delay_days").quantile(0.9).alias("p90_payment_delay_days"),
    )
)
""".strip(),
}


@app.get("/")
def root():
    return {"status": "ok", "questions": len(ANSWERS)}

class ChatRequest(BaseModel):
    message: str
    schema: dict

class ChatResponse(BaseModel):
    response: str

@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    code = ANSWERS.get(payload.message)
    if code is None:
        return ChatResponse(response = "import polars as pl; \n PROUT")
    return ChatResponse(response=code)