-- Business Listings Dashboard database schema (no data rows)
-- Add your own listings through POST /api/listings/bulk, the dashboard import box, or the Django admin.
CREATE DATABASE IF NOT EXISTS business_dashboard CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE business_dashboard;

CREATE TABLE IF NOT EXISTS listing_master (
  id INT AUTO_INCREMENT PRIMARY KEY,
  business_name VARCHAR(255) NOT NULL,
  category VARCHAR(120) NOT NULL,
  city VARCHAR(120) NOT NULL,
  address VARCHAR(500) NOT NULL,
  phone VARCHAR(40) NULL,
  source VARCHAR(80) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_listing_business_name (business_name),
  INDEX ix_listing_category (category),
  INDEX ix_listing_city (city),
  INDEX ix_listing_source (source),
  INDEX ix_listing_city_category (city, category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
