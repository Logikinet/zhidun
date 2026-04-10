-- Database schema for Zhishen Dun

CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE risk_reports (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NULL,
    source_type VARCHAR(32) NOT NULL,
    filename VARCHAR(255) NULL,
    overall_risk VARCHAR(16) NOT NULL,
    summary TEXT NOT NULL,
    rule_hits JSON NOT NULL,
    ai_findings JSON NOT NULL,
    statistics JSON NOT NULL,
    original_preview TEXT NOT NULL,
    masked_preview TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_risk_reports_user FOREIGN KEY (user_id) REFERENCES users(id)
);
