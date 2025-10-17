INSERT INTO users (name, email, phone, password_hash, role) VALUES
('Aman Sharma', 'aman@example.com', '9898000001', '$pbkdf2-sha256$29000$J9rQmW.nb2t0g0yqYufM6w$yEJkq1p2bQ2w6vYcY6o3f0MiY8m8Jc9yTnqZQ8sG7vs', 'sales_manager'),
('Ritika Patel', 'ritika@example.com', '9898000002', '$pbkdf2-sha256$29000$J9rQmW.nb2t0g0yqYufM6w$yEJkq1p2bQ2w6vYcY6o3f0MiY8m8Jc9yTnqZQ8sG7vs', 'bda'),
('Rahul Joshi', 'rahul@example.com', '9898000003', '$pbkdf2-sha256$29000$J9rQmW.nb2t0g0yqYufM6w$yEJkq1p2bQ2w6vYcY6o3f0MiY8m8Jc9yTnqZQ8sG7vs', 'accounts_manager');


INSERT INTO leads (name, email, phone, password_hash, assigned_to, status) VALUES
('Lead One','lead1@example.com','9876500001','$pbkdf2-sha256$29000$J9rQmW.nb2t0g0yqYufM6w$yEJkq1p2bQ2w6vYcY6o3f0MiY8m8Jc9yTnqZQ8sG7vs', 2, 'new'),
('Lead Two','lead2@example.com','9876500002','$pbkdf2-sha256$29000$J9rQmW.nb2t0g0yqYufM6w$yEJkq1p2bQ2w6vYcY6o3f0MiY8m8Jc9yTnqZQ8sG7vs', 1, 'contacted');

-- Sample payments
INSERT INTO payments (lead_id, amount_paid, balance_amount, notes) VALUES
(1, 500.00, 1500.00, 'Initial payment for onboarding'),
(2, 1000.00, 0.00, 'Full payment, closed deal');