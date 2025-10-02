from io import BytesIO
from datetime import datetime
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.models import GiftVoucher


BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent
POTENTIAL_BACKGROUNDS = [
    BACKEND_ROOT / "assets" / "gift-card-template.png",
    BACKEND_ROOT / "app" / "assets" / "gift-card-template.png",
    PROJECT_ROOT / "douxcemomanfrontend" / "src" / "assets" / "gift-card-template.png",
]

BRAND_TEXT = colors.HexColor("#744A3B")
SUBDUED_TEXT = colors.HexColor("#725346")


def _format_amount(cents: Optional[int]) -> str:
    if cents is None:
        return "Montant libre"
    return f"{cents / 100:,.2f} €".replace(",", " ").replace(".", ",")


def _format_date(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, datetime):
        value = value.date()
    try:
        return value.strftime("%d/%m/%Y")
    except Exception:
        return str(value)


def _resolve_background() -> Optional[ImageReader]:
    for path in POTENTIAL_BACKGROUNDS:
        if path.exists():
            try:
                return ImageReader(str(path))
            except Exception:
                continue
    return None


def _draw_centered(pdf: canvas.Canvas, text: str, y: float, size: int, color=BRAND_TEXT, font="Helvetica-Bold") -> None:
    pdf.setFont(font, size)
    pdf.setFillColor(color)
    pdf.drawCentredString(pdf._pagesize[0] / 2, y, text)


def generate_voucher_pdf(voucher: GiftVoucher) -> bytes:
    """Render the gift voucher with Doux ce Moman branding."""

    buffer = BytesIO()

    background = _resolve_background()
    if background:
        img_width, img_height = background.getSize()
        pdf = canvas.Canvas(buffer, pagesize=(img_width, img_height))
        pdf.drawImage(background, 0, 0, width=img_width, height=img_height)
    else:
        # Fallback: simple colored card if no template found
        img_width = 1024
        img_height = 700
        pdf = canvas.Canvas(buffer, pagesize=(img_width, img_height))
        pdf.setFillColor(colors.HexColor("#F9F1ED"))
        pdf.rect(0, 0, img_width, img_height, fill=True, stroke=False)

    width, height = pdf._pagesize

    # Préparer les données
    recipient_name = f"{voucher.recipient_firstname or ''} {voucher.recipient_lastname or ''}".strip()
    if not recipient_name:
        # Fallback sur l'acheteur si pas de bénéficiaire
        recipient_name = f"{voucher.purchaser_firstname or ''} {voucher.purchaser_name or ''}".strip()
    if not recipient_name:
        recipient_name = "Destinataire"
    
    service_label = getattr(getattr(voucher, "service", None), "name", None) or "Service au choix"
    expiry_label = _format_date(voucher.expires_at)

    # Texte "Pour :" sous la ligne horizontale de "Carte cadeau"
    pour_y = height * 0.52  # Encore plus bas (était 0.58)
    pdf.setFont("Helvetica", 22)  # Police agrandie (était 18)
    pdf.setFillColor(SUBDUED_TEXT)
    pdf.drawCentredString(width / 2, pour_y, "Pour :")

    # Zone "Carte cadeau" - Nom du bénéficiaire
    name_y = height * 0.45
    _draw_centered(pdf, recipient_name.upper(), name_y, size=30, color=BRAND_TEXT, font="Helvetica-Bold")

    # Code du bon cadeau (encadré blanc) - REMONTÉ pour être plus près du nom
    code_box_width = width * 0.50
    code_box_height = 80
    code_box_y = height * 0.37  # Remonté de 0.33 à 0.37 (plus près du nom)
    code_box_x = (width - code_box_width) / 2
    pdf.setFillColor(colors.white)
    pdf.roundRect(code_box_x, code_box_y, code_box_width, code_box_height, 15, fill=True, stroke=False)
    _draw_centered(pdf, voucher.voucher_number, code_box_y + code_box_height / 2 - 10, size=32, color=BRAND_TEXT, font="Helvetica-Bold")

    # Informations sous le code - POLICES AGRANDIES (zone 1)
    pdf.setFont("Helvetica", 18)  # Augmenté de 16 à 18
    pdf.setFillColor(SUBDUED_TEXT)
    
    line_y = code_box_y - 35
    pdf.drawCentredString(width / 2, line_y, f"Valable jusqu'au {expiry_label}")
    
    line_y -= 30
    pdf.drawCentredString(width / 2, line_y, f"Pour : {service_label}")

    # Message personnalisé (si présent) - POLICE AGRANDIE
    if voucher.personal_message:
        line_y -= 42
        pdf.setFont("Helvetica-Oblique", 16)  # Augmenté de 14 à 16
        pdf.setFillColor(SUBDUED_TEXT)
        
        # Centrer le message
        lines = voucher.personal_message.strip().splitlines()
        for line in lines[:3]:  # Limiter à 3 lignes
            if line.strip():
                pdf.drawCentredString(width / 2, line_y, line.strip())
                line_y -= 22

    # Phrase d'instruction pour réserver (en bas, au-dessus de l'adresse) - POLICE AGRANDIE
    instruction_y = height * 0.12  # Juste au-dessus de l'adresse
    pdf.setFont("Helvetica", 14)  # Augmenté de 12 à 14
    pdf.setFillColor(SUBDUED_TEXT)
    pdf.drawCentredString(width / 2, instruction_y, "Rendez-vous sur www.douxcemoman.fr pour réserver votre séance")

    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return buffer.read()
