-- Payments table: track payments for leads with timestamp and balance
CREATE TABLE payments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  lead_id INT NOT NULL,
  amount_paid DECIMAL(12,2) NOT NULL DEFAULT 0,
  balance_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
  notes VARCHAR(500),
  payment_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE
);
INSERT INTO payments (lead_id, paid_amount, balance_amount) VALUES
(1, 500.00, 1500.00),
(2, 1000.00, 0.00);