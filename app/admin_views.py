from sqladmin import ModelView
from app.models import Service, Practitioner, Room, Booking, ServiceCategory


class ServiceAdmin(ModelView, model=Service):
    name = "Service"
    name_plural = "Services"
    icon = "fa-solid fa-concierge-bell"
    # Use attribute names (strings) to avoid showing fully-qualified names
    column_list = [
        "id",
        "name",
        "category",
        "duration_minutes",
        "price",
        "requires_practitioners",
        "room_type_required",
        "is_active",
    ]
    column_searchable_list = ["name"]
    column_sortable_list = ["id", "name", "duration_minutes", "price"]
    column_labels = {
        "id": "ID",
        "name": "Nom",
        "category": "Catégorie",
        "duration_minutes": "Durée (min)",
        "price": "Prix (cents)",
        "requires_practitioners": "Nb praticiens",
        "room_type_required": "Type de salle requis",
        "is_active": "Actif",
    }
    column_formatters = {
        "room_type_required": lambda m, a: (m.room_type_required.value if m.room_type_required else "-"),
        "category": lambda m, a: (m.category.name if getattr(m, "category", None) else "-")
    }
    # Improve form relation selection with AJAX search on category name
    form_columns = [
        "name",
        "category",
        "description",
        "duration_minutes",
        "price",
        "requires_practitioners",
        "buffer_before_minutes",
        "buffer_after_minutes",
        "room_type_required",
        "is_active",
    ]
    form_ajax_refs = {
        "category": {"fields": ("name", "slug")}
    }


class ServiceCategoryAdmin(ModelView, model=ServiceCategory):
    name = "Catégorie"
    name_plural = "Catégories"
    icon = "fa-solid fa-layer-group"
    column_list = [
        "id",
        "name",
        "slug",
        "display_order",
        "is_active",
    ]
    column_searchable_list = ["name", "slug"]
    column_sortable_list = ["id", "display_order"]
    column_labels = {
        "id": "ID",
        "name": "Nom",
        "slug": "Slug",
        "display_order": "Ordre",
        "is_active": "Active",
    }


class PractitionerAdmin(ModelView, model=Practitioner):
    name = "Praticien"
    name_plural = "Praticiens"
    icon = "fa-solid fa-user-nurse"
    column_list = [
        "id",
        "name",
        "email",
        "is_active",
        "calendar_color",
    ]
    column_searchable_list = ["name", "email"]
    column_sortable_list = ["id", "name"]
    column_labels = {
        "id": "ID",
        "name": "Nom",
        "email": "Email",
        "is_active": "Actif",
        "calendar_color": "Couleur calendrier",
    }


class RoomAdmin(ModelView, model=Room):
    name = "Salle"
    name_plural = "Salles"
    icon = "fa-solid fa-door-open"
    column_list = [
        "id",
        "name",
        "room_type",
        "capacity",
        "is_active",
    ]
    column_searchable_list = ["name"]
    column_sortable_list = ["id", "capacity"]
    column_labels = {
        "id": "ID",
        "name": "Nom",
        "room_type": "Type de salle",
        "capacity": "Capacité",
        "is_active": "Active",
    }
    column_formatters = {
        "room_type": lambda m, a: (m.room_type.value if m.room_type else "-")
    }


class BookingAdmin(ModelView, model=Booking):
    name = "Réservation"
    name_plural = "Réservations"
    icon = "fa-solid fa-calendar-check"
    column_list = [
        "id",
        "start_datetime",
        "end_datetime",
        "status",
        "service",
        "room",
        "customer_name",
        "customer_email",
        "amount_paid_cents",
    ]
    column_searchable_list = ["customer_name", "customer_email"]
    column_sortable_list = ["id", "start_datetime", "end_datetime"]
    column_labels = {
        "id": "ID",
        "start_datetime": "Début",
        "end_datetime": "Fin",
        "status": "Statut",
        "service": "Prestation",
        "room": "Salle",
        "customer_name": "Client",
        "customer_email": "Email client",
        "amount_paid_cents": "Montant payé (cents)",
    }
    column_formatters = {
        "status": lambda m, a: (m.status.value if m.status else "-"),
        "service": lambda m, a: (m.service.name if getattr(m, "service", None) else "-"),
        "room": lambda m, a: (m.room.name if getattr(m, "room", None) else "-"),
    }
    # Human-readable values on detail view
    column_formatters_detail = {
        "status": lambda m, a: (m.status.value if m.status else "-"),
        "service": lambda m, a: (m.service.name if getattr(m, "service", None) else "-"),
        "room": lambda m, a: (m.room.name if getattr(m, "room", None) else "-"),
        "practitioners": lambda m, a: ", ".join([p.name for p in m.practitioners]) if getattr(m, "practitioners", None) else "-",
    }
    # Configure form to use AJAX searchable selects for relations
    form_columns = [
        "service",
        "room",
        "practitioners",
        "start_datetime",
        "end_datetime",
        "status",
        "customer_name",
        "customer_email",
        "customer_phone",
        "amount_paid_cents",
        "notes",
    ]
    form_ajax_refs = {
        "service": {"fields": ("name",)},
        "room": {"fields": ("name",)},
        "practitioners": {"fields": ("name",)},
    }
