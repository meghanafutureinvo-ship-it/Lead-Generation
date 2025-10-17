CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(255) UNIQUE NOT NULL,
  phone VARCHAR(20),
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('accounts_manager','sales_manager','bda') NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO users (name, email, phone, password_hash, role) VALUES
('Aman Sharma', 'aman@example.com', '9898000001', '$pbkdf2-sha256$29000$J9rQmW.nb2t0g0yqYufM6w$yEJkq1p2bQ2w6vYcY6o3f0MiY8m8Jc9yTnqZQ8sG7vs', 'sales_manager'),
('Ritika Patel', 'ritika@example.com', '9898000002', '$pbkdf2-sha256$29000$J9rQmW.nb2t0g0yqYufM6w$yEJkq1p2bQ2w6vYcY6o3f0MiY8m8Jc9yTnqZQ8sG7vs', 'bda'),
('Rahul Joshi', 'rahul@example.com', '9898000003', '$pbkdf2-sha256$29000$J9rQmW.nb2t0g0yqYufM6w$yEJkq1p2bQ2w6vYcY6o3f0MiY8m8Jc9yTnqZQ8sG7vs', 'accounts_manager');
