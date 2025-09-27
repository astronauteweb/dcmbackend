# DouxCeMoman – Livre blanc (Backend)

Ce document décrit précisément l’architecture, les endpoints, les schémas et l’infrastructure de test/déploiement du backend, tels qu’implémentés dans le code du dépôt `douxcemomanbackend/`.

## 1. Entrée applicative et composition

- Fichier: `app/main.py`
  - Application FastAPI:
    - `app = FastAPI(title="DouxCeMoman Backend - Système de Réservation", root_path="/api")`
  - CORS:
    - `allow_origins=["http://localhost:5173", "http://localhost:5174", "http://douxcemoman.fr"]`
    - `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`
  - Sessions:
    - `SessionMiddleware(secret_key=settings.secret_key, session_cookie="admin_session")`
  - Routeurs inclus (tous servis sous le `root_path` `/api`):
    - `bookings`, `availability`, `services`, `questionnaires`, `daily_limits`, `rooms`, `admin`, `auth`, `backoffice`, `gift_vouchers`, `payments`
  - UI d’administration (SQLAdmin):
    - `Admin(..., base_url="/_admin", authentication_backend=AdminAuth(...))`
    - Vues: `ServiceAdmin`, `ServiceCategoryAdmin`, `PractitionerAdmin`, `RoomAdmin`, `BookingAdmin`, `GiftVoucherAdmin`

## 2. Configuration & Base de données

- Fichiers:
  - `app/core/config.py` (paramètres d’application)
  - `app/core/database.py` (moteur/Session: `engine`, `SessionLocal`)

## 3. Modèles & Schémas

- Modèles (domain):
  - `app/models.py`
  - `app/models/auth.py`
- Schémas (Pydantic): `app/schemas.py`, `app/schemas/auth.py`

### 3.1 Schémas – Service et Catégorie (app/schemas.py)

- `ServiceCategoryOut`:
  - Hérite de `ServiceCategoryBase` (champs: `name`, `slug`, `description?`, `is_active`, `display_order`) + `id: int`
  - `Config.from_attributes = True`

- `ServiceOut`:
  - Hérite de `ServiceBase` (champs: `category_id`, `name`, `description?`, `detailed_description?`, `benefits?`, `target_audience?`, `duration_minutes`, `requires_practitioners`, `buffer_before_minutes`, `buffer_after_minutes`, `is_active`, `price?`, `service_type?`, `sessions_count`, `room_type_required?`)
  - Champs additionnels: `id: int`, `category: ServiceCategoryOut`
  - Validator `serialize_room_type` (normalise `room_type_required` en string si enum)
  - `Config.from_attributes = True`

### 3.2 Schémas – Réservation & Slots (app/schemas.py)

- `CreateBookingRequest`:
  - `service_id: int`, `start_time: str`, `customer_name: str`, `customer_email: str`, `customer_phone?: str`, `notes?: str`, `voucher_number?: str`

- `PractitionerInfo`:
  - `id: int`, `name: str`

- `ServiceInfo`:
  - `id: int`, `name: str`, `duration_minutes: int`, `buffer_before_minutes: int`, `buffer_after_minutes: int`, `room_type_required?: str`

- `BookingResponse`:
  - `id: int`, `service_id: int`, `start_time: str`, `end_time: str`, `status: str`, `customer_name: str`, `customer_email: str`, `customer_phone?: str`, `notes?: str`, `created_at: str`, `practitioners: List[PractitionerInfo]`, `room?: dict`, `service?: ServiceInfo`

- `SlotResponse`:
  - `start_time: str`, `end_time: str`

- Schémas legacy (compat): `BookingRequest`, `BookingOut`, `Reservation*`

### 3.3 Schémas – Disponibilités (app/schemas.py)

- `WeeklyAvailabilityCreate`:
  - `practitioner_id: int`, `days_of_week: List[DayOfWeek]`, `time_slots: List[TimeSlot]`, `start_date: date`, `end_date?: date`
  - Validators: `time_slots` (start < end)

- `MonthlyAvailabilityCreate`:
  - `practitioner_id: int`, `days_of_month: List[int]`, `time_slots: List[TimeSlot]`, `start_date: date`, `end_date?: date`
  - Validators: `days_of_month` (1..31), `time_slots` (start < end)

