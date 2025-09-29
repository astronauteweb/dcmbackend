from typing import Tuple, Optional, Sequence
from datetime import datetime

from app.models import Booking, GiftVoucher
from app.core.config import settings

DATE_FORMAT = "%d/%m/%Y"
TIME_FORMAT = "%Hh%M"

BRAND_COLOR = "#744A3B"
ACCENT_COLOR = "#C69A7B"
BACKGROUND_COLOR = "#F8F1EC"
TEXT_COLOR = "#4A3B36"

CONTACT_EMAIL = "contact@douxcemoman.fr"
CONTACT_PHONE = "06 28 97 99 07"
CONTACT_ADDRESS = "32 Rue Lyautey – 25870 Geneuille"

SIGNATURE_TEXT = (
    "\n\nBien à vous,\n"
    "L'équipe Doux ce Moman\n"
    f"Tél : {CONTACT_PHONE}\n"
    f"Email : {CONTACT_EMAIL}\n"
    f"{CONTACT_ADDRESS}\n"
)


def _add_signature_text(text_body: str) -> str:
    return text_body.rstrip() + SIGNATURE_TEXT


def _render_signature_html() -> str:
    lines = [
        "Bien à vous,",
        "<strong>L'équipe Doux ce Moman</strong>",
        f"Tél. : <a href=\"tel:+3330123456789\" style=\"color:{TEXT_COLOR}; text-decoration:none;\">{CONTACT_PHONE}</a>",
        f"Email : <a href=\"mailto:{CONTACT_EMAIL}\" style=\"color:{TEXT_COLOR}; text-decoration:none;\">{CONTACT_EMAIL}</a>",
        CONTACT_ADDRESS,
    ]
    return "".join(
        f"<p style=\"margin:0 0 10px 0; font-size:14px; line-height:22px; color:{TEXT_COLOR};\">{line}</p>"
        for line in lines
    )


def _html_email_wrapper(
    title: str,
    paragraphs: Sequence[str],
    footer: Optional[str] = None,
    extra_html: str = "",
    include_signature: bool = True,
) -> str:
    body_blocks = "".join(
        f"<p style=\"margin:0 0 12px 0; font-size:14px; line-height:22px; color:{TEXT_COLOR};\">{p}</p>"
        for p in paragraphs
        if p
    )
    footer_block = (
        f"<p style=\"margin-top:20px; font-size:12px; color:{TEXT_COLOR}; opacity:0.75;\">{footer}</p>"
        if footer
        else ""
    )
    logo_html = (
        f"<img src=\"{settings.email_logo_url}\" alt=\"Doux ce Moman\" style=\"max-height:64px; margin-bottom:16px;\" />"
        if settings.email_logo_url
        else ""
    )
    signature_html = _render_signature_html() if include_signature else ""

    return f"""
    <table role=\"presentation\" cellspacing=\"0\" cellpadding=\"0\" border=\"0\" width=\"100%\" style=\"background:{BACKGROUND_COLOR}; padding:32px 0; font-family:'Helvetica Neue', Helvetica, Arial, sans-serif;\">
      <tr>
        <td align=\"center\">
          <table role=\"presentation\" cellspacing=\"0\" cellpadding=\"0\" border=\"0\" width=\"520\" style=\"background:#FFFFFF; border-radius:16px; padding:32px 36px; box-shadow:0 12px 24px rgba(116,74,59,0.08);\">
            <tr>
              <td style=\"text-align:center;\">
                {logo_html}
                <h1 style=\"margin:0 0 16px 0; font-size:26px; color:{BRAND_COLOR}; font-weight:700; letter-spacing:0.5px;\">{title}</h1>
              </td>
            </tr>
            <tr>
              <td>
                {body_blocks}
                {extra_html}
                {signature_html}
                {footer_block}
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
    """


def _format_datetime(dt: datetime) -> Tuple[str, str]:
    if not dt:
        return ("", "")
    return dt.strftime(DATE_FORMAT), dt.strftime(TIME_FORMAT)


