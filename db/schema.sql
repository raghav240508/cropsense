-- CropSense Full-Stack MySQL 8.0 Database Schema
-- Connects the Random Forest Crop ML Model (cropRF.pkl) & Web Application

CREATE DATABASE IF NOT EXISTS cropsense_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE cropsense_db;

-- 1. Users table (Farmer & Admin accounts with PBKDF2-HMAC-SHA256 hashes)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('farmer', 'admin') NOT NULL DEFAULT 'farmer',
    region VARCHAR(120) NOT NULL DEFAULT 'Hyderabad, Telangana',
    preferred_lang ENUM('en', 'te', 'hi') NOT NULL DEFAULT 'en',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_users_role (role)
) ENGINE=InnoDB;

-- 2. Persistent Auth Sessions table
CREATE TABLE IF NOT EXISTS sessions (
    token VARCHAR(96) PRIMARY KEY,
    user_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,
    CONSTRAINT fk_sessions_user
      FOREIGN KEY (user_id) REFERENCES users(id)
      ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. Crops Reference & Agronomy Guide (22 trained crop classes)
CREATE TABLE IF NOT EXISTS crops (
    id INT AUTO_INCREMENT PRIMARY KEY,
    crop_name VARCHAR(60) NOT NULL UNIQUE,
    season VARCHAR(80) NOT NULL,
    duration VARCHAR(80) NOT NULL,
    seed_rate VARCHAR(160) NOT NULL,
    spacing VARCHAR(80) NOT NULL,
    irrigation_method VARCHAR(200) NOT NULL,
    pest_management VARCHAR(240) NOT NULL,
    harvest_cue VARCHAR(220) NOT NULL,
    tech_category VARCHAR(40) NOT NULL,
    ideal_n DECIMAL(6,2) NOT NULL,
    ideal_p DECIMAL(6,2) NOT NULL,
    ideal_k DECIMAL(6,2) NOT NULL,
    ideal_temperature DECIMAL(6,2) NOT NULL,
    ideal_humidity DECIMAL(6,2) NOT NULL,
    ideal_ph DECIMAL(4,2) NOT NULL,
    ideal_rainfall DECIMAL(7,2) NOT NULL
) ENGINE=InnoDB;

-- 4. ML Predictions Log (every prediction from /predict or /api/predictions)
CREATE TABLE IF NOT EXISTS predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    user_email VARCHAR(160) NULL,
    nitrogen DECIMAL(6,2) NOT NULL,
    phosphorus DECIMAL(6,2) NOT NULL,
    potassium DECIMAL(6,2) NOT NULL,
    temperature DECIMAL(6,2) NOT NULL,
    humidity DECIMAL(6,2) NOT NULL,
    soil_ph DECIMAL(4,2) NOT NULL,
    rainfall DECIMAL(7,2) NOT NULL,
    predicted_crop VARCHAR(60) NOT NULL,
    confidence_score DECIMAL(6,4) NOT NULL,
    alternatives_json JSON NULL,
    warnings_json JSON NULL,
    input_source VARCHAR(40) NOT NULL DEFAULT 'manual',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_predictions_crop (predicted_crop),
    INDEX idx_predictions_user (user_email),
    INDEX idx_predictions_created (created_at),
    CONSTRAINT fk_predictions_user
      FOREIGN KEY (user_id) REFERENCES users(id)
      ON DELETE SET NULL
) ENGINE=InnoDB;

-- 5. Admin Live Crop Advisories / Statuses
CREATE TABLE IF NOT EXISTS crop_statuses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    crop_name VARCHAR(60) NOT NULL,
    health_status VARCHAR(60) NOT NULL DEFAULT 'Optimal',
    status_note TEXT NOT NULL,
    updated_by VARCHAR(160) NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 6. Admin Field Agronomy Teams
CREATE TABLE IF NOT EXISTS teams (
    id INT AUTO_INCREMENT PRIMARY KEY,
    team_name VARCHAR(120) NOT NULL,
    region VARCHAR(120) NOT NULL DEFAULT 'Telangana',
    lead_agronomist VARCHAR(120) NOT NULL DEFAULT 'Field Officer',
    active_status VARCHAR(40) NOT NULL DEFAULT 'Active',
    updated_by VARCHAR(160) NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 7. AI Agronomy Concierge Consultation History
CREATE TABLE IF NOT EXISTS ai_consultations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_email VARCHAR(160) NULL,
    crop_name VARCHAR(60) NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    engine VARCHAR(40) NOT NULL DEFAULT 'smart-engine',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_ai_crop (crop_name)
) ENGINE=InnoDB;
