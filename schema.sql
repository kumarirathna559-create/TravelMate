CREATE DATABASE IF NOT EXISTS tour;
USE tour;
CREATE TABLE places(id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(80), category VARCHAR(30), lat DOUBLE, lon DOUBLE, visit_min INT);
CREATE TABLE trips(id INT AUTO_INCREMENT PRIMARY KEY, route TEXT, total_min INT, created TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
-- Coordinates and visit times are approximate; verify before your demo
INSERT INTO places(name,category,lat,lon,visit_min) VALUES
('Secunderabad Station','start',17.4337,78.5016,0),
('Hyderabad Airport','start',17.2403,78.4294,0),
('Charminar','historical',17.3616,78.4747,60),
('Golconda Fort','historical',17.3833,78.4011,150),
('Salar Jung Museum','museum',17.3713,78.4804,120),
('Chowmahalla Palace','historical',17.3578,78.4717,90),
('Qutb Shahi Tombs','historical',17.3948,78.3949,90),
('Birla Mandir','religious',17.4062,78.4691,45),
('Hussain Sagar','nature',17.4239,78.4738,60),
('Nehru Zoological Park','nature',17.3507,78.4513,180);
