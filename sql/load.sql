-- Milestone 1b: load the 9 Olist CSVs. Run from the PROJECT ROOT (paths are relative):
--   psql -U postgres -h localhost -d olist -v ON_ERROR_STOP=1 -f sql/load.sql
-- Parents first, children after (foreign keys require the parent row to exist).
-- Olist writes empty values as "" (quoted). PostgreSQL reads that as an empty
-- STRING, not NULL, so FORCE_NULL lists the columns whose "" must become NULL.

SET search_path TO olist;

TRUNCATE order_reviews, order_payments, order_items, orders,
         products, sellers, customers, geolocation,
         product_category_name_translation;

\copy customers FROM 'data/olist_customers_dataset.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8', FORCE_NULL (customer_zip_code_prefix, customer_city, customer_state))
\copy sellers FROM 'data/olist_sellers_dataset.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8', FORCE_NULL (seller_zip_code_prefix, seller_city, seller_state))
\copy products FROM 'data/olist_products_dataset.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8', FORCE_NULL (product_category_name, product_name_lenght, product_description_lenght, product_photos_qty, product_weight_g, product_length_cm, product_height_cm, product_width_cm))
\copy product_category_name_translation FROM 'data/product_category_name_translation.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy geolocation FROM 'data/olist_geolocation_dataset.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8', FORCE_NULL (geolocation_zip_code_prefix, geolocation_lat, geolocation_lng, geolocation_city, geolocation_state))
\copy orders FROM 'data/olist_orders_dataset.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8', FORCE_NULL (order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date))
\copy order_items FROM 'data/olist_order_items_dataset.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8', FORCE_NULL (shipping_limit_date, price, freight_value))
\copy order_payments FROM 'data/olist_order_payments_dataset.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8', FORCE_NULL (payment_type, payment_installments, payment_value))
\copy order_reviews FROM 'data/olist_order_reviews_dataset.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8', FORCE_NULL (review_score, review_comment_title, review_comment_message, review_creation_date, review_answer_timestamp))
