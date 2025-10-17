CREATE TABLE leads (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(150) NOT NULL,
  email VARCHAR(255),
  phone VARCHAR(20),
  password_hash VARCHAR(255) DEFAULT NULL, -- if you're storing lead login credentials; hashed
  assigned_to INT NULL,                 -- FK to users.id
  status ENUM('new','in_progress','converted','lost')
  DEFAULT 'new',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE SET NULL
);
INSERT INTO leads (name, email, phone, assigned_to, status) VALUES
('Lead One','lead1@example.com','9876500001', 2, 'new'),
('Lead Two','lead2@example.com','9876500002', 1, 'in_progress');