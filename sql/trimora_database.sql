-- ============================================================
-- Trimora Database Script
-- Inclusief schema, foreign keys, indexen en dummy data
-- ============================================================

CREATE DATABASE IF NOT EXISTS trimora
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE trimora;

-- ============================================================
-- TABEL: users
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    user_id     INT AUTO_INCREMENT PRIMARY KEY,
    voornaam    VARCHAR(100)    NOT NULL,
    achternaam  VARCHAR(100)    NOT NULL,
    username    VARCHAR(100)    NOT NULL UNIQUE,
    email       VARCHAR(255)    NOT NULL UNIQUE,
    password    VARCHAR(64)     NOT NULL,   -- SHA-256 hex
    role        ENUM('admin', 'kapper', 'klant') NOT NULL DEFAULT 'klant',
    created_at  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ============================================================
-- TABEL: kappers
-- ============================================================
CREATE TABLE IF NOT EXISTS kappers (
    kapper_id   INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT             NOT NULL UNIQUE,
    salon_naam  VARCHAR(200)    NOT NULL,
    telefoon    VARCHAR(20),
    adres       VARCHAR(255),
    omschrijving TEXT,
    CONSTRAINT fk_kappers_user FOREIGN KEY (user_id)
        REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- TABEL: klanten
-- ============================================================
CREATE TABLE IF NOT EXISTS klanten (
    klant_id    INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT             NOT NULL UNIQUE,
    telefoon    VARCHAR(20),
    CONSTRAINT fk_klanten_user FOREIGN KEY (user_id)
        REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- TABEL: diensten
-- ============================================================
CREATE TABLE IF NOT EXISTS diensten (
    dienst_id       INT AUTO_INCREMENT PRIMARY KEY,
    kapper_id       INT             NOT NULL,
    naam            VARCHAR(200)    NOT NULL,
    beschrijving    TEXT,
    duur_minuten    INT             NOT NULL DEFAULT 30,
    prijs           DECIMAL(6,2)    NOT NULL,
    CONSTRAINT fk_diensten_kapper FOREIGN KEY (kapper_id)
        REFERENCES kappers(kapper_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- TABEL: beschikbaarheid
-- ============================================================
CREATE TABLE IF NOT EXISTS beschikbaarheid (
    beschikbaarheid_id  INT AUTO_INCREMENT PRIMARY KEY,
    kapper_id           INT     NOT NULL,
    datum               DATE    NOT NULL,
    starttijd           TIME    NOT NULL,
    eindtijd            TIME    NOT NULL,
    CONSTRAINT fk_beschikbaarheid_kapper FOREIGN KEY (kapper_id)
        REFERENCES kappers(kapper_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- TABEL: afspraken
-- ============================================================
CREATE TABLE IF NOT EXISTS afspraken (
    afspraak_id INT AUTO_INCREMENT PRIMARY KEY,
    klant_id    INT             NOT NULL,
    kapper_id   INT             NOT NULL,
    dienst_id   INT             NOT NULL,
    datum       DATE            NOT NULL,
    starttijd   TIME            NOT NULL,
    eindtijd    TIME            NOT NULL,
    status      ENUM('Gepland','Voltooid','Geannuleerd') NOT NULL DEFAULT 'Gepland',
    CONSTRAINT fk_afspraken_klant   FOREIGN KEY (klant_id)
        REFERENCES klanten(klant_id) ON DELETE CASCADE,
    CONSTRAINT fk_afspraken_kapper  FOREIGN KEY (kapper_id)
        REFERENCES kappers(kapper_id) ON DELETE CASCADE,
    CONSTRAINT fk_afspraken_dienst  FOREIGN KEY (dienst_id)
        REFERENCES diensten(dienst_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- INDEXEN
-- ============================================================
CREATE INDEX idx_users_role          ON users(role);
CREATE INDEX idx_afspraken_datum     ON afspraken(datum);
CREATE INDEX idx_afspraken_status    ON afspraken(status);
CREATE INDEX idx_beschikbaarheid_datum ON beschikbaarheid(datum, kapper_id);

-- ============================================================
-- DUMMY DATA
-- Wachtwoorden zijn SHA-256 van de plaintext:
--   admin123  → 240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9
--   kapper123 → ...
--   klant123  → ...
-- Gebruik Python: hashlib.sha256("wachtwoord".encode()).hexdigest()
-- ============================================================

-- Wachtwoord hashes (SHA-256):
-- admin123  = 240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9
-- kapper123 = 5d24d9eb6ca48407b11744d6e01bc0dd7adf3fdffbcd5a8ad8eea966419ea11b
-- klant123  = be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c

-- ============================================================
-- GEBRUIKERS — Admin
-- ============================================================
INSERT INTO users (voornaam, achternaam, username, email, password, role) VALUES
('Emre', 'Iclek', 'emre_admin', 'emre@trimora.be',
 '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin');

-- ============================================================
-- GEBRUIKERS — Kappers
-- ============================================================
INSERT INTO users (voornaam, achternaam, username, email, password, role) VALUES
('Metehan', 'Bal',    'metehan_bal',    'metehan@trimora.be',  '5d24d9eb6ca48407b11744d6e01bc0dd7adf3fdffbcd5a8ad8eea966419ea11b', 'kapper'),
('Yusuf',   'Kaya',   'yusuf_kaya',    'yusuf@trimora.be',    '5d24d9eb6ca48407b11744d6e01bc0dd7adf3fdffbcd5a8ad8eea966419ea11b', 'kapper'),
('Ahmet',   'Demir',  'ahmet_demir',   'ahmet@trimora.be',    '5d24d9eb6ca48407b11744d6e01bc0dd7adf3fdffbcd5a8ad8eea966419ea11b', 'kapper'),
('Mehmet',  'Yildiz', 'mehmet_yildiz', 'mehmet@trimora.be',   '5d24d9eb6ca48407b11744d6e01bc0dd7adf3fdffbcd5a8ad8eea966419ea11b', 'kapper'),
('Ali',     'Can',    'ali_can',       'ali@trimora.be',      '5d24d9eb6ca48407b11744d6e01bc0dd7adf3fdffbcd5a8ad8eea966419ea11b', 'kapper');

-- ============================================================
-- KAPPERS — Profielen
-- ============================================================
INSERT INTO kappers (user_id, salon_naam, telefoon, adres, omschrijving) VALUES
(2, 'Barber House Metehan',  '0476 12 34 56', 'Antwerpsestraat 45, 2000 Antwerpen',  'Modern kapperszaak gespecialiseerd in herenknipbeurten en baardverzorging.'),
(3, 'Yusuf Style Studio',    '0477 98 76 54', 'Gentsesteenweg 12, 9000 Gent',         'Trendy salon met ervaring in fade-cuts en moderne stijlen.'),
(4, 'Demir Barbers',         '0478 55 66 77', 'Luikersteenweg 8, 3500 Hasselt',       'Familiezaak met meer dan 10 jaar ervaring.'),
(5, 'Yildiz Kappers',        '0479 33 44 55', 'Koningsstraat 22, 1000 Brussel',       'Premium barbershop in het hart van Brussel.'),
(6, 'Can & Co Barbers',      '0471 22 33 44', 'Mechelsesteenweg 67, 2018 Antwerpen',  'Gezellige buurtkapperszaak voor het hele gezin.');

-- ============================================================
-- GEBRUIKERS — Klanten (15 Belgische namen)
-- ============================================================
INSERT INTO users (voornaam, achternaam, username, email, password, role) VALUES
('Liam',      'Janssen',    'liam_janssen',    'liam.janssen@email.be',    'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Emma',      'Peeters',    'emma_peeters',    'emma.peeters@email.be',    'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Noah',      'Claes',      'noah_claes',      'noah.claes@email.be',      'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Olivia',    'Wouters',    'olivia_wouters',  'olivia.wouters@email.be',  'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Lucas',     'Goossens',   'lucas_goossens',  'lucas.goossens@email.be',  'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Noor',      'Willems',    'noor_willems',    'noor.willems@email.be',    'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Thomas',    'Martens',    'thomas_martens',  'thomas.martens@email.be',  'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Roos',      'De Smedt',   'roos_desmedt',    'roos.desmedt@email.be',    'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Finn',      'Dubois',     'finn_dubois',     'finn.dubois@email.be',     'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Julie',     'Lambert',    'julie_lambert',   'julie.lambert@email.be',   'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Elias',     'Hermans',    'elias_hermans',   'elias.hermans@email.be',   'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Amber',     'Leclercq',   'amber_leclercq',  'amber.leclercq@email.be',  'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Mathis',    'Fontaine',   'mathis_fontaine', 'mathis.fontaine@email.be', 'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Sarah',     'Vermeersch', 'sarah_vermeersch','sarah.v@email.be',         'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant'),
('Baptiste',  'Deschamps',  'baptiste_desc',   'baptiste.d@email.be',      'be6e391e04a652d5c4de826da45eb2f50eeae5f32133897005d9fa41bf99184c', 'klant');

-- ============================================================
-- KLANTEN — profielrecords
-- ============================================================
INSERT INTO klanten (user_id, telefoon) VALUES
(7,  '0456 11 22 33'),
(8,  '0456 22 33 44'),
(9,  '0456 33 44 55'),
(10, '0456 44 55 66'),
(11, '0456 55 66 77'),
(12, '0456 66 77 88'),
(13, '0456 77 88 99'),
(14, '0456 88 99 00'),
(15, '0456 99 00 11'),
(16, '0457 11 22 33'),
(17, '0457 22 33 44'),
(18, '0457 33 44 55'),
(19, '0457 44 55 66'),
(20, '0457 55 66 77'),
(21, '0457 66 77 88');

-- ============================================================
-- DIENSTEN — per kapper
-- ============================================================
-- Kapper 1: Metehan Bal (kapper_id=1)
INSERT INTO diensten (kapper_id, naam, beschrijving, duur_minuten, prijs) VALUES
(1, 'Herenknipbeurt',       'Klassieke herenknip met finishing',            30, 18.00),
(1, 'Baard trimmen',        'Baardverzorging en modellering',               20, 12.00),
(1, 'Herenknip + baard',    'Combinatie knipbeurt en baardverzorging',      50, 28.00),
(1, 'Fade',                 'Moderne fade-cut (skin/mid/high)',              40, 22.00),
(1, 'Kindersnit',           'Knipbeurt voor kinderen tot 12 jaar',          20, 12.00);

-- Kapper 2: Yusuf Kaya (kapper_id=2)
INSERT INTO diensten (kapper_id, naam, beschrijving, duur_minuten, prijs) VALUES
(2, 'Herenknipbeurt',       'Stijlvolle herenknip op maat',                 30, 20.00),
(2, 'Baard trimmen',        'Professionele baardverzorging',                20, 13.00),
(2, 'Herenknip + baard',    'Volledig pakket voor heren',                   50, 30.00),
(2, 'Fade',                 'Trending fade met lijnenwerk',                  45, 25.00),
(2, 'Kindersnit',           'Leuke knip voor de kleintjes',                 20, 13.00);

-- Kapper 3: Ahmet Demir (kapper_id=3)
INSERT INTO diensten (kapper_id, naam, beschrijving, duur_minuten, prijs) VALUES
(3, 'Herenknipbeurt',       'Traditionele herenknip',                       30, 17.00),
(3, 'Baard trimmen',        'Strakke baardlijn',                            20, 11.00),
(3, 'Herenknip + baard',    'Compleet verzorgingspakket',                   50, 26.00),
(3, 'Fade',                 'Strakke fade-cut',                             40, 20.00),
(3, 'Kindersnit',           'Snit voor kinderen',                           25, 11.00);

-- Kapper 4: Mehmet Yildiz (kapper_id=4)
INSERT INTO diensten (kapper_id, naam, beschrijving, duur_minuten, prijs) VALUES
(4, 'Herenknipbeurt',       'Premium herenknip in Brussel',                 35, 22.00),
(4, 'Baard trimmen',        'Luxe baardbehandeling',                        25, 15.00),
(4, 'Herenknip + baard',    'Premium totaalpakket',                         60, 35.00),
(4, 'Fade',                 'Urban fade met detail',                        45, 27.00),
(4, 'Kindersnit',           'Kindvriendelijke knipbeurt',                   20, 14.00);

-- Kapper 5: Ali Can (kapper_id=5)
INSERT INTO diensten (kapper_id, naam, beschrijving, duur_minuten, prijs) VALUES
(5, 'Herenknipbeurt',       'Betaalbare kwaliteitsknip',                    30, 16.00),
(5, 'Baard trimmen',        'Nette baardverzorging',                        20, 10.00),
(5, 'Herenknip + baard',    'Voordelig combinatiepakket',                   50, 24.00),
(5, 'Fade',                 'Klassieke fade',                               40, 19.00),
(5, 'Kindersnit',           'Knip voor kinderen',                           20, 10.00);

-- ============================================================
-- BESCHIKBAARHEID — komende weken
-- ============================================================
INSERT INTO beschikbaarheid (kapper_id, datum, starttijd, eindtijd) VALUES
-- Metehan Bal (kapper_id=1)
(1, CURDATE() + INTERVAL 1 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 2 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 3 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 4 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 5 DAY, '10:00', '18:00'),
(1, CURDATE() + INTERVAL 6 DAY, '09:00', '15:00'),
(1, CURDATE() + INTERVAL 7 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 8 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 9 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 10 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 11 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 12 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 13 DAY, '09:00', '17:00'),
(1, CURDATE() + INTERVAL 14 DAY, '09:00', '17:00'),
-- Yusuf Kaya (kapper_id=2)
(2, CURDATE() + INTERVAL 1 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 2 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 3 DAY, '09:00', '17:00'),
(2, CURDATE() + INTERVAL 4 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 5 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 6 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 7 DAY, '10:00', '16:00'),
(2, CURDATE() + INTERVAL 8 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 9 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 10 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 11 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 12 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 13 DAY, '10:00', '18:00'),
(2, CURDATE() + INTERVAL 14 DAY, '10:00', '18:00'),
-- Ahmet Demir (kapper_id=3)
(3, CURDATE() + INTERVAL 1 DAY, '08:00', '16:00'),
(3, CURDATE() + INTERVAL 2 DAY, '08:00', '16:00'),
(3, CURDATE() + INTERVAL 3 DAY, '09:00', '17:00'),
(3, CURDATE() + INTERVAL 4 DAY, '09:00', '17:00'),
(3, CURDATE() + INTERVAL 5 DAY, '08:00', '16:00'),
(3, CURDATE() + INTERVAL 6 DAY, '09:00', '17:00'),
(3, CURDATE() + INTERVAL 7 DAY, '08:00', '16:00'),
(3, CURDATE() + INTERVAL 8 DAY, '10:00', '18:00'),
(3, CURDATE() + INTERVAL 9 DAY, '09:00', '17:00'),
(3, CURDATE() + INTERVAL 10 DAY, '08:00', '16:00'),
(3, CURDATE() + INTERVAL 11 DAY, '09:00', '17:00'),
(3, CURDATE() + INTERVAL 12 DAY, '08:00', '16:00'),
(3, CURDATE() + INTERVAL 13 DAY, '09:00', '17:00'),
(3, CURDATE() + INTERVAL 14 DAY, '08:00', '16:00'),
-- Mehmet Yildiz (kapper_id=4)
(4, CURDATE() + INTERVAL 1 DAY, '11:00', '19:00'),
(4, CURDATE() + INTERVAL 2 DAY, '11:00', '19:00'),
(4, CURDATE() + INTERVAL 3 DAY, '10:00', '18:00'),
(4, CURDATE() + INTERVAL 4 DAY, '11:00', '19:00'),
(4, CURDATE() + INTERVAL 5 DAY, '10:00', '18:00'),
(4, CURDATE() + INTERVAL 6 DAY, '11:00', '19:00'),
(4, CURDATE() + INTERVAL 7 DAY, '10:00', '18:00'),
(4, CURDATE() + INTERVAL 8 DAY, '11:00', '19:00'),
(4, CURDATE() + INTERVAL 9 DAY, '09:00', '17:00'),
(4, CURDATE() + INTERVAL 10 DAY, '11:00', '19:00'),
(4, CURDATE() + INTERVAL 11 DAY, '10:00', '18:00'),
(4, CURDATE() + INTERVAL 12 DAY, '11:00', '19:00'),
(4, CURDATE() + INTERVAL 13 DAY, '10:00', '18:00'),
(4, CURDATE() + INTERVAL 14 DAY, '11:00', '19:00'),
-- Ali Can (kapper_id=5)
(5, CURDATE() + INTERVAL 1 DAY, '09:00', '17:00'),
(5, CURDATE() + INTERVAL 2 DAY, '09:00', '17:00'),
(5, CURDATE() + INTERVAL 3 DAY, '09:00', '17:00'),
(5, CURDATE() + INTERVAL 4 DAY, '09:00', '17:00'),
(5, CURDATE() + INTERVAL 5 DAY, '10:00', '16:00'),
(5, CURDATE() + INTERVAL 6 DAY, '09:00', '17:00'),
(5, CURDATE() + INTERVAL 7 DAY, '09:00', '17:00'),
(5, CURDATE() + INTERVAL 8 DAY, '10:00', '16:00'),
(5, CURDATE() + INTERVAL 9 DAY, '09:00', '17:00'),
(5, CURDATE() + INTERVAL 10 DAY, '09:00', '18:00'),
(5, CURDATE() + INTERVAL 11 DAY, '09:00', '17:00'),
(5, CURDATE() + INTERVAL 12 DAY, '09:00', '17:00'),
(5, CURDATE() + INTERVAL 13 DAY, '10:00', '16:00'),
(5, CURDATE() + INTERVAL 14 DAY, '09:00', '18:00');

-- ============================================================
-- AFSPRAKEN — voorbeelddata
-- ============================================================
INSERT INTO afspraken (klant_id, kapper_id, dienst_id, datum, starttijd, eindtijd, status) VALUES
-- Geplande afspraken (komende dagen)
(1, 1, 1,  CURDATE() + INTERVAL 1 DAY, '09:00', '09:30', 'Gepland'),
(2, 1, 4,  CURDATE() + INTERVAL 2 DAY, '10:00', '10:40', 'Gepland'),
(3, 2, 6,  CURDATE() + INTERVAL 1 DAY, '11:00', '11:30', 'Gepland'),
(4, 3, 11, CURDATE() + INTERVAL 3 DAY, '09:00', '09:30', 'Gepland'),
(5, 4, 16, CURDATE() + INTERVAL 1 DAY, '12:00', '12:35', 'Gepland'),
(6, 5, 21, CURDATE() + INTERVAL 2 DAY, '14:00', '14:20', 'Gepland'),
(7, 1, 2,  CURDATE() + INTERVAL 3 DAY, '15:00', '15:20', 'Gepland'),
(8, 2, 7,  CURDATE() + INTERVAL 4 DAY, '10:00', '10:20', 'Gepland'),
(9, 3, 12, CURDATE() + INTERVAL 5 DAY, '11:00', '11:25', 'Gepland'),
(10, 4, 17, CURDATE() + INTERVAL 3 DAY, '13:00', '13:45', 'Gepland'),
(11, 5, 22, CURDATE() + INTERVAL 4 DAY, '09:00', '09:30', 'Gepland'),
(12, 1, 3,  CURDATE() + INTERVAL 5 DAY, '16:00', '16:50', 'Gepland'),
(13, 2, 8,  CURDATE() + INTERVAL 6 DAY, '14:00', '14:20', 'Gepland'),
(14, 3, 13, CURDATE() + INTERVAL 7 DAY, '10:00', '10:40', 'Gepland'),
(15, 4, 18, CURDATE() + INTERVAL 5 DAY, '11:00', '12:00', 'Gepland'),
-- Voltooide afspraken (verleden)
(1, 2, 9,  CURDATE() - INTERVAL 7 DAY, '14:00', '14:45', 'Voltooid'),
(3, 5, 21, CURDATE() - INTERVAL 5 DAY, '10:00', '10:30', 'Voltooid'),
(2, 1, 1,  CURDATE() - INTERVAL 10 DAY, '09:00', '09:30', 'Voltooid'),
(4, 3, 11, CURDATE() - INTERVAL 8 DAY, '11:00', '11:30', 'Voltooid'),
(5, 4, 16, CURDATE() - INTERVAL 6 DAY, '13:00', '13:35', 'Voltooid'),
(6, 2, 6,  CURDATE() - INTERVAL 12 DAY, '15:00', '15:30', 'Voltooid'),
(7, 5, 22, CURDATE() - INTERVAL 9 DAY, '10:00', '10:20', 'Voltooid'),
(8, 1, 4,  CURDATE() - INTERVAL 14 DAY, '14:00', '14:40', 'Voltooid'),
(9, 3, 12, CURDATE() - INTERVAL 11 DAY, '09:00', '09:20', 'Voltooid'),
(10, 4, 17, CURDATE() - INTERVAL 13 DAY, '16:00', '16:45', 'Voltooid'),
-- Geannuleerde afspraken (verleden)
(7, 1, 2,  CURDATE() - INTERVAL 3 DAY, '13:00', '13:20', 'Geannuleerd'),
(11, 2, 7, CURDATE() - INTERVAL 4 DAY, '10:00', '10:20', 'Geannuleerd'),
(12, 3, 13, CURDATE() - INTERVAL 6 DAY, '14:00', '14:40', 'Geannuleerd'),
(13, 4, 18, CURDATE() - INTERVAL 8 DAY, '11:00', '12:00', 'Geannuleerd'),
(14, 5, 22, CURDATE() - INTERVAL 5 DAY, '09:00', '09:30', 'Geannuleerd'),
(15, 1, 3,  CURDATE() - INTERVAL 7 DAY, '15:00', '15:50', 'Geannuleerd'),
(8, 2, 8,  CURDATE() - INTERVAL 9 DAY, '13:00', '13:20', 'Geannuleerd'),
(9, 3, 12, CURDATE() - INTERVAL 10 DAY, '10:00', '10:20', 'Geannuleerd'),
(10, 4, 17, CURDATE() - INTERVAL 12 DAY, '14:00', '14:45', 'Geannuleerd'),
(11, 5, 21, CURDATE() - INTERVAL 15 DAY, '11:00', '11:30', 'Geannuleerd');