- `AvailabilityOut`:
  - `id: int`, `practitioner_id: int`, `start_datetime: datetime`, `end_datetime: datetime`, `type: str`, `is_recurring: bool`, `recurrence_pattern?: str`
  - `Config.from_attributes = True`

- `AvailabilityBulkResponse`:
  - `created_count: int`, `availabilities: List[AvailabilityOut]`, `message: str`

### 3.4 Schémas – Authentification (app/schemas.py)

- `LoginRequest`, `LoginResponse`, `RefreshTokenRequest`, `RefreshTokenResponse`, `TokenVerificationResponse`, `PractitionerUserResponse`, `CreatePractitionerUserRequest`, `ChangePasswordRequest`

### 3.5 Schémas – Bons cadeaux (app/schemas.py)

- `GiftVoucherBase` / `GiftVoucherCreate` (champs d’achat: montant, buyer info, recipient info, etc.)
- `GiftVoucherOut`:
  - `id: int`, `voucher_number: str`, `status: str`, `created_at: datetime`, `expires_at: date`, `used_at?: datetime`, `service?: ServiceOut`
  - `Config.from_attributes = True`

### 3.6 Schémas – Audit (app/schemas.py)

- `AuditLogResponse`:
  - `id: int`, `action: str`, `resource_type?: str`, `resource_id?: int`, `details?: str`, `success: bool`, `error_message?: str`, `created_at: datetime`
  - `Config.from_attributes = True`

## 4. Services métier

- `app/booking_service.py`, `app/availability_service.py`
- `app/services/`: `auth_service.py`, `booking_limit_service.py`, `buffer_service.py`, `daily_limits_service.py`, `email_service.py`, `email_templates.py`, `gift_voucher_service.py`, `questionnaire_service.py`, `room_service.py`, `voucher_pdf.py`
- Utilitaires: `app/utils/availability.py`

## 5. Routeurs (API)

Tous les endpoints ci-dessous sont disponibles sous le préfixe global `/api` (défini dans `app/main.py`). Certains routeurs déclarent un `prefix` additionnel.

### 5.1 `app/routers/services.py`
- `GET /api/__debug_services_router`
- `GET /api/categories`
- `GET /api/services` (paramètre optionnel `category_id`)
- `GET /api/services/{service_id}`
- `GET /api/categories/{category_slug}/services`

### 5.2 `app/routers/bookings.py`
- `GET /api/services-basic` (déprécié)
- `GET /api/slots` (query: `service_id`, `date`)
- `POST /api/bookings`
- `GET /api/bookings`
- `GET /api/bookings/{booking_id}`
- `DELETE /api/bookings`
- `DELETE /api/bookings/{booking_id}`

### 5.3 `app/routers/availability.py` (`prefix="/slots"`)
- `POST /api/slots/{practitioner_id}/availability/weekly`
- `POST /api/slots/{practitioner_id}/availability/exception`
- `GET /api/slots/{practitioner_id}/availability?date=YYYY-MM-DD`
- `GET /api/slots/{practitioner_id}/availability/all`
- `PUT /api/slots/{practitioner_id}/availability/{availability_id}`
- `DELETE /api/slots/{practitioner_id}/availability/{availability_id}`
- `GET /api/slots/{practitioner_id}`
- `POST /api/slots/availability/weekly` (création en masse)
- `POST /api/slots/availability/monthly` (création en masse)

### 5.4 `app/routers/daily_limits.py`
- `GET /api/daily-limits/check/{service_name}?target_date=YYYY-MM-DD`
- `GET /api/daily-limits/summary?target_date=YYYY-MM-DD`
- `GET /api/daily-limits/spa-baby/count?target_date=YYYY-MM-DD`
- `GET /api/daily-limits/massage/count?target_date=YYYY-MM-DD`
- `GET /api/daily-limits/massage/distribution?target_date=YYYY-MM-DD`
- `GET /api/daily-limits/massage/preferred-practitioner?target_date=YYYY-MM-DD`
- `GET /api/daily-limits/limits-config`

