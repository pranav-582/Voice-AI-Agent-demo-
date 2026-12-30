-- Mock data. Every person is invented and every phone number is fake.
-- %(day)s is "tomorrow" in India, worked out in Python when the data is reset.
INSERT INTO technicians (id, name) VALUES (1, 'Arjun'), (2, 'Bilal'), (3, 'Chitra');

INSERT INTO customers (id, name, phone, address, language) VALUES
    (1,  'Asha Verma',     '+91-00000-00001', '12 Lake Road',       'en'),
    (2,  'Rohan Mehta',    '+91-00000-00002', '4 Station Road',     'en'),
    (3,  'Sunita Rao',     '+91-00000-00003', '88 Park Street',     'en'),
    (4,  'Imran Khan',     '+91-00000-00004', '7 Rose Lane',        'hi'),
    (5,  'Neha Joshi',     '+91-00000-00005', '31 Hill View',       'en'),
    (6,  'David Thomas',   '+91-00000-00006', '9 Church Road',      'en'),
    (7,  'Kavita Singh',   '+91-00000-00007', '55 Green Avenue',    'en'),
    (8,  'Ramesh Gupta',   '+91-00000-00008', '20 Gandhi Marg',     'hi'),
    (9,  'Pooja Nair',     '+91-00000-00009', '3 Temple Street',    'en'),
    (10, 'Suresh Yadav',   '+91-00000-00010', '61 Market Road',     'en'),
    (11, 'Meena Kumari',   '+91-00000-00011', '14 School Lane',     'hi'),
    (12, 'Farhan Ali',     '+91-00000-00012', '27 River Road',      'en'),
    (13, 'Lata Desai',     '+91-00000-00013', '40 Garden Street',   'en'),
    (14, 'George Mathew',  '+91-00000-00014', '6 Library Road',     'en');

INSERT INTO visits (id, customer_id, visit_date, appliance) VALUES
    (1, 1, %(day)s, 'washing machine'), (2, 2, %(day)s, 'refrigerator'),
    (3, 3, %(day)s, 'microwave'),       (4, 4, %(day)s, 'air conditioner'),
    (5, 5, %(day)s, 'water purifier'),  (6, 6, %(day)s, 'refrigerator'),
    (7, 7, %(day)s, 'microwave'),       (8, 8, %(day)s, 'washing machine'),
    (9, 9, %(day)s, 'air conditioner'), (10, 10, %(day)s, 'geyser');
ALTER TABLE visits ALTER COLUMN id RESTART WITH 11;

INSERT INTO schedule (visit_id, technician_id, visit_date, slot) VALUES
    (1, 1, %(day)s, '9-11'), (2, 1, %(day)s, '11-1'), (3, 1, %(day)s, '2-4'), (4, 1, %(day)s, '4-6'),
    (5, 2, %(day)s, '9-11'), (6, 2, %(day)s, '11-1'), (7, 2, %(day)s, '2-4'),
    (8, 3, %(day)s, '9-11'), (9, 3, %(day)s, '2-4'),  (10, 3, %(day)s, '4-6');

INSERT INTO waiting_list (id, customer_id, appliance, preferred_slot, added_at) VALUES
    (1, 11, 'refrigerator',    '9-11', now() - interval '4 days'),
    (2, 12, 'washing machine', '2-4',  now() - interval '3 days'),
    (3, 13, 'geyser',          '2-4',  now() - interval '2 days'),
    (4, 14, 'microwave',       '9-11', now() - interval '1 day');
