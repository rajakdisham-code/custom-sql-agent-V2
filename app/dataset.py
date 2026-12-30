"""Everything that depends on the dataset lives here.

To use another dataset, edit this file, then rebuild the database:
    python -m app.database.setup_db
"""

# A zip of CSV files, relative to the project folder.
ARCHIVE = "archive.zip"

# Table name = CSV file name without these parts.
REMOVE_FROM_NAMES = ["olist_", "_dataset"]

# CSV files not to load. Geolocation is about a million rows of coordinates.
SKIP_FILES = ["olist_geolocation_dataset.csv"]

# (table, column, referenced table, referenced column)
FOREIGN_KEYS = [
    ("orders", "customer_id", "customers", "customer_id"),
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "product_id"),
    ("order_items", "seller_id", "sellers", "seller_id"),
    ("order_payments", "order_id", "orders", "order_id"),
    ("order_reviews", "order_id", "orders", "order_id"),
    ("products", "product_category_name",
     "product_category_name_translation", "product_category_name"),
]

# Facts the column names don't show. They are added to the model's prompt.
NOTES = """
- customers.customer_id is new for every order. customer_unique_id identifies a person.
- Category names are in Portuguese. For English names, join product_category_name_translation.
- Item revenue is order_items.price. Money actually paid is order_payments.payment_value.
- City names are lowercase without accents, e.g. 'sao paulo'. States are codes, e.g. 'SP'.
""".strip()

# (question, correct SQL) pairs used by evaluate.py
EVAL_CASES = [
    ("How many orders are there?",
     "SELECT COUNT(*) FROM orders"),
    ("How many orders have the status delivered?",
     "SELECT COUNT(*) FROM orders WHERE order_status = 'delivered'"),
    ("How many customer records are from the city sao paulo?",
     "SELECT COUNT(*) FROM customers WHERE customer_city = 'sao paulo'"),
    ("Which payment type is used most often?",
     "SELECT payment_type FROM order_payments "
     "GROUP BY payment_type ORDER BY COUNT(*) DESC LIMIT 1"),
    ("What is the average review score?",
     "SELECT AVG(review_score) FROM order_reviews"),
    ("What is the total payment value of all orders?",
     "SELECT SUM(payment_value) FROM order_payments"),
    ("Which 5 states have the most sellers? Show each state and its count.",
     "SELECT seller_state, COUNT(*) FROM sellers "
     "GROUP BY seller_state ORDER BY COUNT(*) DESC LIMIT 5"),
    ("What are the top 3 product categories in English by number of items "
     "sold? Show the count.",
     "SELECT t.product_category_name_english, COUNT(*) FROM order_items i "
     "JOIN products p ON p.product_id = i.product_id "
     "JOIN product_category_name_translation t "
     "ON t.product_category_name = p.product_category_name "
     "GROUP BY t.product_category_name_english "
     "ORDER BY COUNT(*) DESC LIMIT 3"),
]