### 5.5 `app/routers/questionnaires.py`
- `GET /api/questionnaires/types`
- `GET /api/questionnaires/for-service/{service_name}`
- `GET /api/questionnaires/required/{service_name}`
- `POST /api/questionnaires/submit`
- `GET /api/questionnaires/response/{booking_id}`
- `GET /api/questionnaires/response/{booking_id}/details`
- `GET /api/questionnaires/validate-booking/{booking_id}`
- `POST /api/questionnaires/evaluate`
- `GET /api/questionnaires/prenatal-massage`
- `GET /api/questionnaires/spa-baby`
- `GET /api/questionnaires/wrapped-bath`

### 5.6 `app/routers/rooms.py`
- `GET /api/rooms`
- `GET /api/rooms/{room_id}`

### 5.7 `app/routers/payments.py`
- `POST /api/payments/create-intent`
- `POST /api/payments/webhook`
- `GET /api/payments/overview`
- `GET /api/payments/stripe/{payment_intent_id}`
- `POST /api/payments/resync/{p_type}/{entity_id}`

### 5.8 `app/routers/gift_vouchers.py`
- `POST /api/gift-vouchers`
- `GET /api/gift-vouchers/by-id/{voucher_id}`
- `GET /api/gift-vouchers/{voucher_number}`
- `GET /api/gift-vouchers/{voucher_number}/with-service`
- `POST /api/gift-vouchers/{voucher_number}/validate`
- `POST /api/gift-vouchers/{voucher_number}/use`
- `PUT /api/gift-vouchers/{voucher_id}/mark-paid`
- `GET /api/gift-vouchers/by-email/{email}`
- `GET /api/gift-vouchers/expiring/soon`
- `POST /api/gift-vouchers/expire-old`
- `GET /api/gift-vouchers/statistics/overview`
- `GET /api/gift-vouchers/generate/number`

### 5.9 `app/routers/auth.py`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/auth/verify`
- `POST /api/auth/refresh`
- `GET /api/auth/profile`
- `POST /api/auth/create-user`
- `POST /api/auth/change-password`

### 5.10 `app/routers/backoffice.py`
- `GET /api/backoffice/practitioners`
- `GET /api/backoffice/availabilities`
- `DELETE /api/backoffice/availabilities/{availability_id}`
- `GET /api/backoffice/bookings`
- `GET /api/backoffice/bookings/{booking_id}`
- `PUT /api/backoffice/bookings/{booking_id}/notes`
- `DELETE /api/backoffice/bookings/{booking_id}`
- `GET /api/backoffice/dashboard/stats`

### 5.11 `app/routers/admin.py` (opérations administratives)
- `POST /api/admin/auth/promote-admin`
- `POST /api/admin/populate-database`
- `GET /api/admin/database-status`
- `DELETE /api/admin/reset-reference-data`
- `DELETE /api/admin/auth/clear-users`
- `DELETE /api/admin/practitioners/{practitioner_id}`
- `DELETE /api/admin/practitioners/{practitioner_id}/force`
- `GET /api/admin/services/duplicates`
- `DELETE /api/admin/services/{service_id}`
- `GET /api/admin/rooms/all`
- `GET /api/admin/rooms/duplicates`
- `DELETE /api/admin/rooms/{room_id}`

## 6. Tests

- Racine des tests: `tests/`
  - Configuration: `pytest.ini`, `tests/conftest.py`
  - Fixtures: `tests/fixtures/{services.py, practitioners.py, rooms.py}`
  - Intégration: `tests/integration/{test_api_slots.py, test_availability_endpoints.py, test_booking_flow.py}`
  - Domaine: `tests/test_{auth, backoffice, booking_service, daily_limits, gift_vouchers, questionnaires, room_constraints, 2h_buffer}.py`

## 7. Déploiement & Opérations

- Documentation: `DEPLOYMENT.md`, `README_PRODUCTION_SETUP.md`
- Environnements: `.env.example` (variables DB, secrets, CORS, ...)
- Docker: `Dockerfile`
- Migrations: `alembic/`, `alembic.ini`
- Scripts d’outillage: `create_auth_tables.py`, `populate_production_data.py`, `reset_admin_password.py`, `check_db_structure.py`, etc.
