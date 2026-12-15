"""Idempotently load the standard Olist CSV extract into ReturnIQ schemas."""
import argparse
import os
from pathlib import Path

import psycopg2

FILES = {
    "orders": "olist_orders_dataset.csv", "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv", "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv", "products": "olist_products_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv", "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

TRANSFORM = """
TRUNCATE staging.orders, staging.order_items, staging.payments, staging.customers,
 staging.sellers, staging.products, staging.reviews, staging.geolocation;
INSERT INTO staging.customers SELECT customer_id, customer_unique_id, NULLIF(customer_zip_code_prefix,'')::int, customer_city, customer_state FROM raw_olist.customers;
INSERT INTO staging.sellers SELECT seller_id, NULLIF(seller_zip_code_prefix,'')::int, seller_city, seller_state FROM raw_olist.sellers;
INSERT INTO staging.products SELECT p.product_id,p.product_category_name,t.product_category_name_english,NULLIF(p.product_weight_g,'')::numeric,NULLIF(p.product_length_cm,'')::numeric,NULLIF(p.product_height_cm,'')::numeric,NULLIF(p.product_width_cm,'')::numeric FROM raw_olist.products p LEFT JOIN raw_olist.category_translation t USING(product_category_name);
INSERT INTO staging.orders SELECT order_id,customer_id,order_status,NULLIF(order_purchase_timestamp,'')::timestamp,NULLIF(order_approved_at,'')::timestamp,NULLIF(order_delivered_carrier_date,'')::timestamp,NULLIF(order_delivered_customer_date,'')::timestamp,NULLIF(order_estimated_delivery_date,'')::timestamp FROM raw_olist.orders;
INSERT INTO staging.order_items SELECT order_id,NULLIF(order_item_id,'')::int,product_id,seller_id,NULLIF(shipping_limit_date,'')::timestamp,NULLIF(price,'')::numeric(14,2),NULLIF(freight_value,'')::numeric(14,2) FROM raw_olist.order_items;
INSERT INTO staging.payments SELECT order_id,NULLIF(payment_sequential,'')::int,payment_type,NULLIF(payment_installments,'')::int,NULLIF(payment_value,'')::numeric(14,2) FROM raw_olist.payments;
INSERT INTO staging.reviews SELECT review_id,order_id,NULLIF(review_score,'')::int,review_comment_title,review_comment_message,NULLIF(review_creation_date,'')::timestamp,NULLIF(review_answer_timestamp,'')::timestamp FROM raw_olist.reviews;
INSERT INTO staging.geolocation SELECT NULLIF(geolocation_zip_code_prefix,'')::int,NULLIF(geolocation_lat,'')::numeric,NULLIF(geolocation_lng,'')::numeric,geolocation_city,geolocation_state FROM raw_olist.geolocation;
INSERT INTO core.customers SELECT * FROM staging.customers ON CONFLICT(customer_id) DO UPDATE SET customer_unique_id=EXCLUDED.customer_unique_id,zip_prefix=EXCLUDED.zip_prefix,city=EXCLUDED.city,state=EXCLUDED.state;
INSERT INTO core.sellers SELECT * FROM staging.sellers ON CONFLICT(seller_id) DO UPDATE SET zip_prefix=EXCLUDED.zip_prefix,city=EXCLUDED.city,state=EXCLUDED.state;
INSERT INTO core.products SELECT * FROM staging.products ON CONFLICT(product_id) DO UPDATE SET category_name_pt=EXCLUDED.category_name_pt,category_name_en=EXCLUDED.category_name_en,weight_g=EXCLUDED.weight_g,length_cm=EXCLUDED.length_cm,height_cm=EXCLUDED.height_cm,width_cm=EXCLUDED.width_cm;
INSERT INTO core.orders SELECT * FROM staging.orders ON CONFLICT(order_id) DO UPDATE SET customer_id=EXCLUDED.customer_id,order_status=EXCLUDED.order_status,purchased_at=EXCLUDED.purchased_at,approved_at=EXCLUDED.approved_at,delivered_carrier_at=EXCLUDED.delivered_carrier_at,delivered_at=EXCLUDED.delivered_at,estimated_delivery_at=EXCLUDED.estimated_delivery_at;
INSERT INTO core.order_items SELECT * FROM staging.order_items ON CONFLICT(order_id,order_item_id) DO UPDATE SET product_id=EXCLUDED.product_id,seller_id=EXCLUDED.seller_id,shipping_limit_at=EXCLUDED.shipping_limit_at,price=EXCLUDED.price,freight_value=EXCLUDED.freight_value;
INSERT INTO core.payments SELECT * FROM staging.payments ON CONFLICT(order_id,payment_sequential) DO UPDATE SET payment_type=EXCLUDED.payment_type,payment_installments=EXCLUDED.payment_installments,payment_value=EXCLUDED.payment_value;
INSERT INTO core.reviews SELECT * FROM staging.reviews ON CONFLICT(review_id,order_id) DO UPDATE SET review_score=EXCLUDED.review_score,review_title=EXCLUDED.review_title,review_message=EXCLUDED.review_message,created_at=EXCLUDED.created_at,answered_at=EXCLUDED.answered_at;
TRUNCATE core.geolocation; INSERT INTO core.geolocation SELECT * FROM staging.geolocation;
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data/raw")
    ap.add_argument("--database-url", default=os.getenv("DATABASE_URL", "postgresql://32kis@localhost:55432/returniq_demo"))
    args = ap.parse_args(); folder = Path(args.data_dir)
    missing = [name for name in FILES.values() if not (folder / name).is_file()]
    if missing:
        raise SystemExit("Missing Olist CSVs in %s: %s" % (folder, ", ".join(missing)))
    with psycopg2.connect(args.database_url, connect_timeout=10, options="-c lock_timeout=15000 -c statement_timeout=600000") as conn:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE raw_olist.orders,raw_olist.order_items,raw_olist.payments,raw_olist.customers,raw_olist.sellers,raw_olist.products,raw_olist.reviews,raw_olist.geolocation,raw_olist.category_translation")
            for table, filename in FILES.items():
                with (folder / filename).open("r", encoding="utf-8") as handle:
                    cur.copy_expert(f"COPY raw_olist.{table} FROM STDIN WITH (FORMAT csv, HEADER true)", handle)
            cur.execute(TRANSFORM)
            cur.execute("SELECT (SELECT count(*) FROM core.orders),(SELECT count(*) FROM core.order_items),(SELECT count(*) FROM core.payments),(SELECT count(*) FROM core.customers)")
            print("Loaded orders=%s items=%s payments=%s customers=%s" % cur.fetchone())

if __name__ == "__main__": main()