def booking_payment_success_email(booking: Booking) -> Tuple[str, str, str]:
    date_str, time_str = _format_datetime(booking.start_datetime)
    service_name = booking.service.name if getattr(booking, "service", None) else "votre prestation"

    subject = f"Confirmation de votre réservation chez Doux ce"
    text_body = (
        f"Bonjour {booking.customer_name},\n\n"
        f"Nous confirmons votre rendez-vous pour {service_name} le {date_str} à {time_str}.\n"
        "Nous avons bien reçu votre paiement.\n"
        "✨ Informations pratiques importantes \n"
        "Pour préserver l'hygiène et le confort de tous, les chaussures ne sont pas autorisées à l'intérieur du centre. \n Des surchausses sont mises à votre disposition à l'entrée.\n Par mesure de sécurité et d'hygiène, les poussettes ne peuvent pas être accueillies dans le local. \n Merci de votre compréhension 🤍"
    )
    text_body = _add_signature_text(text_body)
    html_body = _html_email_wrapper(
        "Réservation confirmée",
        [
            f"Bonjour <strong>{booking.customer_name}</strong>,",
            f"Nous confirmons votre rendez-vous pour <strong>{service_name}</strong> le <strong>{date_str}</strong> à <strong>{time_str}</strong>.",
            "Nous avons bien reçu votre paiement.",
            "✨ Informations pratiques importantes",
            "Pour préserver l'hygiène et le confort de tous, les chaussures ne sont pas autorisées à l'intérieur du centre.",
            "Des surchausses sont mises à votre disposition à l'entrée.",
            "Par mesure de sécurité et d'hygiène, les poussettes ne peuvent pas être accueillies dans le local.",
            "Merci de votre compréhension 🤍",

        ],
        footer="À très bientôt chez Doux ce Moman !",
    )
    return subject, html_body, text_body


def booking_payment_failed_email(booking: Booking) -> Tuple[str, str, str]:
    date_str, time_str = _format_datetime(booking.start_datetime)
    service_name = booking.service.name if getattr(booking, "service", None) else "votre prestation"

    subject = f"Paiement non abouti pour votre réservation {booking.id}"
    text_body = (
        f"Bonjour {booking.customer_name},\n\n"
        "Le paiement de votre réservation n'a pas abouti. Le créneau a été libéré.\n"
        f"Rendez-vous initialement prévu pour {service_name} le {date_str} à {time_str}.\n\n"
        "Vous pouvez recommencer une réservation depuis notre site ou nous contacter pour être accompagnés.\n"
    )
    text_body = _add_signature_text(text_body)
    html_body = _html_email_wrapper(
        "Paiement non abouti",
        [
            f"Bonjour <strong>{booking.customer_name}</strong>,",
            "Le paiement de votre réservation n'a pas abouti et le créneau a été libéré.",
            f"Rendez-vous initialement prévu pour <strong>{service_name}</strong> le <strong>{date_str}</strong> à <strong>{time_str}</strong>.",
            "Vous pouvez recommencer une réservation depuis notre site ou nous contacter pour être accompagnés.",
        ],
        footer="Nous restons à votre écoute pour toute question.",
    )
    return subject, html_body, text_body


