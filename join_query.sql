-- Join query combining customers, orders, order_items, products, and payments
-- Output columns per specification:
--   customer_name, product_name, quantity, price, payment_status, order_date, total_amount
-- Rules:
--   - customer_name = first_name || ' ' || last_name
--   - price = unit_price (before discount)
--   - total_amount = quantity * unit_price * (1 - discount)
--   - payment_status from payments table (one payment per order in our dataset)

SELECT
  c.first_name || ' ' || c.last_name AS customer_name,
  p.name AS product_name,
  oi.quantity AS quantity,
  oi.unit_price AS price,
  pay.status AS payment_status,
  o.order_date AS order_date,
  ROUND(oi.quantity * oi.unit_price * (1.0 - oi.discount), 2) AS total_amount
FROM orders AS o
JOIN customers AS c
  ON o.customer_id = c.id
JOIN order_items AS oi
  ON oi.order_id = o.id
JOIN products AS p
  ON oi.product_id = p.id
JOIN payments AS pay
  ON pay.order_id = o.id
-- Optional filters or ordering can be applied below, e.g.:
-- WHERE o.status IN ('shipped','delivered')
-- ORDER BY o.order_date DESC
;

