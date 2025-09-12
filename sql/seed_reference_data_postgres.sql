-- PostgreSQL seed script for reference data (no bookings)
-- Idempotent: guarded inserts avoid duplicates
-- Execute with: psql "$DATABASE_URL" -f sql/seed_reference_data_postgres.sql

BEGIN;

-- 1) Service Categories (ON CONFLICT on unique slug)
INSERT INTO service_categories (name, slug, description, is_active, display_order)
VALUES ('Pour Bébé', 'pour-bebe', 'Services dédiés aux nouveau-nés et bébés', TRUE, 1)
ON CONFLICT (slug) DO NOTHING;

INSERT INTO service_categories (name, slug, description, is_active, display_order)
VALUES ('Pour Moman', 'pour-moman', 'Services pour les futures et nouvelles mamans', TRUE, 2)
ON CONFLICT (slug) DO NOTHING;

INSERT INTO service_categories (name, slug, description, is_active, display_order)
VALUES ('Pour Bambin', 'pour-bambin', 'Services pour les bambins et jeunes enfants', TRUE, 3)
ON CONFLICT (slug) DO NOTHING;

-- 2) Services (use WHERE NOT EXISTS since no natural unique constraint)
-- Note: enum columns accept text values ('massage_room', 'spa_bath_room')

-- Pour Moman
INSERT INTO services (
  category_id, name, description, detailed_description, benefits, target_audience,
  duration_minutes, requires_practitioners, buffer_before_minutes, buffer_after_minutes,
  is_active, price, service_type, sessions_count, room_type_required
)
SELECT c.id,
       'Massage Prénatal',
       'Massage adapté aux futures mamans - 1H',
       'Un massage doux et adapté spécialement conçu pour les futures mamans. Techniques sécurisées pour soulager les tensions et favoriser la détente pendant la grossesse.',
       'Soulage les douleurs lombaires, Réduit les tensions musculaires, Améliore la circulation sanguine, Favorise le bien-être et la relaxation',
       'Futures mamans à partir du 2ème trimestre',
       60, 1, 0, 0, TRUE, 6500, NULL, 1,
       'massage_room'
FROM service_categories c
WHERE c.slug = 'pour-moman'
  AND NOT EXISTS (
    SELECT 1 FROM services s WHERE s.name = 'Massage Prénatal' AND s.category_id = c.id
  );

INSERT INTO services (
  category_id, name, description, detailed_description, benefits, target_audience,
  duration_minutes, requires_practitioners, buffer_before_minutes, buffer_after_minutes,
  is_active, price, service_type, sessions_count, room_type_required
)
SELECT c.id,
       'Massage Prénatal Duo',
       'Pour 2 futures mamans - 1H',
       'Partagez un moment de détente privilégié avec une autre future maman. Massage simultané dans un environnement apaisant.',
       'Expérience partagée, Moment de complicité, Détente totale, Suivi personnalisé pour chaque future maman',
       'Pour 2 futures mamans',
       60, 2, 0, 60, TRUE, 11500, NULL, 1,
       'massage_room'
FROM service_categories c
WHERE c.slug = 'pour-moman'
  AND NOT EXISTS (
    SELECT 1 FROM services s WHERE s.name = 'Massage Prénatal Duo' AND s.category_id = c.id
  );

-- Pour Bébé
INSERT INTO services (
  category_id, name, description, detailed_description, benefits, target_audience,
  duration_minutes, requires_practitioners, buffer_before_minutes, buffer_after_minutes,
  is_active, price, service_type, sessions_count, room_type_required
)
SELECT c.id,
       'Spa Bébé',
       'De 5 kg à 18 mois - 45 MIN',
       'Une expérience de détente aquatique unique pour votre bébé dans un environnement sécurisé et chaleureux.',
       'Relaxation profonde, Stimulation sensorielle douce, Détente aquatique apaisante, Moment privilégié parent-enfant',
       'De 5 kg à 18 mois',
       45, 1, 0, 0, TRUE, 5000, NULL, 1,
       'spa_bath_room'
FROM service_categories c
WHERE c.slug = 'pour-bebe'
  AND NOT EXISTS (
    SELECT 1 FROM services s WHERE s.name = 'Spa Bébé' AND s.category_id = c.id
  );

INSERT INTO services (
  category_id, name, description, detailed_description, benefits, target_audience,
  duration_minutes, requires_practitioners, buffer_before_minutes, buffer_after_minutes,
  is_active, price, service_type, sessions_count, room_type_required
)
SELECT c.id,
       'Spa Bébé + Massage',
       'De 5 kg à 18 mois - 1H',
       'Combinaison parfaite entre les bienfaits du spa aquatique et du massage bébé pour une expérience complète de bien-être.',
       'Détente complète, Double bienfait spa et massage, Moment privilégié prolongé, Bien-être total pour bébé',
       'De 5 kg à 18 mois',
       60, 1, 0, 0, TRUE, 6500, NULL, 1,
       'spa_bath_room'
FROM service_categories c
WHERE c.slug = 'pour-bebe'
  AND NOT EXISTS (
    SELECT 1 FROM services s WHERE s.name = 'Spa Bébé + Massage' AND s.category_id = c.id
  );

