USE tour;
ALTER TABLE places ADD famous TINYINT NOT NULL DEFAULT 0;
INSERT INTO places(name,category,lat,lon,visit_min,city) VALUES
('Vidhana Soudha','historical',12.9794,77.5907,30,'Bengaluru'),
('Bull Temple','religious',12.9429,77.5682,30,'Bengaluru'),
('Bannerghatta National Park','nature',12.8004,77.5775,210,'Bengaluru'),
('Commercial Street','shopping',12.9822,77.6083,90,'Bengaluru'),
('Valluvar Kottam','historical',13.0544,80.2417,45,'Chennai'),
('Guindy National Park','nature',13.0036,80.2293,120,'Chennai'),
('Elliot Beach','nature',12.9990,80.2718,60,'Chennai'),
('T. Nagar','shopping',13.0418,80.2341,120,'Chennai'),
('Parthasarathy Temple','religious',13.0539,80.2769,45,'Chennai'),
('Jaganmohan Art Gallery','museum',12.3069,76.6497,60,'Mysuru'),
('Rail Museum','museum',12.3152,76.6431,60,'Mysuru'),
('Karanji Lake','nature',12.3030,76.6736,60,'Mysuru'),
('Devaraja Market','shopping',12.3107,76.6519,60,'Mysuru'),
('Brindavan Gardens','nature',12.4216,76.5729,120,'Mysuru'),
('Santa Cruz Basilica','religious',9.9645,76.2428,30,'Kochi'),
('St. Francis Church','historical',9.9660,76.2412,30,'Kochi'),
('Jew Town','shopping',9.9590,76.2599,60,'Kochi'),
('Kerala Folklore Museum','museum',9.9381,76.3000,90,'Kochi'),
('Mangalavanam Bird Sanctuary','nature',9.9854,76.2745,45,'Kochi'),
('Aircraft Museum','museum',17.7179,83.3307,45,'Visakhapatnam'),
('Vizag Zoo','nature',17.7669,83.3439,150,'Visakhapatnam'),
('Rushikonda Beach','nature',17.7825,83.3850,90,'Visakhapatnam'),
('Thotlakonda','historical',17.8275,83.4097,60,'Visakhapatnam'),
('Visakha Museum','museum',17.7203,83.3350,60,'Visakhapatnam');
UPDATE places SET famous=1 WHERE name IN ('Charminar','Golconda Fort','Salar Jung Museum','Chowmahalla Palace','Hussain Sagar','Lalbagh Garden','Bangalore Palace','Cubbon Park','Vidhana Soudha','Marina Beach','Kapaleeshwarar Temple','Fort St. George','Government Museum','Mysore Palace','Chamundi Hills','Mysuru Zoo','Brindavan Gardens','Fort Kochi Beach','Mattancherry Palace','Paradesi Synagogue','RK Beach','Kailasagiri','Submarine Museum','Simhachalam Temple');
