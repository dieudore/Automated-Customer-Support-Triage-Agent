CREATE DATABASE IF NOT EXISTS support_triage;
USE support_triage;
CREATE TABLE IF NOT EXISTS tickets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_email VARCHAR(255) NOT NULL,
    inquiry_text TEXT NOT NULL,
    intent VARCHAR(50) NOT NULL,
    language VARCHAR(10) NOT NULL,
    urgency ENUM('low', 'medium', 'high', 'critical') NOT NULL,
    assigned_queue VARCHAR(100) NOT NULL,
    summary VARCHAR(255) NOT NULL,
    status ENUM('open', 'in_progress', 'resolved') DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_status_urgency (status, urgency),
    INDEX idx_assigned_queue (assigned_queue)
);