INSERT INTO services (
  category_id, name, description, detailed_description, benefits, target_audience,
  duration_minutes, requires_practitioners, buffer_before_minutes, buffer_after_minutes,
  is_active, price, service_type, sessions_count, room_type_required
)
SELECT c.id,
       'Spa Bébé Duo',
       '2 bébés ou 1 bébé + 1 bambin - 45 MIN',
       'Séance de spa pour deux bébés simultanément, favorisant la socialisation tout en profitant des bienfaits de la détente aquatique.',
       'Expérience partagée, Moment convivial entre bébés, Prix avantageux, Détente commune',
       '2 bébés ou 1 bébé + 1 bambin',
       45, 1, 0, 0, TRUE, 9000, NULL, 1,
       'spa_bath_room'
FROM service_categories c
WHERE c.slug = 'pour-bebe'
  AND NOT EXISTS (
    SELECT 1 FROM services s WHERE s.name = 'Spa Bébé Duo' AND s.category_id = c.id
  );

INSERT INTO services (
  category_id, name, description, detailed_description, benefits, target_audience,
  duration_minutes, requires_practitioners, buffer_before_minutes, buffer_after_minutes,
  is_active, price, service_type, sessions_count, room_type_required
)
SELECT c.id,
       'Spa Bébé Duo + Massage',
       '2 bébés ou 1 bébé + 1 bambin - 1H',
       'Expérience complète spa et massage pour deux bébés, alliant détente aquatique et bienfaits du massage.',
       'Expérience partagée complète, Double bienfait pour chaque bébé, Moment convivial prolongé, Prix avantageux',
       '2 bébés ou 1 bébé + 1 bambin',
       60, 1, 0, 0, TRUE, 11500, NULL, 1,
       'spa_bath_room'
FROM service_categories c
WHERE c.slug = 'pour-bebe'
  AND NOT EXISTS (
    SELECT 1 FROM services s WHERE s.name = 'Spa Bébé Duo + Massage' AND s.category_id = c.id
  );

INSERT INTO services (
  category_id, name, description, detailed_description, benefits, target_audience,
  duration_minutes, requires_practitioners, buffer_before_minutes, buffer_after_minutes,
  is_active, price, service_type, sessions_count, room_type_required
)
SELECT c.id,
       'Atelier Bain Enveloppé',
       'De la naissance à 1 mois - 1H30',
       'Technique de bain spécialisée reproduisant les sensations du ventre maternel pour apaiser et rassurer votre nouveau-né.',
       'Apaisement immédiat, Reproduction des sensations intra-utérines, Renforcement du lien parent-enfant, Technique douce et sécurisée',
       'De la naissance à 1 mois',
       90, 1, 0, 0, TRUE, 7000, NULL, 1,
       'spa_bath_room'
FROM service_categories c
WHERE c.slug = 'pour-bebe'
  AND NOT EXISTS (
    SELECT 1 FROM services s WHERE s.name = 'Atelier Bain Enveloppé' AND s.category_id = c.id
  );

-- Pour Bambin
INSERT INTO services (
  category_id, name, description, detailed_description, benefits, target_audience,
  duration_minutes, requires_practitioners, buffer_before_minutes, buffer_after_minutes,
  is_active, price, service_type, sessions_count, room_type_required
)
SELECT c.id,
       'Kids Spa',
       'De 18 mois à 6 ans - 45 MIN',
       'Séance de spa adaptée aux bambins pour leur faire découvrir les plaisirs de la détente aquatique en toute sécurité.',
       'Découverte ludique de la détente, Stimulation sensorielle adaptée, Moment de plaisir aquatique, Développement de la confiance en soi',
       'De 18 mois à 6 ans',
       45, 1, 0, 0, TRUE, 5000, NULL, 1,
       'spa_bath_room'
FROM service_categories c
WHERE c.slug = 'pour-bambin'
  AND NOT EXISTS (
    SELECT 1 FROM services s WHERE s.name = 'Kids Spa' AND s.category_id = c.id
  );

-- 3) Practitioners (email is not unique in schema, so use WHERE NOT EXISTS)
INSERT INTO practitioners (name, email, is_active, calendar_color)
SELECT 'Marie Amet', 'marie.amet@douxcemoman.fr', TRUE, '#E91E63'
WHERE NOT EXISTS (
  SELECT 1 FROM practitioners WHERE email = 'marie.amet@douxcemoman.fr'
);

INSERT INTO practitioners (name, email, is_active, calendar_color)
SELECT 'Morgane Darbon', 'morgane.darbon@douxcemoman.fr', TRUE, '#9C27B0'
WHERE NOT EXISTS (
  SELECT 1 FROM practitioners WHERE email = 'morgane.darbon@douxcemoman.fr'
);

-- 4) Rooms
INSERT INTO rooms (name, room_type, capacity, is_active, description)
SELECT 'Salle Spa & Bain', 'spa_bath_room', 1, TRUE, 'Salle équipée pour les spas bébé et bains enveloppés'
WHERE NOT EXISTS (
  SELECT 1 FROM rooms WHERE name = 'Salle Spa & Bain' AND room_type = 'spa_bath_room'
);

INSERT INTO rooms (name, room_type, capacity, is_active, description)
SELECT 'Salle de Massage', 'massage_room', 1, TRUE, 'Salle dédiée aux massages prénataux, post-nataux et bambins'
WHERE NOT EXISTS (
  SELECT 1 FROM rooms WHERE name = 'Salle de Massage' AND room_type = 'massage_room'
);

-- 5) Startup Period Config (single row)
INSERT INTO startup_period_config (is_active, target_duration_minutes, created_at, updated_at)
SELECT TRUE, 120, NOW(), NOW()
WHERE NOT EXISTS (
  SELECT 1 FROM startup_period_config
);

COMMIT;
