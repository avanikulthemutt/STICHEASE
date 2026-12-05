-- Run this once in MySQL Workbench against the Stitchease database.
USE stitchease;

ALTER TABLE custom_orders
ADD COLUMN payment_confirmation_sent_at DATETIME NULL;

-- Confirm that the column was added:
DESCRIBE custom_orders;