def voucher_payment_success_email(voucher: GiftVoucher) -> Tuple[str, str, str]:
    subject = f"Confirmation d'achat de votre bon cadeau {voucher.voucher_number}"
    recipient_full_name = f"{voucher.recipient_firstname or ''} {voucher.recipient_lastname or ''}".strip()
    recipient_line = (
        f"Ce bon est destiné à {recipient_full_name}.\n" if recipient_full_name else ""
    )
    text_body = (
        f"Bonjour {voucher.purchaser_firstname} {voucher.purchaser_name},\n\n"
        "Merci pour votre achat ! Votre paiement a été confirmé.\n"
        f"Le bon cadeau {voucher.voucher_number} d'un montant de {(voucher.amount_cents or 0)/100:.2f} € est désormais valide.\n"
        f"{recipient_line}"
        "Vous trouverez ci-joint le bon cadeau au format PDF contenant toutes les informations utiles.\n"
    )
    text_body = _add_signature_text(text_body)
    html_body = _html_email_wrapper(
        "Merci pour votre achat",
        [
            f"Bonjour <strong>{voucher.purchaser_firstname} {voucher.purchaser_name}</strong>,",
            "Nous confirmons la bonne réception de votre paiement.",
            f"Votre bon cadeau <strong>{voucher.voucher_number}</strong> d'un montant de <strong>{(voucher.amount_cents or 0)/100:.2f} €</strong> est désormais actif.",
            f"Ce bon est destiné à <strong>{recipient_full_name}</strong>." if recipient_full_name else "",
            "Vous le trouverez en pièce jointe au format PDF pour le conserver ou le transmettre au bénéficiaire.",
        ],
        footer="Doux ce Moman – Des instants bien-être à partager."
    )
    return subject, html_body, text_body


def voucher_payment_failed_email(voucher: GiftVoucher) -> Tuple[str, str, str]:
    subject = f"Paiement non abouti pour le bon cadeau {voucher.voucher_number}"
    text_body = (
        f"Bonjour {voucher.purchaser_firstname} {voucher.purchaser_name},\n\n"
        f"Le paiement de votre bon cadeau {voucher.voucher_number} n'a pas abouti et le bon a été désactivé.\n"
        "Vous pouvez recommencer une réservation depuis notre site ou nous contacter pour être accompagnés.\n"
    )
    text_body = _add_signature_text(text_body)
    html_body = _html_email_wrapper(
        "Paiement non abouti",
        [
            f"Bonjour <strong>{voucher.purchaser_firstname} {voucher.purchaser_name}</strong>,",
            f"Le paiement du bon cadeau <strong>{voucher.voucher_number}</strong> n'a pas pu être finalisé.",
            "Le bon a été désactivé par sécurité. Vous pouvez recommencer une réservation depuis notre site ou nous contacter pour être accompagnés.",
        ],
        footer="Notre équipe reste disponible pour vous aider."
    )
    return subject, html_body, text_body


def voucher_delivery_email(voucher: GiftVoucher, download_link: Optional[str] = None) -> Tuple[str, str, str]:
    amount_euros = (voucher.amount_cents or 0) / 100
    subject = f"Votre bon cadeau {voucher.voucher_number}"
    link_section = (
        f"<p>Téléchargez votre bon : <a href=\"{download_link}\">Télécharger</a></p>"
        if download_link else ""
    )
    text_body = (
        f"Bonjour {voucher.purchaser_firstname} {voucher.purchaser_name},\n\n"
        f"Vous trouverez ci-joint votre bon cadeau {voucher.voucher_number} d'un montant de {amount_euros:.2f} €.\n"
        "Conservez-le précieusement ou transmettez-le au bénéficiaire de votre choix.\n"
        f"Validité : jusqu'au {_format_datetime(voucher.expires_at)[0] if voucher.expires_at else '-'}\n"
        "Merci pour votre confiance.\n"
    )
    text_body = _add_signature_text(text_body)
    expiry_str = _format_datetime(voucher.expires_at)[0] if voucher.expires_at else "-"
    html_body = _html_email_wrapper(
        "Votre bon cadeau est prêt",
        [
            f"Bonjour <strong>{voucher.purchaser_firstname} {voucher.purchaser_name}</strong>,",
            f"Vous trouverez en pièce jointe votre bon cadeau <strong>{voucher.voucher_number}</strong>.",
            f"Montant : <strong>{amount_euros:.2f} €</strong>" if amount_euros else "",
            f"Valable jusqu'au <strong>{expiry_str}</strong>.",
            "Vous pouvez le transmettre librement au bénéficiaire de votre choix et réserver directement sur notre site.",
        ],
        footer="Doux ce Moman – Prenez soin de ceux que vous aimez.",
        extra_html=link_section,
    )
    return subject, html_body, text_body
