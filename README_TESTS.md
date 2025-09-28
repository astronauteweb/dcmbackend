# 🧪 Guide des Tests du Système de Réservation

## 🎯 Test Principal (RECOMMANDÉ)

### `test_complex_scenario.py` - Test de Référence Officiel

**À lancer en priorité pour valider le système complet**

```bash
python test_complex_scenario.py
```

**Couverture :**
- ✅ 16 tests automatisés avec statistiques
- ✅ Services solo (1 praticien) et duo (2 praticiens)
- ✅ Contraintes de salles (spa_bath_room vs massage_room)
- ✅ Buffers inter-services et logique de chevauchement 2h
- ✅ Gestion dynamique des disponibilités (ajout/suppression)
- ✅ Praticiens multiples avec logique sophistiquée

**Résultat attendu :** 16/16 tests réussis (100%)

---

## 🔧 Tests Unitaires (Optionnels)

### `tests/test_booking_service.py` - Tests Unitaires Simples

**Tests basiques du BookingService uniquement**

```bash
pytest tests/test_booking_service.py
```

**Couverture :**
- Tests unitaires isolés
- Fonctions de base du service de réservation
- Base de données en mémoire

---

## ⚠️ Prérequis pour les Tests

1. **Serveur backend démarré :**
   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

2. **Base de données initialisée** avec :
   - Services (Spa bébé, Massage prénatal, etc.)
   - Praticiens (Marie Amet, Morgane Darbon)
   - Salles configurées

3. **Dépendances installées :**
   ```bash
   pip install -r requirements.txt
   ```

---

## 📊 Utilisation Recommandée

### Avant Modifications
```bash
python test_complex_scenario.py  # Établir la baseline
```

### Après Modifications
```bash
python test_complex_scenario.py  # Vérifier non-régression
```

### Avant Déploiement
```bash
python test_complex_scenario.py  # Validation finale
```

---

## 🎉 Résultat de Référence

```
📈 STATISTIQUES DE TEST:
• Tests exécutés: 16
• Tests réussis: 16 ✅
• Tests échoués: 0 ❌
• Taux de réussite: 100.0%
🎉 TOUS LES TESTS SONT PASSÉS !
```

**Le système est validé et prêt pour la production !**
