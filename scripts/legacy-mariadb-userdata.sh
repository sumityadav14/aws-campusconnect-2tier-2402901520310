#!/bin/bash
set -e

# === REPLACE <LEGACY_DB_PASSWORD> BEFORE PASTING INTO EC2 USER DATA (NEVER COMMIT PASSWORD TO GITHUB) ===
LEGACY_DB_PASSWORD="<LEGACY_DB_PASSWORD>"
# =======================================================================================================

dnf update -y
dnf install -y mariadb105-server

# Allow remote connections from DMS replication instance on port 3306
mkdir -p /etc/my.cnf.d
cat <<EOF >/etc/my.cnf.d/99-dms.cnf
[mysqld]
bind-address = 0.0.0.0
EOF

systemctl enable --now mariadb

mysql <<EOF
CREATE DATABASE IF NOT EXISTS studentdb;
CREATE USER IF NOT EXISTS 'dms'@'%' IDENTIFIED BY '${LEGACY_DB_PASSWORD}';
GRANT ALL PRIVILEGES ON studentdb.* TO 'dms'@'%';
FLUSH PRIVILEGES;

USE studentdb;
CREATE TABLE IF NOT EXISTS students (
  id INT AUTO_INCREMENT PRIMARY KEY,
  roll_no VARCHAR(32) NOT NULL,
  name VARCHAR(100) NOT NULL,
  branch VARCHAR(50) NOT NULL,
  email VARCHAR(120) NOT NULL,
  photo_filename VARCHAR(255) DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO students (roll_no, name, branch, email) VALUES
('2402901520101', 'Aarav Sharma', 'CSE', 'aarav.sharma@abesit.edu'),
('2402901520102', 'Ananya Verma', 'CSE', 'ananya.verma@abesit.edu'),
('2402901520103', 'Rohan Gupta', 'IT', 'rohan.gupta@abesit.edu'),
('2402901520104', 'Priya Singh', 'CSE', 'priya.singh@abesit.edu'),
('2402901520105', 'Kabir Mehta', 'ECE', 'kabir.mehta@abesit.edu'),
('2402901520106', 'Sneha Patel', 'IT', 'sneha.patel@abesit.edu'),
('2402901520107', 'Vikram Joshi', 'CSE', 'vikram.joshi@abesit.edu'),
('2402901520108', 'Neha Tiwari', 'AI-ML', 'neha.tiwari@abesit.edu'),
('2402901520109', 'Arjun Nair', 'CSE', 'arjun.nair@abesit.edu'),
('2402901520110', 'Ishita Roy', 'AI-ML', 'ishita.roy@abesit.edu'),
('2402901520111', 'Karan Malhotra', 'ECE', 'karan.malhotra@abesit.edu'),
('2402901520112', 'Pooja Mishra', 'CSE', 'pooja.mishra@abesit.edu'),
('2402901520113', 'Aditya Kumar', 'IT', 'aditya.kumar@abesit.edu'),
('2402901520114', 'Meera Iyer', 'AI-ML', 'meera.iyer@abesit.edu'),
('2402901520115', 'Siddharth Rao', 'CSE', 'siddharth.rao@abesit.edu'),
('2402901520116', 'Kavya Saxena', 'IT', 'kavya.saxena@abesit.edu'),
('2402901520117', 'Rahul Chauhan', 'CSE', 'rahul.chauhan@abesit.edu'),
('2402901520118', 'Divya Agarwal', 'ECE', 'divya.agarwal@abesit.edu'),
('2402901520119', 'Nikhil Dubey', 'AI-ML', 'nikhil.dubey@abesit.edu'),
('2402901520120', 'Tanvi Bansal', 'CSE', 'tanvi.bansal@abesit.edu');
EOF
