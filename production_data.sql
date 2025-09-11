-- Script SQL pour populer la base de données de production
-- Exécuter ce script sur la base de données vide pour créer toutes les données de référence

-- 1. Catégories de services
INSERT INTO service_categories (name, slug, description, is_active, display_order) VALUES
('Pour Bébé', 'pour-bebe', 'Services dédiés aux nouveau-nés et bébés', true, 1),
('Pour Moman', 'pour-moman', 'Services pour les futures et nouvelles mamans', true, 2),
('Pour Bambin', 'pour-bambin', 'Services pour les bambins et jeunes enfants', true, 3);

-- 2. Praticiens
INSERT INTO practitioners (name, email, is_active, calendar_color) VALUES
('Sarah Martin', 'sarah@douxcemoman.fr', true, '#E91E63'),
('Julie Dubois', 'julie@douxcemoman.fr', true, '#9C27B0'),
('Marie Leroy', 'marie@douxcemoman.fr', true, '#2196F3');

-- 3. Salles
INSERT INTO rooms (name, room_type, capacity, is_active, description) VALUES
('Salle Spa & Bain', 'spa_bath_room', 1, true, 'Salle équipée pour les spas bébé et bains enveloppés'),
('Salle de Massage', 'massage_room', 1, true, 'Salle dédiée aux massages prénataux, post-nataux et bambins');

-- 4. Services (en utilisant les IDs des catégories créées)
INSERT INTO services (
    category_id, name, description, detailed_description, benefits, target_audience,
    duration_minutes, requires_practitioners, buffer_before_minutes, buffer_after_minutes,
    is_active, price, service_type, sessions_count, room_type_required
) VALUES
-- Services Pour Moman (category_id = 2)
(
    2, 'Massage Prénatal', 
    'Massage adapté aux futures mamans - 1H',
    'Un massage doux et adapté spécialement conçu pour les futures mamans. Techniques sécurisées pour soulager les tensions et favoriser la détente pendant la grossesse.',
    'Soulage les douleurs lombaires, Réduit les tensions musculaires, Améliore la circulation sanguine, Favorise le bien-être et la relaxation',
    'Futures mamans à partir du 2ème trimestre',
    60, 1, 0, 0, true, 6500, 'individual', 1, 'massage_room'
),
(
    2, 'Massage Prénatal Duo',
    'Pour 2 futures mamans - 1H',
    'Partagez un moment de détente privilégié avec une autre future maman. Massage simultané dans un environnement apaisant.',
    'Expérience partagée, Moment de complicité, Détente totale, Suivi personnalisé pour chaque future maman',
    'Pour 2 futures mamans',
    60, 2, 0, 60, true, 11500, 'duo', 1, 'massage_room'
),
-- Services Pour Bébé (category_id = 1)
(
    1, 'Spa Bébé',
    'De 5 kg à 18 mois - 45 MIN',
    'Une expérience de détente aquatique unique pour votre bébé dans un environnement sécurisé et chaleureux.',
    'Relaxation profonde, Stimulation sensorielle douce, Détente aquatique apaisante, Moment privilégié parent-enfant',
    'De 5 kg à 18 mois',
    45, 1, 0, 0, true, 5000, 'individual', 1, 'spa_bath_room'
),
(
    1, 'Spa Bébé + Massage',
    'De 5 kg à 18 mois - 1H',
    'Combinaison parfaite entre les bienfaits du spa aquatique et du massage bébé pour une expérience complète de bien-être.',
    'Détente complète, Double bienfait spa et massage, Moment privilégié prolongé, Bien-être total pour bébé',
    'De 5 kg à 18 mois',
    60, 1, 0, 0, true, 6500, 'individual', 1, 'spa_bath_room'
),
(
    1, 'Spa Bébé Duo',
    '2 bébés ou 1 bébé + 1 bambin - 45 MIN',
    'Séance de spa pour deux bébés simultanément, favorisant la socialisation tout en profitant des bienfaits de la détente aquatique.',
    'Expérience partagée, Moment convivial entre bébés, Prix avantageux, Détente commune',
    '2 bébés ou 1 bébé + 1 bambin',
    45, 1, 0, 0, true, 9000, 'duo', 1, 'spa_bath_room'
),
(
    1, 'Spa Bébé Duo + Massage',
    '2 bébés ou 1 bébé + 1 bambin - 1H',
    'Expérience complète spa et massage pour deux bébés, alliant détente aquatique et bienfaits du massage.',
    'Expérience partagée complète, Double bienfait pour chaque bébé, Moment convivial prolongé, Prix avantageux',
    '2 bébés ou 1 bébé + 1 bambin',
    60, 1, 0, 0, true, 11500, 'duo', 1, 'spa_bath_room'
),
(
    1, 'Atelier Bain Enveloppé',
    'De la naissance à 1 mois - 1H30',
    'Technique de bain spécialisée reproduisant les sensations du ventre maternel pour apaiser et rassurer votre nouveau-né.',
    'Apaisement immédiat, Reproduction des sensations intra-utérines, Renforcement du lien parent-enfant, Technique douce et sécurisée',
    'De la naissance à 1 mois',
    90, 1, 0, 0, true, 7000, 'individual', 1, 'spa_bath_room'
),
-- Services Pour Bambin (category_id = 3)
(
    3, 'Kids Spa',
    'De 18 mois à 6 ans - 45 MIN',
    'Séance de spa adaptée aux bambins pour leur faire découvrir les plaisirs de la détente aquatique en toute sécurité.',
    'Découverte ludique de la détente, Stimulation sensorielle adaptée, Moment de plaisir aquatique, Développement de la confiance en soi',
    'De 18 mois à 6 ans',
    45, 1, 0, 0, true, 5000, 'individual', 1, 'spa_bath_room'
);

-- 5. Configuration de démarrage
INSERT INTO startup_period_config (is_active, target_duration_minutes, created_at, updated_at) VALUES
(true, 120, NOW(), NOW());

-- Vérification des données insérées
SELECT 'Catégories créées:' as info, COUNT(*) as count FROM service_categories
UNION ALL
SELECT 'Services créés:', COUNT(*) FROM services
UNION ALL
SELECT 'Praticiens créés:', COUNT(*) FROM practitioners
UNION ALL
SELECT 'Salles créées:', COUNT(*) FROM rooms
UNION ALL
SELECT 'Configs créées:', COUNT(*) FROM startup_period_config;
