-- Create the application database if it does not exist.
CREATE DATABASE IF NOT EXISTS phishtriage;

USE phishtriage;

-- Store registered user accounts.
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Store scans belonging to registered users.
CREATE TABLE IF NOT EXISTS scan_history (
    scan_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    url VARCHAR(2048) NOT NULL,
    prediction VARCHAR(20) NOT NULL,
    features_json JSON NOT NULL,
    scan_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
);