# Extra questions, never used to adjust the prompt. Keep it that way, so that
# their score stays an honest measure.
HOLDOUT_CASES = [
    ("How many sellers are there?",
     "SELECT COUNT(*) FROM sellers"),
    ("How many products are there?",
     "SELECT COUNT(*) FROM products"),
    ("How many orders have the status canceled?",
     "SELECT COUNT(*) FROM orders WHERE order_status = 'canceled'"),
    ("How many unique people are among the customers?",
     "SELECT COUNT(DISTINCT customer_unique_id) FROM customers"),
    ("How many customer records are from the state SP?",
     "SELECT COUNT(*) FROM customers WHERE customer_state = 'SP'"),
    ("How many sellers are in the city curitiba?",
     "SELECT COUNT(*) FROM sellers WHERE seller_city = 'curitiba'"),
    ("What is the highest item price?",
     "SELECT MAX(price) FROM order_items"),
    ("What is the average item price?",
     "SELECT AVG(price) FROM order_items"),
    ("What is the total freight value of all order items?",
     "SELECT SUM(freight_value) FROM order_items"),
    ("How many reviews have a score of 5?",
     "SELECT COUNT(*) FROM order_reviews WHERE review_score = 5"),
    ("How many reviews have a score of 1 or 2?",
     "SELECT COUNT(*) FROM order_reviews WHERE review_score IN (1, 2)"),
    ("How many payments were made by boleto?",
     "SELECT COUNT(*) FROM order_payments WHERE payment_type = 'boleto'"),
    ("What is the largest number of payment installments?",
     "SELECT MAX(payment_installments) FROM order_payments"),
    ("How many orders were purchased in the year 2017?",
     "SELECT COUNT(*) FROM orders "
     "WHERE order_purchase_timestamp LIKE '2017%'"),
    ("How many orders have no delivery date to the customer?",
     "SELECT COUNT(*) FROM orders "
     "WHERE order_delivered_customer_date IS NULL"),
    ("Show the number of orders for each order status.",
     "SELECT order_status, COUNT(*) FROM orders GROUP BY order_status"),
    ("Show the total payment value for each payment type.",
     "SELECT payment_type, SUM(payment_value) FROM order_payments "
     "GROUP BY payment_type"),
    ("Show the number of reviews for each review score.",
     "SELECT review_score, COUNT(*) FROM order_reviews "
     "GROUP BY review_score"),
    ("Which 3 cities have the most customer records? Show the counts.",
     "SELECT customer_city, COUNT(*) FROM customers "
     "GROUP BY customer_city ORDER BY COUNT(*) DESC LIMIT 3"),
    ("Which seller id sold the most items? Show the item count.",
     "SELECT seller_id, COUNT(*) FROM order_items "
     "GROUP BY seller_id ORDER BY COUNT(*) DESC LIMIT 1"),
    ("What is the total item revenue from sellers in the state SP?",
     "SELECT SUM(i.price) FROM order_items i "
     "JOIN sellers s ON s.seller_id = i.seller_id "
     "WHERE s.seller_state = 'SP'"),
    ("How many orders were placed by customers in the state RJ?",
     "SELECT COUNT(*) FROM orders o "
     "JOIN customers c ON c.customer_id = o.customer_id "
     "WHERE c.customer_state = 'RJ'"),
    ("What is the average review score of delivered orders?",
     "SELECT AVG(r.review_score) FROM order_reviews r "
     "JOIN orders o ON o.order_id = r.order_id "
     "WHERE o.order_status = 'delivered'"),
    ("What is the total payment value of canceled orders?",
     "SELECT SUM(p.payment_value) FROM order_payments p "
     "JOIN orders o ON o.order_id = p.order_id "
     "WHERE o.order_status = 'canceled'"),
    ("How many items were sold in the product category perfumaria?",
     "SELECT COUNT(*) FROM order_items i "
     "JOIN products p ON p.product_id = i.product_id "
     "WHERE p.product_category_name = 'perfumaria'"),
    ("How many products are in the English category toys?",
     "SELECT COUNT(*) FROM products p "
     "JOIN product_category_name_translation t "
     "ON t.product_category_name = p.product_category_name "
     "WHERE t.product_category_name_english = 'toys'"),
    ("Which 5 customer states have the most orders? Show the counts.",
     "SELECT c.customer_state, COUNT(*) FROM orders o "
     "JOIN customers c ON c.customer_id = o.customer_id "
     "GROUP BY c.customer_state ORDER BY COUNT(*) DESC LIMIT 5"),
    ("Which 3 seller states have the highest total item revenue? "
     "Show the revenue.",
     "SELECT s.seller_state, SUM(i.price) FROM order_items i "
     "JOIN sellers s ON s.seller_id = i.seller_id "
     "GROUP BY s.seller_state ORDER BY SUM(i.price) DESC LIMIT 3"),
    ("Which 3 English product categories have the highest total item "
     "revenue? Show the revenue.",
     "SELECT t.product_category_name_english, SUM(i.price) "
     "FROM order_items i "
     "JOIN products p ON p.product_id = i.product_id "
     "JOIN product_category_name_translation t "
     "ON t.product_category_name = p.product_category_name "
     "GROUP BY t.product_category_name_english "
     "ORDER BY SUM(i.price) DESC LIMIT 3"),
    ("How many orders contain more than one item?",
     "SELECT COUNT(*) FROM (SELECT order_id FROM order_items "
     "GROUP BY order_id HAVING COUNT(*) > 1)"),
    ("How many people have placed more than one order?",
     "SELECT COUNT(*) FROM (SELECT c.customer_unique_id FROM orders o "
     "JOIN customers c ON c.customer_id = o.customer_id "
     "GROUP BY c.customer_unique_id HAVING COUNT(*) > 1)"),
    ("How many orders were delivered to the customer after the estimated "
     "delivery date?",
     "SELECT COUNT(*) FROM orders "
     "WHERE order_delivered_customer_date > order_estimated_delivery_date"),
]
