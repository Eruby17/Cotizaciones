import streamlit as st
import base64
import hashlib
import hmac
import json
import secrets
import requests
import math
import re
import unicodedata
import pandas as pd
from zoneinfo import ZoneInfo

from datetime import date, datetime, timezone, timedelta
from email.message import EmailMessage
from urllib.parse import urlencode

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


# ============================================================
# CONFIGURACIÓN GENERAL
# ============================================================

st.set_page_config(
    page_title="Casa Dorada Quotation",
    page_icon="✉️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# GMAIL OAUTH SCOPES
# ============================================================

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.compose",
]


# ============================================================
# IMPUESTOS
# ============================================================

TAX_RATE = 0.30


# ============================================================
# LOGO
# ============================================================

EMAIL_LOGO_URL = (
    "https://umutu.com/wp-content/uploads/2021/02/Logo-2-3.png"
)


# ============================================================
# ROOM TYPES
# ============================================================

ROOM_TYPES = {

    "Standard Pool View": {
        "default_inclusions": [
            "Free Wi-Fi",
            "Free Valet Parking",
        ],
        "360_url": "",
    },

    "Standard Two Double Beds Garden View": {
        "default_inclusions": [
            "Free Wi-Fi",
            "Free Valet Parking",
        ],
        "360_url": (
            "https://my.matterport.com/show/?m=6Zo1QcjJvS3"
        ),
    },

    "Junior Suite": {
        "default_inclusions": [
            "Free Wi-Fi",
            "Free Valet Parking",
        ],
        "360_url": (
            "https://my.matterport.com/models/"
            "asDp8M3WB35?section=media&mediasection=showcase"
        ),
    },

    "One Bedroom Suite": {
        "default_inclusions": [
            "Free Wi-Fi",
            "Free Valet Parking",
        ],
        "360_url": (
            "https://my.matterport.com/models/"
            "Atpb4Tt7URH?section=media&mediasection=showcase"
        ),
    },

    "One Bedroom Plus": {
        "default_inclusions": [
            "Free Wi-Fi",
            "Free Valet Parking",
        ],
        "360_url": "",
    },

    "Executive Suite": {
        "default_inclusions": [
            "Free Wi-Fi",
            "Free Valet Parking",
        ],
        "360_url": (
            "https://my.matterport.com/show/?m=KeDqsnXnaMC"
        ),
    },

    "Two Bedroom Suite": {
        "default_inclusions": [
            "Free Wi-Fi",
            "Free Valet Parking",
        ],
        "360_url": (
            "https://my.matterport.com/models/v5byckDjTex"
        ),
    },

    "One Bedroom Penthouse": {
        "default_inclusions": [
            "Free Wi-Fi",
            "Free Valet Parking",
        ],
        "360_url": (
            "https://my.matterport.com/show/?m=1fiBeobaV6D"
        ),
    },

    "Two Bedroom Penthouse": {
        "default_inclusions": [
            "Free Wi-Fi",
            "Free Valet Parking",
        ],
        "360_url": (
            "https://my.matterport.com/show/?m=oXToa8PNnKL"
        ),
    },
}


# ============================================================
# BENEFICIOS
# ============================================================

AVAILABLE_INCLUSIONS = [

    "Free Wi-Fi",

    "Free Valet Parking",

    "Free Breakfast Buffet at Maydan Restaurant",

    "30% discount on food and beverages "
    "(does not apply to room service, minibar, or other promotions)",

    "20% discount on food and beverages "
    "(does not apply to room service, minibar, or other promotions)",

    "25% discount at Saltwater Spa "
    "(50 and 80 minute massages)",

    "30% discount at Saltwater Spa "
    "(50 and 80 minute massages)",

    "All Inclusive Package",

    "30% Discount for Room Service",

    "Free Spa Access (Wet Areas)",

    "20% discount at Saltwater Spa "
    "(No Salon Services)",

    "Buy one Full Body Massage 80 minutes at Saltwater Spa "
    "and the second is free",

    "USD $100.00 Food and Beverage Credit "
    "(This credit is non-transferable and non-redeemable "
    "for cash, credits are non-cumulative, per reservation)",

    "USD $100.00 Dining Credit "
    "(This credit is non-transferable and non-redeemable "
    "for cash, credits are non-cumulative, per reservation)",

    "$100.00 USD Dinner Credit at 12 Tribes "
    "(This credit is non-transferable and non-redeemable "
    "for cash, credits are non-cumulative, per reservation)",

    "Round Trip Transportation",

    "One Way Transportation",

    "Romantic Three-Course Dinner on the Beach",

    "1 Seasonal Fruit Amenity per Stay",

    "Minibar includes" " (8 soft drinks, 4 bottles of water, 6 domestic beers and 2 daily coffee kits)" ,

    "Minibar 12 drinks included per day "
    "(4 beers, 4 soft drinks and 4 bottles of water)",

    "1 bottle of house wine upon arrival per stay "
    "(bottle available in stock)",
]


# ============================================================
# SERVICIOS ADICIONALES
# ============================================================

ADDITIONAL_SERVICES = {

    "Round Trip Transportation": 267.00,

    "One Way Transportation": 149.00,

    "Early Check In": 130.00,

    "Late Check Out": 130.00,

}

# ============================================================
# TIPO DE CAMBIO Y CALCULADORA DE SERVICIOS
# ============================================================
EXCHANGE_RATE = 17.00  # Puedes cambiar este número o enlazarlo a la interfaz después

def get_service_price(service, currency):
    """Obtiene el precio del servicio y lo convierte a MXN si es necesario."""
    base_price_usd = ADDITIONAL_SERVICES.get(service, 0.0)
    
    if currency == "MXN":
        return base_price_usd * EXCHANGE_RATE
    else:
        return base_price_usd

# ============================================================
# DEPOSIT POLICIES
# ============================================================

DEPOSIT_POLICIES = [

    "The deposit for the whole stay with taxes included "
    "is required upon booking.",

    "The deposit for the first night with taxes included "
    "is required upon booking.",

]


# ============================================================
# CANCELLATION POLICIES
# ============================================================

# ============================================================
# CANCELLATION POLICIES
# ============================================================

CANCELLATION_POLICIES = [

    "Non-refundable, no modifications are allowed. "
    "In case of early departure or no show, "
    "no reimbursement will apply.",

    "Reservations can be canceled 4 days before arrival "
    "free of charge. 1 night stay (tax included) penalty "
    "charge if canceled less than 4 days before arrival.",

    "Reservations can be canceled 14 days before arrival "
    "free of charge. 1 night stay (tax included) penalty "
    "charge if canceled less than 14 days before arrival.",

    "Reservations can be cancelled 45 days prior to arrival "
    "without charge. Full stay (tax included) charges "
    "penalty if cancelled less than 45 days prior to arrival. "
    "Time is based on the property's local time.",

]


# ============================================================
# TRANSLATIONS DICTIONARY
# ============================================================

TRANSLATIONS = {
    "en": {
        "custom_quotation": "Your Custom Quotation",
        "reservation_confirmation": "Reservation Confirmation",
        "dear": "Hola",
        "quote_intro": "Thank you for considering Casa Dorada Los Cabos Resort & Spa for your upcoming stay. Please find below your personalized quotation and available options.",
        "conf_intro": "Thank you for choosing Casa Dorada Los Cabos Resort & Spa, please find below the details of your reservation.",
        "your_stay": "Your Stay",
        "reservation_details": "Reservation Details",
        "guests": "Guests",
        "adults": "Adults",
        "children": "Children",
        "nights": "Nights",
        "night": "Night",
        "arrival": "Arrival",
        "departure": "Departure",
        "available_options": "Available Options",
        "option": "Option",
        "room_type": "Room Type",
        "rate_details": "Rate Details",
        "rate_before_taxes": "Rate per night before taxes",
        "rate_with_taxes": "Rate per night taxes included",
        "number_nights": "Number of nights",
        "stay_total": "Stay total taxes included",
        "included": "Included",
        "included_benefits": "Included Benefits",
        "additional_services": "Additional Services",
        "additional_total": "Additional services total",
        "total_amount": "TOTAL AMOUNT",
        "deposit_policy": "Deposit Policy",
        "cancellation_policy": "Cancellation Policy",
        "quote_valid": "Quote valid until",
        "conf_number": "Confirmation Number",
        "payment_status": "Payment Status",
        "deposit": "Deposit",
        "balance_due": "Balance Due",
        "special_requests": "Special Requests",
        "no_inclusions": "No inclusions selected",
        "no_services": "No additional services",
        "view_room": "VIEW ROOM",
        "Complete_Payment": "Complete Payment",
        "fully_paid": "Fully Paid",
        "first_night_deposit": "First Night Deposit",
        "fully_paid_policy": "Reservation is fully paid.",
        "first_night_policy": "Reservation is guaranteed with the first night deposit, balance to pay due check in: ",
        "cancel_map": {
            "Non-refundable, no modifications are allowed. In case of early departure or no show, no reimbursement will apply.": "Non-refundable, no modifications are allowed. In case of early departure or no show, no reimbursement will apply.",
            "Reservations can be canceled 4 days before arrival free of charge. 1 night stay (tax included) penalty charge if canceled less than 4 days before arrival.": "Reservations can be canceled 4 days before arrival free of charge. 1 night stay (tax included) penalty charge if canceled less than 4 days before arrival.",
            "Reservations can be canceled 14 days before arrival free of charge. 1 night stay (tax included) penalty charge if canceled less than 14 days before arrival.": "Reservations can be canceled 14 days before arrival free of charge. 1 night stay (tax included) penalty charge if canceled less than 14 days before arrival.",
            "Reservations can be cancelled 45 days prior to arrival without charge. Full stay (tax included) charges penalty if cancelled less than 45 days prior to arrival. Time is based on the property's local time.": "Reservations can be cancelled 45 days prior to arrival without charge. Full stay (tax included) charges penalty if cancelled less than 45 days prior to arrival. Time is based on the property's local time."
        },
        "inclusions_map": {
            "Free Wi-Fi": "Free Wi-Fi",
            "Free Valet Parking": "Free Valet Parking",
            "Free Breakfast Buffet at Maydan Restaurant": "Free Breakfast Buffet at Maydan Restaurant",
            "30% discount on food and beverages (does not apply to room service, minibar, or other promotions)": "30% discount on food and beverages (does not apply to room service, minibar, or other promotions)",
            "25% discount on food and beverages (does not apply to room service, minibar, or other promotions)": "25% discount on food and beverages (does not apply to room service, minibar, or other promotions)",
            "25% discount at Saltwater Spa (50 and 80 minute massages)": "25% discount at Saltwater Spa (50 and 80 minute massages)",
            "30% discount at Saltwater Spa (50 and 80 minute massages)": "30% discount at Saltwater Spa (50 and 80 minute massages)",
            "All Inclusive Package": "All Inclusive Package",
            "30% Discount for Room Service": "30% Discount for Room Service",
            "Free Spa Access (Wet Areas)": "Free Spa Access (Wet Areas)",
            "20% discount at Saltwater Spa (No Salon Services)": "20% discount at Saltwater Spa (No Salon Services)",
            "Buy one Full Body Massage 80 minutes at Saltwater Spa and the second is free": "Buy one Full Body Massage 80 minutes at Saltwater Spa and the second is free",
            "USD $100.00 Food and Beverage Credit (This credit is non-transferable and non-redeemable for cash, credits are non-cumulative, per reservation)": "USD $100.00 Food and Beverage Credit (This credit is non-transferable and non-redeemable for cash, credits are non-cumulative, per reservation)",
            "USD $100.00 Dining Credit (This credit is non-transferable and non-redeemable for cash, credits are non-cumulative, per reservation)": "USD $100.00 Dining Credit (This credit is non-transferable and non-redeemable for cash, credits are non-cumulative, per reservation)",
            "$100.00 USD Dinner Credit at 12 Tribes (This credit is non-transferable and non-redeemable for cash, credits are non-cumulative, per reservation)": "$100.00 USD Dinner Credit at 12 Tribes (This credit is non-transferable and non-redeemable for cash, credits are non-cumulative, per reservation)",
            "Round Trip Transportation": "Round Trip Transportation",
            "One Way Transportation": "One Way Transportation",
            "Romantic Three-Course Dinner on the Beach": "Romantic Three-Course Dinner on the Beach",
            "1 Seasonal Fruit Amenity per Stay": "1 Seasonal Fruit Amenity per Stay",
            "12 drinks included per day (4 beers, 4 soft drinks and 4 bottles of water)": "12 drinks included per day (4 beers, 4 soft drinks and 4 bottles of water)",
            "1 bottle of house wine upon arrival per stay (bottle available in stock)": "1 bottle of house wine upon arrival per stay (bottle available in stock)"
        },
        "services_map": {
            "Round Trip Transportation": "Round Trip Transportation",
            "One Way Transportation": "One Way Transportation",
            "Early Check In": "Early Check In",
            "Late Check Out": "Late Check Out"
        }
    },
    "es": {
        "custom_quotation": "Su Cotización Personalizada",
        "reservation_confirmation": "Confirmación de Reservación",
        "dear": "Hola",
        "quote_intro": "Gracias por considerar a Casa Dorada Los Cabos Resort & Spa para su próxima estadía. A continuación encontrará su cotización personalizada y las opciones disponibles.",
        "conf_intro": "Estamos encantados de confirmar su reservación en Casa Dorada Los Cabos Resort & Spa.",
        "your_stay": "Su Estadía",
        "reservation_details": "Detalles de la Reservación",
        "guests": "Huéspedes",
        "adults": "Adultos",
        "children": "Niños",
        "nights": "Noches",
        "night": "Noche",
        "arrival": "Llegada",
        "departure": "Salida",
        "available_options": "Opciones Disponibles",
        "option": "Opción",
        "room_type": "Tipo de Habitación",
        "rate_details": "Detalles de la Tarifa",
        "rate_before_taxes": "Tarifa por noche sin impuestos",
        "rate_with_taxes": "Tarifa por noche con impuestos",
        "number_nights": "Número de noches",
        "stay_total": "Total de la estadía con impuestos",
        "included": "Incluye",
        "included_benefits": "Beneficios Incluidos",
        "additional_services": "Servicios Adicionales",
        "additional_total": "Total de servicios adicionales",
        "total_amount": "MONTO TOTAL",
        "deposit_policy": "Política de Depósito",
        "cancellation_policy": "Política de Cancelación",
        "quote_valid": "Cotización válida hasta",
        "conf_number": "Número de Confirmación",
        "payment_status": "Estado de Pago",
        "deposit": "Depósito",
        "balance_due": "Saldo Pendiente",
        "special_requests": "Solicitudes Especiales",
        "no_inclusions": "Sin inclusiones seleccionadas",
        "no_services": "Sin servicios adicionales",
        "view_room": "VER HABITACIÓN",
        "Complete_Payment": "Completar Pago de Su Reserva",
        "fully_paid": "Pagado en su totalidad",
        "first_night_deposit": "Depósito de la primera noche",
        "fully_paid_policy": "La reservación está totalmente pagada.",
        "first_night_policy": "La reservación está garantizada con el depósito de la primera noche, saldo a pagar al check in: ",
        "cancel_map": {
            "Non-refundable, no modifications are allowed. In case of early departure or no show, no reimbursement will apply.": "No reembolsable, no se permiten modificaciones. En caso de salida anticipada o no presentarse (no show), no aplicará ningún reembolso.",
            "Reservations can be canceled 4 days before arrival free of charge. 1 night stay (tax included) penalty charge if canceled less than 4 days before arrival.": "Puede cancelar sin cargo hasta 4 días antes de su llegada. Si cancela con menos de 4 días de anticipación, aplicará una penalidad de 1 noche de estancia (impuestos incluidos).",
            "Reservations can be canceled 14 days before arrival free of charge. 1 night stay (tax included) penalty charge if canceled less than 14 days before arrival.": "Puede cancelar sin cargo hasta 14 días antes de su llegada. Si cancela con menos de 14 días de anticipación, aplicará una penalidad de 1 noche de estancia (impuestos incluidos).",
            "Reservations can be cancelled 45 days prior to arrival without charge. Full stay (tax included) charges penalty if cancelled less than 45 days prior to arrival. Time is based on the property's local time.": "Puede cancelar sin cargo hasta 45 días antes de su llegada. Si cancela con menos de 45 días de anticipación, aplicará una penalidad por el total de la estancia (impuestos incluidos). El horario se basa en la hora local del hotel."
        },
        "inclusions_map": {
            "Free Wi-Fi": "Wi-Fi gratis",
            "Free Valet Parking": "Valet Parking gratis",
            "Free Breakfast Buffet at Maydan Restaurant": "Desayuno Buffet gratis en el Restaurante Maydan",
            "30% discount on food and beverages (does not apply to room service, minibar, or other promotions)": "30% de descuento en alimentos y bebidas (no aplica en room service, minibar ni otras promociones)",
            "25% discount on food and beverages (does not apply to room service, minibar, or other promotions)": "25% de descuento en alimentos y bebidas (no aplica en room service, minibar ni otras promociones)",
            "25% discount at Saltwater Spa (50 and 80 minute massages)": "25% de descuento en Saltwater Spa (masajes de 50 y 80 minutos)",
            "30% discount at Saltwater Spa (50 and 80 minute massages)": "30% de descuento en Saltwater Spa (masajes de 50 y 80 minutos)",
            "All Inclusive Package": "Paquete Todo Incluido",
            "30% Discount for Room Service": "30% de descuento en Room Service",
            "Free Spa Access (Wet Areas)": "Acceso gratis al Spa (Áreas húmedas)",
            "20% discount at Saltwater Spa (No Salon Services)": "20% de descuento en Saltwater Spa (No aplica en servicios de salón)",
            "Buy one Full Body Massage 80 minutes at Saltwater Spa and the second is free": "Compre un Masaje de Cuerpo Completo de 80 min en Saltwater Spa y el segundo es gratis",
            "USD $100.00 Food and Beverage Credit (This credit is non-transferable and non-redeemable for cash, credits are non-cumulative, per reservation)": "$100.00 USD de Crédito en Alimentos y Bebidas (Intransferible, no canjeable por efectivo, no acumulable)",
            "USD $100.00 Dining Credit (This credit is non-transferable and non-redeemable for cash, credits are non-cumulative, per reservation)": "$100.00 USD de Crédito para Cenas (Intransferible, no canjeable por efectivo, no acumulable)",
            "$100.00 USD Dinner Credit at 12 Tribes (This credit is non-transferable and non-redeemable for cash, credits are non-cumulative, per reservation)": "$100.00 USD de Crédito para Cena en 12 Tribes (Intransferible, no canjeable por efectivo, no acumulable)",
            "Round Trip Transportation": "Transportación Redonda",
            "One Way Transportation": "Transportación Sencilla",
            "Romantic Three-Course Dinner on the Beach": "Cena Romántica de Tres Tiempos en la Playa",
            "1 Seasonal Fruit Amenity per Stay": "1 Amenidad de Fruta de Temporada por Estancia",
            "12 drinks included per day (4 beers, 4 soft drinks and 4 bottles of water)": "12 bebidas incluidas por día (4 cervezas, 4 refrescos y 4 botellas de agua)",
            "1 bottle of house wine upon arrival per stay (bottle available in stock)": "1 botella de vino de la casa a la llegada por estancia"
        },
        "services_map": {
            "Round Trip Transportation": "Transportación Redonda",
            "One Way Transportation": "Transportación Sencilla",
            "Early Check In": "Check In Anticipado",
            "Late Check Out": "Check Out Tardío"
        }
    }
}


# ============================================================
# CSS
# ============================================================

st.markdown(
    """
    <style>

    .stApp {
        background:
            radial-gradient(
                circle at top right,
                rgba(47, 73, 105, 0.25),
                transparent 35%
            ),
            #101827;
        color: #f8fafc;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        padding-left: 2rem;
        padding-right: 2rem;
        max-width: 1450px;
        margin-left: 0 !important;
        margin-right: auto !important;
    }

    section[data-testid="stSidebar"] {
        background: #0a1220;
        border-right: 1px solid #273449;
    }

    section[data-testid="stSidebar"] * {
        color: #f8fafc;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div,
    div[data-baseweb="select"] > div {
        background-color: #182235 !important;
        border-color: #334155 !important;
    }

    input,
    textarea {
        color: #f8fafc !important;
    }

    div[data-baseweb="select"] span {
        color: #f8fafc !important;
    }

    label {
        color: #cbd5e1 !important;
        font-weight: 500 !important;
        text-align: left !important;
    }

    div[data-testid="stCheckbox"] {
        background: #151f30;
        border: 1px solid #2b394d;
        border-radius: 8px;
        padding: 6px 10px;
        margin-bottom: 6px;
        text-align: left !important;
    }

    div[data-testid="stCheckbox"]:hover {
        border-color: #64748b;
        background: #1b293d;
    }

    .stButton > button {
        border-radius: 9px;
        border: 1px solid #475569;
        background: #1e293b;
        color: #f8fafc;
        font-weight: 600;
        min-height: 42px;
    }

    .stButton > button:hover {
        border-color: #94a3b8;
        color: white;
    }

    .connected-box {
        background: rgba(22, 163, 74, 0.12);
        border: 1px solid rgba(34, 197, 94, 0.35);
        border-radius: 10px;
        padding: 12px;
        margin-bottom: 15px;
    }

    .connected-title {
        color: #86efac;
        font-weight: 700;
        font-size: 14px;
    }

    .connected-email {
        color: #bbf7d0;
        font-size: 13px;
        margin-top: 3px;
        word-break: break-all;
    }

    div[data-testid="stMetric"] {
        background: #151f30;
        border: 1px solid #2b394d;
        border-radius: 9px;
        padding: 10px 12px;
        text-align: left !important;
    }

    div[data-testid="stMetric"] label,
    div[data-testid="stMetric"] div {
        text-align: left !important;
    }

    hr {
        border-color: #293548 !important;
    }

    h1, h2, h3, h4, h5, h6,
    p,
    div,
    span {
        text-align: left;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# GOOGLE OAUTH CONFIG
# ============================================================

def get_oauth_config():

    config = st.secrets["google_oauth"]

    return {
        "client_id": config["client_id"],
        "client_secret": config["client_secret"],
        "redirect_uri": config["redirect_uri"],
    }


def get_state_secret():

    return get_oauth_config()[
        "client_secret"
    ].encode("utf-8")


# ============================================================
# SUPABASE CONFIG
# ============================================================

def get_supabase_config():

    if "supabase" not in st.secrets:
        return None

    config = st.secrets["supabase"]

    return {
        "url": config["url"].rstrip("/"),
        "key": config["service_role_key"],
    }


# ============================================================
# SUPABASE HEADERS
# ============================================================

def get_supabase_headers(
    prefer=None,
):

    config = get_supabase_config()

    if not config:
        return None

    headers = {

        "apikey":
            config["key"],

        "Authorization":
            f"Bearer {config['key']}",

        "Content-Type":
            "application/json",
    }

    if prefer:

        headers["Prefer"] = prefer

    return headers


# ============================================================
# SUPABASE TOKEN STORAGE
# ============================================================

def save_refresh_token(
    email,
    refresh_token,
):

    if not email or not refresh_token:
        return False

    config = get_supabase_config()

    if not config:
        return False

    endpoint = (
        f"{config['url']}/rest/v1/google_tokens"
    )

    headers = get_supabase_headers(
        "resolution=merge-duplicates,return=minimal"
    )

    now = datetime.now(timezone.utc).isoformat()

    payload = {

        "email":
            email.lower().strip(),

        "refresh_token":
            refresh_token,

        "created_at":
            now,

        "updated_at":
            now,
    }

    try:

        response = requests.post(

            endpoint,

            headers=headers,

            json=payload,

            timeout=15,
        )

        if response.status_code in [
            200,
            201,
            204,
        ]:

            return True

        st.session_state.supabase_save_error = (
            f"HTTP {response.status_code}: "
            f"{response.text}"
        )

        return False

    except Exception as e:

        st.session_state.supabase_save_error = str(e)

        return False


def get_saved_refresh_token(
    email,
):

    if not email:
        return None

    config = get_supabase_config()

    if not config:
        return None

    endpoint = (
        f"{config['url']}/rest/v1/google_tokens"
    )

    headers = get_supabase_headers()

    params = {

        "email":
            f"eq.{email.lower().strip()}",

        "select":
            "refresh_token",

        "limit":
            "1",
    }

    try:

        response = requests.get(

            endpoint,

            headers=headers,

            params=params,

            timeout=15,
        )

        if response.status_code != 200:

            st.session_state.supabase_get_error = (
                f"HTTP {response.status_code}: "
                f"{response.text}"
            )

            return None

        data = response.json()

        if not data:
            return None

        return data[0].get(
            "refresh_token"
        )

    except Exception as e:

        st.session_state.supabase_get_error = str(e)

        return None


# ============================================================
# QUOTATIONS & CONFIRMATIONS DATABASE
# ============================================================

def generate_quotation_number():

    today = datetime.now(timezone.utc)

    date_part = today.strftime(
        "%y%m%d"
    )

    random_part = (
        secrets.randbelow(9000)
        + 1000
    )

    return (
        f"CD{date_part}-{random_part}"
    )


def generate_confirmation_number():

    today = datetime.now(timezone.utc)

    date_part = today.strftime(
        "%y%m%d"
    )

    random_part = (
        secrets.randbelow(9000)
        + 1000
    )

    return (
        f"CN{date_part}-{random_part}"
    )


def prepare_options_for_database(
    options,
    nights,
):

    database_options = []

    for option in options:

        calculations = (
            calculate_rate_values(
                option[
                    "stay_total_tax_included"
                ],
                nights,
            )
        )

        services_total = sum(

            get_service_price(service, option.get("currency", "USD"))
            for service in option["selected_services"]

        )

        final_total = (

            calculations[
                "total_with_tax"
            ]

            + services_total
        )

        database_options.append({

            "room_type":
                option[
                    "room_type"
                ],

            # Campo nuevo dentro del JSON options; no requiere cambio SQL.
            "currency": option.get("currency"),

            "adults":
                int(option.get(
                    "adults", 2
                )),

            "children":
                int(option.get(
                    "children", 0
                )),

            "valid_until":
                str(
                    option[
                        "valid_until"
                    ]
                ),

            "stay_total_tax_included":
                float(
                    option[
                        "stay_total_tax_included"
                    ]
                ),

            "nightly_before_tax":
                float(
                    calculations[
                        "nightly_before_tax"
                    ]
                ),

            "nightly_taxes_included":
                float(
                    calculations[
                        "nightly_with_tax"
                    ]
                ),

            "stay_total_before_tax":
                float(
                    calculations[
                        "total_before_tax"
                    ]
                ),

            "taxes":
                float(
                    calculations[
                        "taxes"
                    ]
                ),

            "selected_inclusions":
                option[
                    "selected_inclusions"
                ],

            "selected_services":
                option[
                    "selected_services"
                ],

            "additional_services_total":
                float(
                    services_total
                ),

            "final_total":
                float(
                    final_total
                ),

            "deposit_policy":
                option[
                    "deposit_policy"
                ],

            "cancellation_policy":
                option[
                    "cancellation_policy"
                ],

            "payment_url":
                option[
                    "payment_url"
                ],

            "room_360_url":
                option[
                    "room_360_url"
                ],
        })

    return database_options


def save_quotation_to_supabase(
    guest_name,
    guest_email,
    arrival,
    departure,
    nights,
    adults,
    children,
    options,
    created_by,
    status="QUOTED",
):

    config = get_supabase_config()

    if not config:
        return None

    endpoint = (
        f"{config['url']}/rest/v1/quotations"
    )

    headers = get_supabase_headers(
        "return=representation"
    )

    database_options = (
        prepare_options_for_database(
            options,
            nights,
        )
    )

    quotation_number = (
        generate_quotation_number()
    )

    payload = {

        "quotation_number":
            quotation_number,

        "guest_name":
            guest_name,

        "guest_email":
            guest_email,

        "arrival":
            str(arrival),

        "departure":
            str(departure),

        "nights":
            int(nights),

        "adults":
            int(adults),

        "children":
            int(children),

        "options":
            database_options,

        "total_amount":
            None,

        "payment_url":
            None,

        "status":
            status,

        "created_by":
            created_by,
    }

    try:

        response = requests.post(

            endpoint,

            headers=headers,

            json=payload,

            timeout=20,
        )

        if response.status_code not in [
            200,
            201,
        ]:

            st.session_state[
                "quotation_database_error"
            ] = (
                f"HTTP {response.status_code}: "
                f"{response.text}"
            )

            return None

        data = response.json()

        if not data:
            return None

        quotation = data[0]
        admin_get_supabase_rows.clear()
        return quotation

    except Exception as e:

        st.session_state[
            "quotation_database_error"
        ] = str(e)

        return None


# ============================================================
# UPDATE EXISTING QUOTATION
# ============================================================

def update_quotation_in_supabase(
    quotation_number,
    guest_name,
    guest_email,
    arrival,
    departure,
    nights,
    options,
    status,
):

    config = get_supabase_config()

    if not config:
        return None

    endpoint = f"{config['url']}/rest/v1/quotations"

    headers = get_supabase_headers(
        "return=representation"
    )

    database_options = prepare_options_for_database(
        options,
        nights,
    )

    first_option = options[0] if options else {}

    payload = {
        "guest_name": guest_name,
        "guest_email": guest_email,
        "arrival": str(arrival),
        "departure": str(departure),
        "nights": int(nights),
        "adults": int(first_option.get("adults", 2)),
        "children": int(first_option.get("children", 0)),
        "options": database_options,
        "status": status,
    }

    params = {
        "quotation_number": f"eq.{quotation_number}"
    }

    try:

        response = requests.patch(
            endpoint,
            headers=headers,
            params=params,
            json=payload,
            timeout=20,
        )

        if response.status_code not in [200, 204]:

            st.session_state[
                "quotation_database_error"
            ] = (
                f"HTTP {response.status_code}: "
                f"{response.text}"
            )

            return None

        admin_get_supabase_rows.clear()
        if response.status_code == 204:
            return {
                "quotation_number": quotation_number
            }

        data = response.json()

        if not data:
            return {
                "quotation_number": quotation_number
            }

        return data[0]

    except Exception as e:

        st.session_state[
            "quotation_database_error"
        ] = str(e)

        return None


def search_quotations_in_supabase(search_term):
    
    config = get_supabase_config()

    if not config:
        return []

    endpoint = f"{config['url']}/rest/v1/quotations"

    headers = get_supabase_headers()

    term = search_term.strip()
    
    params = {
        "or": f"(quotation_number.ilike.*{term}*,guest_name.ilike.*{term}*,guest_email.ilike.*{term}*)",
        "order": "created_at.desc",
        "limit": "20",
    }
    
    try:

        response = requests.get(
            endpoint, 
            headers=headers, 
            params=params, 
            timeout=15
        )

        if response.status_code != 200:

            st.session_state["quotation_database_error"] = f"HTTP {response.status_code}: {response.text}"
            return []

        return response.json()

    except Exception as e:

        st.session_state["quotation_database_error"] = str(e)
        return []


def update_quotation_status(quotation_number, status="CONFIRMED"):

    config = get_supabase_config()

    if not config:
        return False
        
    endpoint = f"{config['url']}/rest/v1/quotations"

    headers = get_supabase_headers()

    params = {
        "quotation_number": f"eq.{quotation_number}"
    }

    payload = {
        "status": status
    }
    
    try:

        response = requests.patch(
            endpoint, 
            headers=headers, 
            params=params, 
            json=payload, 
            timeout=15
        )

        if response.status_code in [200, 204]:
            admin_get_supabase_rows.clear()
            return True
        return False

    except Exception:

        return False


def save_confirmation_to_supabase(
    confirmation_number,
    quotation_number,
    guest_name,
    guest_email,
    arrival,
    departure,
    nights,
    adults,
    children,
    room_type,
    rate_per_night,
    stay_total,
    first_night_amount,
    balance_due,
    payment_status,
    comments,
    special_requests,
    additional_services,
    created_by,
    rooms=None,
    confirmed_by=None,
):

    config = get_supabase_config()

    if not config:
        return None

    endpoint = f"{config['url']}/rest/v1/confirmations"

    headers = get_supabase_headers("return=representation")

    payload = {
        "confirmation_number": confirmation_number,
        "quotation_number": quotation_number,
        "guest_name": guest_name,
        "guest_email": guest_email,
        "arrival": str(arrival),
        "departure": str(departure),
        "nights": int(nights),
        "adults": int(adults),
        "children": int(children),
        "room_type": room_type,
        "rooms": rooms,
        "rate_per_night": float(rate_per_night),
        "stay_total": float(stay_total),
        "first_night_amount": float(first_night_amount),
        "balance_due": float(balance_due),
        "payment_status": payment_status,
        "comments": comments,
        "special_requests": special_requests,
        "additional_services": additional_services,
        "status": "CONFIRMED",
        "created_by": created_by,
        "confirmed_by": confirmed_by or created_by,
    }

    try:

        response = requests.post(
            endpoint, 
            headers=headers, 
            json=payload, 
            timeout=20
        )

        if response.status_code not in [200, 201]:

            st.session_state["quotation_database_error"] = f"HTTP {response.status_code}: {response.text}"
            return None

        data = response.json()

        if not data:
            return None

        admin_get_supabase_rows.clear()
        return data[0]

    except Exception as e:

        st.session_state["quotation_database_error"] = str(e)
        return None


# ============================================================
# IDENTIDAD DEL USUARIO
# ============================================================

def get_logged_in_email():

    try:

        if (
            hasattr(st, "user")
            and st.user.is_logged_in
        ):

            email = st.user.email

            if email:

                email = (
                    email
                    .lower()
                    .strip()
                )

                if not email.endswith(
                    "@casadorada.com"
                ):

                    return None

                return email

    except Exception:

        pass

    return None


# ============================================================
# VALIDACIÓN DE USUARIO
# ============================================================

def validate_logged_in_user():

    try:

        if (
            hasattr(st, "user")
            and st.user.is_logged_in
        ):

            authenticated_email = (
                st.user.email
            )

            if authenticated_email:

                authenticated_email = (
                    authenticated_email
                    .lower()
                    .strip()
                )

                if not authenticated_email.endswith(
                    "@casadorada.com"
                ):

                    st.error(
                        "This account is not authorized. "
                        "Please use your @casadorada.com account."
                    )

                    st.logout()

                    st.stop()

                return authenticated_email

    except Exception:

        pass

    return None


# ============================================================
# BASE64
# ============================================================

def b64url_encode(data):

    return base64.urlsafe_b64encode(
        data
    ).decode().rstrip("=")


def b64url_decode(value):

    padding = "=" * (
        -len(value) % 4
    )

    return base64.urlsafe_b64decode(
        value + padding
    )


# ============================================================
# OAUTH STATE
# ============================================================

def sign_state(payload):

    payload_json = json.dumps(
        payload,
        separators=(",", ":"),
    ).encode("utf-8")

    encoded = b64url_encode(
        payload_json
    )

    signature = hmac.new(
        get_state_secret(),
        encoded.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    return (
        encoded
        + "."
        + b64url_encode(signature)
    )


def verify_state(state):

    try:

        encoded, signature = (
            state.split(
                ".",
                1,
            )
        )

        expected = hmac.new(
            get_state_secret(),
            encoded.encode("utf-8"),
            hashlib.sha256,
        ).digest()

        received = b64url_decode(
            signature
        )

        if not hmac.compare_digest(
            expected,
            received,
        ):

            return None

        payload = json.loads(
            b64url_decode(
                encoded
            ).decode("utf-8")
        )

        created_at = payload.get(
            "created_at",
            0,
        )

        current_time = (
            datetime.now(timezone.utc).timestamp()
        )

        if (
            current_time
            - float(created_at)
            > 900
        ):

            return None

        return payload

    except Exception:

        return None


# ============================================================
# GOOGLE GMAIL LOGIN URL
# ============================================================

def get_google_login_url():

    code_verifier = (
        secrets.token_urlsafe(64)
        .replace("-", "")
        .replace("_", "")
    )

    code_challenge = (
        b64url_encode(
            hashlib.sha256(
                code_verifier.encode(
                    "utf-8"
                )
            ).digest()
        )
    )

    payload = {

        "code_verifier":
            code_verifier,

        "created_at":
            datetime.now(timezone.utc).timestamp(),
    }

    signed_state = sign_state(
        payload
    )

    config = get_oauth_config()

    params = {

        "client_id":
            config["client_id"],

        "redirect_uri":
            config["redirect_uri"],

        "response_type":
            "code",

        "scope":
            " ".join(
                GMAIL_SCOPES
            ),

        "access_type":
            "offline",

        "include_granted_scopes":
            "false",

        "prompt":
            "consent",

        "state":
            signed_state,

        "code_challenge":
            code_challenge,

        "code_challenge_method":
            "S256",
    }

    return (
        "https://accounts.google.com/"
        "o/oauth2/v2/auth?"
        + urlencode(params)
    )


# ============================================================
# CREDENTIALS TO DICT
# ============================================================

def credentials_to_dict(
    credentials,
):

    return {

        "token":
            credentials.token,

        "expiry": credentials.expiry.isoformat() if credentials.expiry else None,

        "refresh_token":
            credentials.refresh_token,

        "token_uri":
            credentials.token_uri,

        "client_id":
            credentials.client_id,

        "client_secret":
            credentials.client_secret,

        "scopes":
            credentials.scopes,
    }


# ============================================================
# EXECUTE PENDING ACTIONS CORE LOGIC
# ============================================================

def execute_pending_quote():

    pending_quote = st.session_state.get("pending_quote")
    pending_action = st.session_state.get("pending_action")
    logged_email = get_logged_in_email()
    
    if not pending_quote or not pending_action:
        return False
        
    try:

        if pending_action == "draft":

            save_gmail_draft(
                to_email=pending_quote["guest_email"],
                subject=pending_quote["subject"],
                html_body=pending_quote["email_html"],
                plain_text_body=pending_quote["plain_text_email"],
            )

            quotation = save_quotation_to_supabase(
                guest_name=pending_quote["guest_name"],
                guest_email=pending_quote["guest_email"],
                arrival=pending_quote["arrival"],
                departure=pending_quote["departure"],
                nights=pending_quote["nights"],
                adults=pending_quote["options"][0].get("adults", 2) if pending_quote.get("options") else pending_quote.get("adults", 2),
                children=pending_quote["options"][0].get("children", 0) if pending_quote.get("options") else pending_quote.get("children", 0),
                options=pending_quote["options"],
                created_by=logged_email,
                status="QUOTED",
            )

            st.session_state.pending_quote = None
            st.session_state.pending_action = None

            if quotation:
                st.session_state.auto_draft_success = quotation["quotation_number"]
            else:
                st.session_state.auto_draft_success = "Draft saved successfully in Gmail."

        elif pending_action == "send":

            send_gmail_message(
                to_email=pending_quote["guest_email"],
                subject=pending_quote["subject"],
                html_body=pending_quote["email_html"],
                plain_text_body=pending_quote["plain_text_email"],
            )

            quotation = save_quotation_to_supabase(
                guest_name=pending_quote["guest_name"],
                guest_email=pending_quote["guest_email"],
                arrival=pending_quote["arrival"],
                departure=pending_quote["departure"],
                nights=pending_quote["nights"],
                adults=pending_quote["options"][0].get("adults", 2) if pending_quote.get("options") else pending_quote.get("adults", 2),
                children=pending_quote["options"][0].get("children", 0) if pending_quote.get("options") else pending_quote.get("children", 0),
                options=pending_quote["options"],
                created_by=logged_email,
                status="SENT",
            )

            st.session_state.pending_quote = None
            st.session_state.pending_action = None

            if quotation:
                st.session_state.auto_send_success = quotation["quotation_number"]
            else:
                st.session_state.auto_send_success = "Email sent successfully."

        return True

    except Exception as e:

        st.session_state.pending_action_error = str(e)
        st.session_state.pending_quote = None
        st.session_state.pending_action = None
        return False


# ============================================================
# EXECUTE PENDING MODIFIED QUOTATION
# ============================================================

def execute_pending_modified_quote():

    pending_quote = st.session_state.get(
        "pending_modified_quote"
    )
    pending_action = st.session_state.get(
        "pending_action"
    )

    if not pending_quote or pending_action != "modify_draft":
        return False

    try:

        save_gmail_draft(
            to_email=pending_quote["guest_email"],
            subject=pending_quote["subject"],
            html_body=pending_quote["email_html"],
            plain_text_body=pending_quote["plain_text_email"],
        )

        quotation = update_quotation_in_supabase(
            quotation_number=pending_quote["quotation_number"],
            guest_name=pending_quote["guest_name"],
            guest_email=pending_quote["guest_email"],
            arrival=pending_quote["arrival"],
            departure=pending_quote["departure"],
            nights=pending_quote["nights"],
            options=pending_quote["options"],
            status=pending_quote["status"],
        )

        if not quotation:
            raise Exception(
                "The Gmail draft was created, but the quotation "
                "could not be updated in Supabase."
            )

        quotation_number = pending_quote[
            "quotation_number"
        ]

        st.session_state.pending_modified_quote = None
        st.session_state.pending_action = None
        st.session_state.modify_selected_quote = None
        st.session_state.modify_search_results = []
        st.session_state.modify_success = (
            f"Quotation #{quotation_number} was updated and "
            "saved as a new Gmail draft."
        )

        return True

    except Exception as e:

        st.session_state.pending_action_error = str(e)
        st.session_state.pending_modified_quote = None
        st.session_state.pending_action = None
        return False


def execute_pending_confirmation():

    pending_confirmation = st.session_state.get("pending_confirmation")
    pending_action = st.session_state.get("pending_action")
    logged_email = get_logged_in_email()
    
    if not pending_confirmation or not pending_action:
        return False
        
    try:

        if pending_action == "draft":

            save_gmail_draft(
                to_email=pending_confirmation["guest_email"],
                subject=pending_confirmation["subject"],
                html_body=pending_confirmation["email_html"],
                plain_text_body=pending_confirmation["plain_text_email"],
            )

        elif pending_action == "send":

            send_gmail_message(
                to_email=pending_confirmation["guest_email"],
                subject=pending_confirmation["subject"],
                html_body=pending_confirmation["email_html"],
                plain_text_body=pending_confirmation["plain_text_email"],
            )
        
        conf = save_confirmation_to_supabase(
            confirmation_number=pending_confirmation["confirmation_number"],
            quotation_number=pending_confirmation["quotation_number"],
            guest_name=pending_confirmation["guest_name"],
            guest_email=pending_confirmation["guest_email"],
            arrival=pending_confirmation["arrival"],
            departure=pending_confirmation["departure"],
            nights=pending_confirmation["nights"],
            adults=pending_confirmation["adults"],
            children=pending_confirmation["children"],
            room_type=pending_confirmation["room_type"],
            rate_per_night=pending_confirmation["rate_per_night"],
            stay_total=pending_confirmation["stay_total"],
            first_night_amount=pending_confirmation["first_night_amount"],
            balance_due=pending_confirmation["balance_due"],
            payment_status=pending_confirmation["payment_status"],
            comments=pending_confirmation["comments"],
            special_requests=pending_confirmation["special_requests"],
            additional_services=pending_confirmation["additional_services"],
            created_by=(pending_confirmation.get("quoted_by") or "Sin asignar"
                        if pending_confirmation["quotation_number"] else logged_email),
            confirmed_by=logged_email,
            rooms=pending_confirmation.get("rooms"),
        )
        
        if conf and pending_confirmation["quotation_number"]:

            update_quotation_status(pending_confirmation["quotation_number"], "CONFIRMED")
            
        st.session_state.pending_confirmation = None
        st.session_state.pending_action = None
        
        if conf:

            if pending_action == "draft":
                st.session_state.conf_auto_draft_success = conf["confirmation_number"]
            else:
                st.session_state.conf_auto_send_success = conf["confirmation_number"]

        else:

            if pending_action == "draft":
                st.session_state.conf_auto_draft_success = "Action completed, but database save failed."
            else:
                st.session_state.conf_auto_send_success = "Action completed, but database save failed."

        return True

    except Exception as e:

        st.session_state.pending_action_error = str(e)
        st.session_state.pending_confirmation = None
        st.session_state.pending_action = None
        return False


# ============================================================
# PROCESS GOOGLE GMAIL CALLBACK
# ============================================================

def process_google_callback():

    code = st.query_params.get(
        "code"
    )

    state = st.query_params.get(
        "state"
    )

    if not code or not state:
        return False

    payload = verify_state(
        state
    )

    if not payload:

        st.error(
            "No fue posible validar la sesión de Google."
        )

        return False

    code_verifier = payload.get(
        "code_verifier"
    )

    if not code_verifier:

        st.error(
            "No se encontró el código de seguridad de OAuth."
        )

        return False

    try:

        config = get_oauth_config()

        token_response = requests.post(

            "https://oauth2.googleapis.com/token",

            data={

                "code":
                    code,

                "client_id":
                    config["client_id"],

                "client_secret":
                    config["client_secret"],

                "redirect_uri":
                    config["redirect_uri"],

                "grant_type":
                    "authorization_code",

                "code_verifier":
                    code_verifier,
            },

            timeout=20,
        )

        if token_response.status_code != 200:

            raise Exception(
                "Google token exchange failed "
                f"(HTTP {token_response.status_code}): "
                f"{token_response.text}"
            )

        token_data = (
            token_response.json()
        )

        access_token = (
            token_data.get(
                "access_token"
            )
        )

        refresh_token = (
            token_data.get(
                "refresh_token"
            )
        )

        if not access_token:

            raise Exception(
                "Google did not return an access token."
            )

        if not refresh_token:

            raise Exception(
                "Google did not return a refresh token. "
                "Please authorize Gmail again."
            )

        credentials = Credentials(

            token=access_token,

            refresh_token=refresh_token,

            token_uri=(
                "https://oauth2.googleapis.com/token"
            ),

            client_id=config[
                "client_id"
            ],

            client_secret=config[
                "client_secret"
            ],

            scopes=GMAIL_SCOPES,
        )

        service = build(

            "gmail",
            "v1",
            credentials=credentials,
        )

        profile = (
            service.users()
            .getProfile(
                userId="me"
            )
            .execute()
        )

        email = profile.get(
            "emailAddress"
        )

        if not email:

            raise Exception(
                "No fue posible obtener el email de Gmail."
            )

        email = (
            email
            .lower()
            .strip()
        )

        if not email.endswith(
            "@casadorada.com"
        ):

            st.error(
                "The Gmail account must be a "
                "@casadorada.com account."
            )

            st.query_params.clear()

            return False

        logged_email = (
            get_logged_in_email()
        )

        if not logged_email:

            st.error(
                "Please sign in with your "
                "@casadorada.com account first."
            )

            st.query_params.clear()

            return False

        if email != logged_email:

            st.error(
                "The Gmail account must match "
                "your authenticated @casadorada.com account."
            )

            st.query_params.clear()

            return False

        saved = save_refresh_token(

            email=email,

            refresh_token=refresh_token,
        )

        if not saved:

            error_detail = (
                st.session_state.get(
                    "supabase_save_error"
                )
            )

            st.error(
                "Gmail was authorized, but the "
                "connection could not be saved."
            )

            if error_detail:

                with st.expander(
                    "Technical details"
                ):

                    st.code(
                        error_detail
                    )

            st.query_params.clear()

            return False

        st.session_state.google_credentials = (
            credentials_to_dict(
                credentials
            )
        )

        st.session_state.google_email = email

        st.session_state.google_connected = True

        st.session_state.gmail_auth_error = None

        st.session_state.supabase_get_error = None

        st.query_params.clear()

        if st.session_state.get("pending_quote"):

            execute_pending_quote()

        elif st.session_state.get("pending_modified_quote"):

            execute_pending_modified_quote()

        elif st.session_state.get("pending_confirmation"):

            execute_pending_confirmation()

        return True

    except Exception as e:

        st.session_state.gmail_auth_error = str(e)

        st.error(
            f"Error connecting Gmail: {e}"
        )

        return False


# ============================================================
# GET CREDENTIALS
# ============================================================

def get_credentials():

    logged_email = (
        get_logged_in_email()
    )

    if not logged_email:
        return None

    logged_email = (
        logged_email
        .lower()
        .strip()
    )

    data = (
        st.session_state.get(
            "google_credentials"
        )
    )

    if data and st.session_state.get("google_email") == logged_email:

        credentials = Credentials(

            token=data.get(
                "token"
            ),
            expiry=datetime.fromisoformat(data["expiry"]) if data.get("expiry") else None,

            refresh_token=data.get(
                "refresh_token"
            ),

            token_uri=data.get(
                "token_uri"
            ),

            client_id=data.get(
                "client_id"
            ),

            client_secret=data.get(
                "client_secret"
            ),

            scopes=data.get(
                "scopes"
            ),
        )

        if credentials.valid and data.get("expiry"):
            return credentials

        if credentials.refresh_token:

            try:

                credentials.refresh(
                    Request()
                )

                st.session_state.google_credentials = (
                    credentials_to_dict(
                        credentials
                    )
                )

                st.session_state.google_connected = True

                return credentials

            except Exception as e:

                st.session_state.google_credentials = None

                st.session_state.google_connected = False

                st.session_state.gmail_auth_error = (
                    str(e)
                )

    refresh_token = (
        get_saved_refresh_token(
            logged_email
        )
    )

    if not refresh_token:
        return None

    config = get_oauth_config()

    credentials = Credentials(

        token=None,

        refresh_token=refresh_token,

        token_uri=(
            "https://oauth2.googleapis.com/token"
        ),

        client_id=config[
            "client_id"
        ],

        client_secret=config[
            "client_secret"
        ],

        scopes=GMAIL_SCOPES,
    )

    try:

        credentials.refresh(
            Request()
        )

        st.session_state.google_credentials = (
            credentials_to_dict(
                credentials
            )
        )

        st.session_state.google_email = (
            logged_email
        )

        st.session_state.google_connected = True

        st.session_state.gmail_auth_error = None

        return credentials

    except Exception as e:

        st.session_state.google_credentials = None

        st.session_state.google_connected = False

        st.session_state.gmail_auth_error = (
            str(e)
        )

        return None


# ============================================================
# GMAIL SERVICE
# ============================================================

def get_gmail_service():

    credentials = (
        get_credentials()
    )

    if not credentials:
        return None

    try:

        service = build(

            "gmail",
            "v1",
            credentials=credentials,
        )

        service.users().getProfile(
            userId="me"
        ).execute()

        return service

    except Exception as e:

        st.session_state.gmail_auth_error = (
            str(e)
        )

        st.session_state.google_connected = False

        return None


# ============================================================
# CONNECTED EMAIL
# ============================================================

def get_connected_email():

    credentials = (
        get_credentials()
    )

    if not credentials:
        return None

    try:

        service = build(

            "gmail",
            "v1",
            credentials=credentials,
        )

        profile = (
            service.users()
            .getProfile(
                userId="me"
            )
            .execute()
        )

        email = profile.get(
            "emailAddress"
        )

        if not email:
            return None

        email = (
            email
            .lower()
            .strip()
        )

        if not email.endswith(
            "@casadorada.com"
        ):
            return None

        logged_email = (
            get_logged_in_email()
        )

        if (
            logged_email
            and email != logged_email
        ):
            return None

        st.session_state.google_email = email

        st.session_state.google_connected = True

        return email

    except Exception as e:

        st.session_state.google_connected = False

        st.session_state.gmail_auth_error = (
            str(e)
        )

        return None


# ============================================================
# RATE CALCULATIONS
# ============================================================

def calculate_rate_values(
    stay_total_tax_included,
    nights,
):

    try:

        total_with_tax = float(
            stay_total_tax_included
        )

    except Exception:

        total_with_tax = 0.0

    try:

        number_nights = int(
            nights
        )

    except Exception:

        number_nights = 1

    if number_nights <= 0:

        number_nights = 1

    total_before_tax = (
        total_with_tax
        / (1 + TAX_RATE)
    )

    taxes = (
        total_with_tax
        - total_before_tax
    )

    nightly_with_tax = (
        total_with_tax
        / number_nights
    )

    nightly_before_tax = (
        total_before_tax
        / number_nights
    )

    return {

        "total_with_tax":
            total_with_tax,

        "total_before_tax":
            total_before_tax,

        "taxes":
            taxes,

        "nightly_with_tax":
            nightly_with_tax,

        "nightly_before_tax":
            nightly_before_tax,
    }


# ============================================================
# MONEY
# ============================================================

def money(value, currency="USD"):

    try:

        return "${:,.2f} {}".format(
            float(value),
            currency
        )

    except Exception:

        return "$0.00 {}".format(currency)


# ============================================================
# HTML ESCAPE
# ============================================================

def html_escape(value):

    if value is None:
        return ""

    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#039;")
    )


# ============================================================
# DATE FORMAT
# ============================================================

def format_date_email(value, lang="en"):

    if not value:
        return ""

    try:

        if isinstance(value, date):

            d = value

        else:

            d = datetime.strptime(
                str(value),
                "%Y-%m-%d"
            ).date()

        if lang == "es":

            months_es = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
            return f"{d.day} de {months_es[d.month-1]} de {d.year}"

        else:

            return d.strftime(
                "%B %d, %Y"
            )

    except Exception:

        return str(value)


# ============================================================
# OPTION HTML
# ============================================================

def build_option_html(
    option_number,
    room_type,
    valid_until,
    nights,
    stay_total_tax_included,
    selected_inclusions,
    selected_services,
    deposit_policy,
    cancellation_policy,
    payment_url,
    room_360_url,
    lang="en",
    currency="USD",
    adults=2,
    children=0
):

    t = TRANSLATIONS[lang]

    calculations = calculate_rate_values(stay_total_tax_included, nights)
    total_with_tax = calculations["total_with_tax"]
    nightly_with_tax = calculations["nightly_with_tax"]
    nightly_before_tax = calculations["nightly_before_tax"]

    guest_summary = f"{adults} {t['adults']}"
    if children > 0:
        guest_summary += f" + {children} {t['children']}"

    # --- TRADUCCIÓN DE INCLUSIONES ---
    inclusions_html = ""
    for inclusion in selected_inclusions:
        translated_inc = t.get('inclusions_map', {}).get(inclusion, inclusion)
        inclusions_html += f"""
        <li style="margin-bottom:7px; color:#444444; font-size:14px; line-height:1.4;">
            {html_escape(translated_inc)}
        </li>
        """

    if not inclusions_html:
        inclusions_html = f"""
        <li style="color:#777777; font-size:14px;">
            {t["no_inclusions"]}
        </li>
        """

    # --- TRADUCCIÓN DE SERVICIOS ADICIONALES Y CALCULADORA ---
    services_html = ""
    additional_services_total = 0.0

    for service in selected_services:
        # AQUÍ USAMOS LA CALCULADORA NUEVA
        price = get_service_price(service, currency)
        
        additional_services_total += price
        translated_srv = t.get('services_map', {}).get(service, service)
        
        services_html += f"""
        <tr>
            <td style="padding:6px 0; color:#555555; font-size:14px; text-align:left;">
                {html_escape(translated_srv)}
            </td>
            <td style="padding:6px 0; color:#222222; font-size:14px; text-align:right;">
                {money(price, currency)}
            </td>
        </tr>
        """

    if not services_html:
        services_html = f"""
        <tr>
            <td colspan="2" style="padding:6px 0; color:#777777; font-size:14px; text-align:left;">
                {t["no_services"]}
            </td>
        </tr>
        """

    # --- TRADUCCIÓN DE CANCELACIÓN ---
    translated_cancel = t.get('cancel_map', {}).get(cancellation_policy, cancellation_policy)

    final_total = total_with_tax + additional_services_total

    buttons_html = ""
    if room_360_url:
        buttons_html += f"""
        <a href="{html_escape(room_360_url)}" target="_blank"
           style="display:inline-block; background:#ffffff; color:#1f4f78; border:1px solid #1f4f78; text-decoration:none; padding:11px 18px; border-radius:5px; font-size:13px; font-weight:bold; margin-right:7px;">
           {t["view_room"]}
        </a>
        """

    if payment_url:
        buttons_html += f"""
        <a href="{html_escape(payment_url)}" target="_blank"
           style="display:inline-block; background:#c9a227; color:#ffffff; text-decoration:none; padding:12px 18px; border-radius:5px; font-size:13px; font-weight:bold;">
           {t["Complete_Payment"]}
        </a>
        """

    return f"""
    <table width="100%" cellpadding="0" cellspacing="0" border="0" style="border:1px solid #dddddd; background:#ffffff; margin-bottom:22px;">
        <tr>
            <td style="padding:20px; text-align:left;">
                <div style="color:#1f4f78; font-size:18px; font-weight:bold; margin-bottom:5px; text-align:left;">
                    {t["option"]} {option_number}
                </div>
                <div style="color:#333333; font-size:20px; font-weight:bold; margin-bottom:18px; text-align:left;">
                    {html_escape(room_type)}
                </div>
                <div style="color:#1f4f78; font-size:15px; font-weight:bold; margin-bottom:8px; text-align:left;">
                    {t["rate_details"]}
                </div>
                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                    <tr>
                        <td style="padding:6px 0; color:#555555; font-size:14px; text-align:left;">{t["rate_before_taxes"]}</td>
                        <td style="padding:6px 0; color:#222222; font-size:14px; text-align:right;">{money(nightly_before_tax, currency)}</td>
                    </tr>
                    <tr>
                        <td style="padding:6px 0; color:#555555; font-size:14px; text-align:left;">{t["rate_with_taxes"]}</td>
                        <td style="padding:6px 0; color:#222222; font-size:14px; text-align:right; font-weight:bold;">{money(nightly_with_tax, currency)}</td>
                    </tr>
                    <tr>
                        <td style="padding:6px 0; color:#555555; font-size:14px; text-align:left;">{t["number_nights"]}</td>
                        <td style="padding:6px 0; color:#222222; font-size:14px; text-align:right;">{html_escape(nights)}</td>
                    </tr>
                    <tr>
                        <td style="padding:6px 0; color:#555555; font-size:14px; text-align:left;">{t["guests"]}</td>
                        <td style="padding:6px 0; color:#222222; font-size:14px; text-align:right;">{html_escape(guest_summary)}</td>
                    </tr>
                    <tr>
                        <td style="border-top:1px solid #eeeeee; padding:10px 0 6px 0; color:#1f4f78; font-size:15px; font-weight:bold; text-align:left;">{t["stay_total"]}</td>
                        <td style="border-top:1px solid #eeeeee; padding:10px 0 6px 0; color:#1f4f78; font-size:16px; text-align:right; font-weight:bold;">{money(total_with_tax, currency)}</td>
                    </tr>
                </table>

                <div style="margin-top:20px; margin-bottom:8px; color:#1f4f78; font-size:15px; font-weight:bold; text-align:left;">
                    {t["included"]}
                </div>
                <ul style="padding-left:22px; margin-top:8px; margin-bottom:20px; text-align:left;">
                    {inclusions_html}
                </ul>

                <div style="margin-top:20px; margin-bottom:8px; color:#1f4f78; font-size:15px; font-weight:bold; text-align:left;">
                    {t["additional_services"]}
                </div>
                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                    {services_html}
                    <tr>
                        <td style="border-top:1px solid #eeeeee; padding-top:10px; color:#555555; font-size:14px; font-weight:bold; text-align:left;">{t["additional_total"]}</td>
                        <td style="border-top:1px solid #eeeeee; padding-top:10px; color:#222222; font-size:14px; text-align:right; font-weight:bold;">{money(additional_services_total, currency)}</td>
                    </tr>
                </table>

                <div style="margin-top:18px; padding:15px; background:#f5f7fa;">
                    <table width="100%" cellpadding="0" cellspacing="0" border="0">
                        <tr>
                            <td style="color:#1f4f78; font-size:17px; font-weight:bold; text-align:left;">{t["total_amount"]}</td>
                            <td style="color:#1f4f78; font-size:20px; font-weight:bold; text-align:right;">{money(final_total, currency)}</td>
                        </tr>
                    </table>
                </div>

                <div style="margin-top:20px; padding-top:15px; border-top:1px solid #eeeeee; text-align:left;">
                    <div style="color:#1f4f78; font-size:14px; font-weight:bold; margin-bottom:6px; text-align:left;">{t["deposit_policy"]}</div>
                    <div style="color:#555555; font-size:13px; line-height:1.5; text-align:left;">{html_escape(deposit_policy)}</div>
                    
                    <div style="color:#1f4f78; font-size:14px; font-weight:bold; margin-top:15px; margin-bottom:6px; text-align:left;">{t["cancellation_policy"]}</div>
                    <div style="color:#555555; font-size:13px; line-height:1.5; text-align:left;">{html_escape(translated_cancel)}</div>
                </div>

                <div style="margin-top:20px; text-align:left;">
                    {buttons_html}
                </div>

                <div style="margin-top:16px; color:#777777; font-size:12px; text-align:left;">
                    {t["quote_valid"]}: <strong>{html_escape(format_date_email(valid_until, lang))}</strong>
                </div>
            </td>
        </tr>
    </table>
    """


# ============================================================
# PLAIN TEXT EMAIL
# ============================================================

def build_plain_text(
    guest_name,
    arrival,
    departure,
    nights,
    options,
    lang="en",
    currency="USD"
):

    t = TRANSLATIONS[lang]
    lines = []

    lines.append(t["custom_quotation"].upper())
    lines.append("")
    lines.append(f"{t['dear']} {guest_name},")
    lines.append("")
    lines.append(t["quote_intro"])
    lines.append("")
    lines.append(t["your_stay"].upper())
    lines.append(f"{t['nights']}: {nights}")
    lines.append(f"{t['arrival']}: {format_date_email(arrival, lang)}")
    lines.append(f"{t['departure']}: {format_date_email(departure, lang)}")
    lines.append("")
    lines.append(t["available_options"].upper())
    lines.append("")

    for index, option in enumerate(options, start=1):
        calculations = calculate_rate_values(option["stay_total_tax_included"], nights)
        
        # AQUÍ USAMOS LA CALCULADORA NUEVA PARA SUMAR LOS TOTALES
        services_total = sum(get_service_price(service, currency) for service in option["selected_services"])
        final_total = calculations["total_with_tax"] + services_total

        opt_adults = option.get("adults", 2)
        opt_children = option.get("children", 0)

        guest_summary = f"{opt_adults} {t['adults']}"
        if opt_children > 0:
            guest_summary += f", {opt_children} {t['children']}"

        lines.append(f"{t['option'].upper()} {index}")
        lines.append(f"{t['room_type']}: {option['room_type']}")
        lines.append(f"{t['guests']}: {guest_summary}")
        lines.append(f"{t['rate_before_taxes']}: {money(calculations['nightly_before_tax'], currency)}")
        lines.append(f"{t['rate_with_taxes']}: {money(calculations['nightly_with_tax'], currency)}")
        lines.append(f"{t['number_nights']}: {nights}")
        lines.append(f"{t['stay_total']}: {money(calculations['total_with_tax'], currency)}")
        lines.append("")
        lines.append(f"{t['included']}:")

        if option["selected_inclusions"]:
            for inclusion in option["selected_inclusions"]:
                translated_inc = t.get('inclusions_map', {}).get(inclusion, inclusion)
                lines.append(f"• {translated_inc}")
        else:
            lines.append(t["no_inclusions"])

        lines.append("")
        lines.append(f"{t['additional_services']}:")

        if option["selected_services"]:
            for service in option["selected_services"]:
                translated_srv = t.get('services_map', {}).get(service, service)
                
                # AQUÍ USAMOS LA CALCULADORA NUEVA PARA IMPRIMIR EL PRECIO
                lines.append(f"• {translated_srv}: {money(get_service_price(service, currency), currency)}")
        else:
            lines.append(t["no_services"])

        lines.append("")
        lines.append(f"{t['total_amount']}: {money(final_total, currency)}")
        lines.append("")
        
        lines.append(f"{t['deposit_policy']}:")
        lines.append(option["deposit_policy"])
        lines.append("")
        
        translated_cancel = t.get('cancel_map', {}).get(option["cancellation_policy"], option["cancellation_policy"])
        lines.append(f"{t['cancellation_policy']}:")
        lines.append(translated_cancel)
        
        lines.append("")
        lines.append(f"{t['quote_valid']}: {format_date_email(option['valid_until'], lang)}")
        lines.append("")
        lines.append("----------------------------------------")
        lines.append("")

    lines.append("Casa Dorada Los Cabos Resort & Spa")
    lines.append("Av. del Pescador s/n, Cabo San Lucas, B.C.S.")
    lines.append("US: 1-866-448-0151")

    return "\n".join(lines)


# ============================================================
# COMPLETE EMAIL HTML
# ============================================================

def build_email_html(
    guest_name,
    arrival,
    departure,
    nights,
    options,
    lang="en",
    currency="USD"
):

    t = TRANSLATIONS[lang]

    options_html = ""

    for index, option in enumerate(
        options,
        start=1,
    ):
        options_html += build_option_html(
            option_number=index,
            room_type=option["room_type"],
            valid_until=option["valid_until"],
            nights=nights,
            stay_total_tax_included=option["stay_total_tax_included"],
            selected_inclusions=option["selected_inclusions"],
            selected_services=option["selected_services"],
            deposit_policy=option["deposit_policy"],
            cancellation_policy=option["cancellation_policy"],
            payment_url=option["payment_url"],
            room_360_url=option["room_360_url"],
            lang=lang,
            currency=currency,
            adults=option.get("adults", 2),
            children=option.get("children", 0)
        )

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{t["custom_quotation"]}</title>
</head>
<body style="margin:0; padding:0; background:#f3f4f6; font-family:Arial,Helvetica,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" border="0">
<tr>
<td align="left" style="padding:30px 10px;">
<table width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px; max-width:100%; background:#ffffff; border:1px solid #dddddd;">
<tr>
<td align="left" style="background:#ffffff; padding:25px 35px 15px 35px;">
<img src="{EMAIL_LOGO_URL}" alt="Casa Dorada" style="max-width:220px; width:100%; height:auto; display:block;">
</td>
</tr>
<tr>
<td style="padding:15px 35px 5px 35px; text-align:left;">
<div style="color:#1f4f78; font-size:25px; font-weight:bold; text-align:left;">
{t["custom_quotation"]}
</div>
</td>
</tr>
<tr>
<td style="padding:15px 35px 10px 35px; text-align:left;">
<p style="color:#333333; font-size:15px; line-height:1.6; margin:0 0 12px 0; text-align:left;">
{t["dear"]} {html_escape(guest_name)},
</p>
<p style="color:#555555; font-size:14px; line-height:1.6; margin:0; text-align:left;">
{t["quote_intro"]}
</p>
</td>
</tr>
<tr>
<td style="padding:20px 35px 15px 35px; text-align:left;">
<div style="color:#1f4f78; font-size:19px; font-weight:bold; margin-bottom:12px; text-align:left;">
{t["your_stay"]}
</div>
<table width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#f7f8fa; border:1px solid #e5e7eb;">
<tr>
<td style="padding:10px 14px; width:45%; color:#777777; font-size:13px; font-weight:bold; text-align:left; border-bottom:1px solid #e5e7eb;">
{t["nights"]}
</td>
<td style="padding:10px 14px; color:#1f2937; font-size:13px; font-weight:bold; text-align:right; border-bottom:1px solid #e5e7eb;">
{html_escape(nights)}{(" " + t["night"]) if nights == 1 else (" " + t["nights"])}
</td>
</tr>
<tr>
<td style="padding:10px 14px; width:45%; color:#777777; font-size:13px; font-weight:bold; text-align:left; border-bottom:1px solid #e5e7eb;">
{t["arrival"]}
</td>
<td style="padding:10px 14px; color:#1f2937; font-size:13px; font-weight:bold; text-align:right; border-bottom:1px solid #e5e7eb;">
{html_escape(format_date_email(arrival, lang))}
</td>
</tr>
<tr>
<td style="padding:10px 14px; width:45%; color:#777777; font-size:13px; font-weight:bold; text-align:left;">
{t["departure"]}
</td>
<td style="padding:10px 14px; color:#1f2937; font-size:13px; font-weight:bold; text-align:right;">
{html_escape(format_date_email(departure, lang))}
</td>
</tr>
</table>
</td>
</tr>
<tr>
<td style="padding:15px 35px 5px 35px; text-align:left;">
<div style="color:#1f4f78; font-size:19px; font-weight:bold; margin-bottom:15px; text-align:left;">
{t["available_options"]}
</div>
{options_html}
</td>
</tr>
<tr>
<td style="background:#1f4f78; padding:22px 30px; text-align:left;">
<div style="color:#ffffff; font-size:14px; font-weight:bold; margin-bottom:6px; text-align:left;">
Casa Dorada Los Cabos Resort & Spa
</div>
<div style="color:#dbeafe; font-size:12px; line-height:1.5; text-align:left;">
Av. del Pescador s/n, Cabo San Lucas, B.C.S.
</div>
<div style="color:#dbeafe; font-size:12px; line-height:1.5; text-align:left;">
US: <a href="tel:18664480151" style="color:#ffffff; text-decoration:none;">1-866-448-0151</a>
</div>
</td>
</tr>
</table>
</td>
</tr>
</table>
</body>
</html>
"""

# ============================================================
# CONFIRMATION EMAIL HTML
# ============================================================

def build_confirmation_email_html(
    confirmation_number,
    guest_name,
    arrival,
    departure,
    adults,
    children,
    nights,
    room_type,
    rate_per_night,
    stay_total,
    first_night_amount,
    balance_due,
    payment_status,
    special_requests,
    deposit_policy,
    cancellation_policy,
    selected_inclusions,
    selected_services,
    lang="en",
    currency="USD",
    rooms=None,
    total_amount=None,
):

    t = TRANSLATIONS[lang]

    # ============================================================
    # NORMALIZE ROOMS
    # ============================================================
    normalized_rooms = []

    if rooms:
        for room in rooms:
            normalized_rooms.append({
                "room_type": room.get("room_type", ""),
                "adults": int(room.get("adults", 0) or 0),
                "children": int(room.get("children", 0) or 0),
                "nights": int(room.get("nights", nights) or nights),
                "rate_per_night": float(room.get("rate_per_night", 0) or 0),
                "stay_total": float(room.get("stay_total", 0) or 0),
                "selected_inclusions": room.get("selected_inclusions", []) or [],
                "selected_services": room.get("selected_services", []) or [],
            })
    else:
        normalized_rooms = [{
            "room_type": room_type,
            "adults": int(adults or 0),
            "children": int(children or 0),
            "nights": int(nights or 1),
            "rate_per_night": float(rate_per_night or 0),
            "stay_total": float(stay_total or 0),
            "selected_inclusions": selected_inclusions or [],
            "selected_services": selected_services or [],
        }]

    accommodation_total = sum(
        room["stay_total"] for room in normalized_rooms
    )

    # ============================================================
    # ROOM CARDS - EACH ROOM IS SHOWN SEPARATELY
    # ============================================================
    room_label = "Habitación" if lang == "es" else "Room"
    room_total_label = "Total de la habitación" if lang == "es" else "Room Total"

    rooms_html = ""

    for index, room in enumerate(normalized_rooms, start=1):
        room_rate = float(room["rate_per_night"])
        room_rate_before_tax = room_rate / (1 + TAX_RATE)

        room_guest_summary = f"{room['adults']} {t['adults']}"
        if room["children"] > 0:
            room_guest_summary += f" + {room['children']} {t['children']}"

        rooms_html += f"""
        <div style="margin-top:{'0' if index == 1 else '14px'}; border:1px solid #e2e8f0; border-radius:7px; overflow:hidden;">
            <div style="background:#eef4f8; padding:11px 15px; color:#1f4f78; font-size:15px; font-weight:bold; text-align:left;">
                {room_label} {index} — {html_escape(room['room_type'])}
            </div>
            <table width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff;">
                <tr>
                    <td style="padding:10px 15px; width:48%; color:#64748b; font-size:13px; font-weight:bold; border-bottom:1px solid #edf2f7;">{t['guests']}</td>
                    <td style="padding:10px 15px; color:#0f172a; font-size:14px; text-align:right; border-bottom:1px solid #edf2f7;">{html_escape(room_guest_summary)}</td>
                </tr>
                <tr>
                    <td style="padding:10px 15px; color:#64748b; font-size:13px; font-weight:bold; border-bottom:1px solid #edf2f7;">{t['nights']}</td>
                    <td style="padding:10px 15px; color:#0f172a; font-size:14px; text-align:right; border-bottom:1px solid #edf2f7;">{room['nights']}</td>
                </tr>
                <tr>
                    <td style="padding:10px 15px; color:#64748b; font-size:13px; font-weight:bold; border-bottom:1px solid #edf2f7;">{t['rate_before_taxes']}</td>
                    <td style="padding:10px 15px; color:#0f172a; font-size:14px; text-align:right; border-bottom:1px solid #edf2f7;">{money(room_rate_before_tax, currency)}</td>
                </tr>
                <tr>
                    <td style="padding:10px 15px; color:#64748b; font-size:13px; font-weight:bold; border-bottom:1px solid #edf2f7;">{t['rate_with_taxes']}</td>
                    <td style="padding:10px 15px; color:#0f172a; font-size:14px; text-align:right; border-bottom:1px solid #edf2f7;">{money(room_rate, currency)}</td>
                </tr>
                <tr>
                    <td style="padding:12px 15px; background:#f8fafc; color:#1f4f78; font-size:14px; font-weight:bold;">{room_total_label}</td>
                    <td style="padding:12px 15px; background:#f8fafc; color:#1f4f78; font-size:16px; font-weight:bold; text-align:right;">{money(room['stay_total'], currency)}</td>
                </tr>
            </table>
        </div>
        """

    # ============================================================
    # COMBINED INCLUSIONS
    # ============================================================
    combined_inclusions = []

    for room in normalized_rooms:
        for inclusion in room.get("selected_inclusions", []):
            if inclusion not in combined_inclusions:
                combined_inclusions.append(inclusion)

    # Fallback for legacy/manual flow.
    if not combined_inclusions:
        combined_inclusions = list(selected_inclusions or [])

    inclusions_html = ""

    if combined_inclusions:
        for inclusion in combined_inclusions:
            translated_inc = t.get("inclusions_map", {}).get(
                inclusion,
                inclusion,
            )
            inclusions_html += f"""
            <li style="margin-bottom:7px; color:#444444; font-size:14px; line-height:1.4;">
                {html_escape(translated_inc)}
            </li>
            """
    else:
        inclusions_html = f"""
        <li style="color:#777777; font-size:14px;">
            {t['no_inclusions']}
        </li>
        """

    # ============================================================
    # ADDITIONAL SERVICES
    # For multi-room confirmations, services are taken from each
    # room so repeated services are not accidentally lost.
    # ============================================================
    service_entries = []

    if rooms:
        for room_index, room in enumerate(normalized_rooms, start=1):
            for service in room.get("selected_services", []):
                service_entries.append((room_index, service))
    else:
        for service in selected_services or []:
            service_entries.append((None, service))

    services_rows = ""
    additional_services_total = 0.0

    for room_index, service in service_entries:
        price = get_service_price(service, currency)
        additional_services_total += price
        translated_srv = t.get("services_map", {}).get(service, service)

        if room_index is not None and len(normalized_rooms) > 1:
            service_name = f"{translated_srv} ({room_label} {room_index})"
        else:
            service_name = translated_srv

        services_rows += f"""
        <tr>
            <td style="padding:6px 0; color:#555555; font-size:14px; text-align:left;">
                • {html_escape(service_name)}
            </td>
            <td style="padding:6px 0; color:#222222; font-size:14px; text-align:right;">
                {money(price, currency)}
            </td>
        </tr>
        """

    if service_entries:
        services_rows += f"""
        <tr>
            <td style="border-top:1px solid #eeeeee; padding-top:10px; color:#555555; font-size:14px; font-weight:bold; text-align:left;">{t['additional_total']}</td>
            <td style="border-top:1px solid #eeeeee; padding-top:10px; color:#222222; font-size:14px; text-align:right; font-weight:bold;">{money(additional_services_total, currency)}</td>
        </tr>
        """

        services_section_html = f"""
        <div style="margin-top:15px; color:#1f4f78; font-size:15px; font-weight:bold; text-align:left;">{t['additional_services']}</div>
        <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:8px;">{services_rows}</table>
        """
    else:
        services_section_html = ""

    if total_amount is None:
        final_total = accommodation_total + additional_services_total
    else:
        final_total = float(total_amount)

    translated_cancel = t.get("cancel_map", {}).get(
        cancellation_policy,
        cancellation_policy,
    )

    special_html = ""
    if special_requests:
        special_html = f"""
        <div style="color:#1f4f78; font-size:14px; font-weight:bold; margin-top:15px; margin-bottom:6px; text-align:left;">
            {t['special_requests']}
        </div>
        <div style="color:#555555; font-size:13px; line-height:1.5; text-align:left;">
            {html_escape(special_requests)}
        </div>
        """

    if lang == "es":
        resort_policies_title = "Políticas del Resort"
        eco_tax = "<strong>Impuesto de Saneamiento Ambiental:</strong> El gobierno del municipio de Los Cabos implementa un impuesto de $82.12 MXN por habitación por noche (~$4.71 USD). Esta cantidad no está incluida en su tarifa prepagada, se reflejará en su cuenta final y debe pagarse al momento del check-in."
        incidental = "<strong>Depósito para Incidentales:</strong> Tenga en cuenta que se solicitará una tarjeta de crédito válida al momento del check-in para cubrir cualquier cargo incidental."
        cashless = "<strong>Política sin Efectivo (Cashless):</strong> Casa Dorada es un resort sin uso de efectivo. No se aceptan pagos en efectivo en nuestros restaurantes o bares."
        checkin_out = "<strong>Check-in:</strong> 3:00 p.m. | <strong>Check-out:</strong> 12:00 p.m. (mediodía)"
        accommodation_label = "Alojamiento"
    else:
        resort_policies_title = "Resort Policies"
        eco_tax = "<strong>Environmental Sanitation Tax:</strong> The County of Los Cabos government implements a tax of MXN $82.12 per room per night (~USD $4.71). This amount is not included in your prepaid rate, will be reflected on your final statement, and is payable at check-in."
        incidental = "<strong>Incidental Deposit:</strong> Please note that a valid credit card will be requested upon check-in to cover any incidental charges."
        cashless = "<strong>Cashless Policy:</strong> Casa Dorada is a cashless resort. Cash payments are not accepted at our restaurants or bars."
        checkin_out = "<strong>Check-in:</strong> 3:00 p.m. | <strong>Check-out:</strong> 12:00 noon"
        accommodation_label = "Accommodation"

    resort_policies_html = f"""
        <div style="color:#1f4f78; font-size:14px; font-weight:bold; margin-top:20px; margin-bottom:6px; text-align:left;">
            {resort_policies_title}
        </div>
        <ul style="color:#555555; font-size:13px; line-height:1.5; text-align:left; padding-left:20px; margin-top:0;">
            <li style="margin-bottom:6px;">{eco_tax}</li>
            <li style="margin-bottom:6px;">{incidental}</li>
            <li style="margin-bottom:6px;">{cashless}</li>
            <li style="margin-bottom:0;">{checkin_out}</li>
        </ul>
    """

    guest_summary = f"{adults} {t['adults']}"
    if children > 0:
        guest_summary += f" + {children} {t['children']}"

    services_total_summary_row = ""
    if service_entries:
        services_total_summary_row = (
            f'<tr>'
            f'<td style="color:#555555; font-size:14px; text-align:left; padding-bottom:10px;">{t["additional_services"]}</td>'
            f'<td style="color:#222222; font-size:14px; text-align:right; padding-bottom:10px;">{money(additional_services_total, currency)}</td>'
            f'</tr>'
        )

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{t['reservation_confirmation']}</title>
</head>
<body style="margin:0; padding:0; background:#f3f4f6; font-family:Arial,Helvetica,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" border="0">
<tr>
<td align="left" style="padding:30px 10px;">
<table width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px; max-width:100%; background:#ffffff; border:1px solid #dddddd;">
<tr>
<td align="left" style="background:#ffffff; padding:25px 35px 15px 35px;">
<img src="{EMAIL_LOGO_URL}" alt="Casa Dorada" style="max-width:220px; width:100%; height:auto; display:block;">
</td>
</tr>
<tr>
<td style="padding:15px 35px 5px 35px; text-align:left;">
<div style="color:#1f4f78; font-size:25px; font-weight:bold; text-align:left;">{t['reservation_confirmation']}</div>
<div style="color:#222222; font-size:16px; font-weight:bold; margin-top:5px;">{t['conf_number']}: {html_escape(confirmation_number)}</div>
</td>
</tr>
<tr>
<td style="padding:15px 35px 10px 35px; text-align:left;">
<p style="color:#333333; font-size:15px; line-height:1.6; margin:0 0 12px 0; text-align:left;">{t['dear']} {html_escape(guest_name)},</p>
<p style="color:#555555; font-size:14px; line-height:1.6; margin:0; text-align:left;">{t['conf_intro']}</p>
</td>
</tr>
<tr>
<td style="padding:20px 35px 20px 35px; text-align:left;">
<div style="color:#1f4f78; font-size:19px; font-weight:bold; margin-bottom:12px; text-align:left;">{t['reservation_details']}</div>

<table width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; margin-bottom:18px;">
    <tr>
        <td style="padding:12px 15px; width:45%; color:#64748b; font-size:13px; font-weight:bold; text-align:left; border-bottom:1px solid #e2e8f0;">{t['guests']}</td>
        <td style="padding:12px 15px; color:#0f172a; font-size:14px; font-weight:bold; text-align:right; border-bottom:1px solid #e2e8f0;">{html_escape(guest_summary)}</td>
    </tr>
    <tr>
        <td style="padding:12px 15px; color:#64748b; font-size:13px; font-weight:bold; text-align:left; border-bottom:1px solid #e2e8f0;">{t['arrival']}</td>
        <td style="padding:12px 15px; color:#0f172a; font-size:14px; font-weight:bold; text-align:right; border-bottom:1px solid #e2e8f0;">{html_escape(format_date_email(arrival, lang))}</td>
    </tr>
    <tr>
        <td style="padding:12px 15px; color:#64748b; font-size:13px; font-weight:bold; text-align:left; border-bottom:1px solid #e2e8f0;">{t['departure']}</td>
        <td style="padding:12px 15px; color:#0f172a; font-size:14px; font-weight:bold; text-align:right; border-bottom:1px solid #e2e8f0;">{html_escape(format_date_email(departure, lang))}</td>
    </tr>
    <tr>
        <td style="padding:12px 15px; color:#64748b; font-size:13px; font-weight:bold; text-align:left;">{t['nights']}</td>
        <td style="padding:12px 15px; color:#0f172a; font-size:14px; font-weight:bold; text-align:right;">{html_escape(nights)}</td>
    </tr>
</table>

{rooms_html}

<div style="margin-top:20px; color:#1f4f78; font-size:15px; font-weight:bold; text-align:left;">{t['included_benefits']}</div>
<ul style="padding-left:22px; margin-top:8px; margin-bottom:15px; text-align:left;">{inclusions_html}</ul>

{services_section_html}

<div style="margin-top:18px; padding:15px; background:#f5f7fa; border-radius:6px;">
    <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
            <td style="color:#555555; font-size:14px; text-align:left; padding-bottom:7px;">{accommodation_label}</td>
            <td style="color:#222222; font-size:14px; text-align:right; padding-bottom:7px;">{money(accommodation_total, currency)}</td>
        </tr>
        {services_total_summary_row}
        <tr>
            <td style="border-top:1px solid #d8dee7; padding-top:11px; color:#1f4f78; font-size:17px; font-weight:bold; text-align:left;">{t['total_amount']}</td>
            <td style="border-top:1px solid #d8dee7; padding-top:11px; color:#1f4f78; font-size:20px; font-weight:bold; text-align:right;">{money(final_total, currency)}</td>
        </tr>
    </table>
</div>

<div style="margin-top:20px; padding-top:15px; border-top:1px solid #eeeeee;">
<div style="color:#1f4f78; font-size:14px; font-weight:bold; margin-bottom:6px; text-align:left;">{t['deposit_policy']}</div>
<div style="color:#555555; font-size:13px; line-height:1.5; text-align:left;">{html_escape(deposit_policy)}</div>
<div style="color:#1f4f78; font-size:14px; font-weight:bold; margin-top:15px; margin-bottom:6px; text-align:left;">{t['cancellation_policy']}</div>
<div style="color:#555555; font-size:13px; line-height:1.5; text-align:left;">{html_escape(translated_cancel)}</div>
{special_html}
{resort_policies_html}
</div>

</td>
</tr>
<tr>
<td style="background:#1f4f78; padding:22px 30px; text-align:left;">
<div style="color:#ffffff; font-size:14px; font-weight:bold; margin-bottom:6px; text-align:left;">Casa Dorada Los Cabos Resort & Spa</div>
<div style="color:#dbeafe; font-size:12px; line-height:1.5; text-align:left;">Av. del Pescador s/n, Cabo San Lucas, B.C.S.</div>
<div style="color:#dbeafe; font-size:12px; line-height:1.5; text-align:left;">US: <a href="tel:18664480151" style="color:#ffffff; text-decoration:none;">1-866-448-0151</a></div>
</td>
</tr>
</table>
</td>
</tr>
</table>
</body>
</html>
"""


# ============================================================
# PLAIN TEXT EMAIL
# ============================================================

def build_confirmation_plain_text(
    confirmation_number,
    guest_name,
    arrival,
    departure,
    adults,
    children,
    nights,
    room_type,
    rate_per_night,
    stay_total,
    first_night_amount,
    balance_due,
    payment_status,
    special_requests,
    deposit_policy,
    cancellation_policy,
    selected_inclusions,
    selected_services,
    lang="en",
    currency="USD",
    rooms=None,
    total_amount=None,
):

    t = TRANSLATIONS[lang]
    translated_cancel = t.get("cancel_map", {}).get(
        cancellation_policy,
        cancellation_policy,
    )

    normalized_rooms = []

    if rooms:
        for room in rooms:
            normalized_rooms.append({
                "room_type": room.get("room_type", ""),
                "adults": int(room.get("adults", 0) or 0),
                "children": int(room.get("children", 0) or 0),
                "nights": int(room.get("nights", nights) or nights),
                "rate_per_night": float(room.get("rate_per_night", 0) or 0),
                "stay_total": float(room.get("stay_total", 0) or 0),
                "selected_inclusions": room.get("selected_inclusions", []) or [],
                "selected_services": room.get("selected_services", []) or [],
            })
    else:
        normalized_rooms = [{
            "room_type": room_type,
            "adults": int(adults or 0),
            "children": int(children or 0),
            "nights": int(nights or 1),
            "rate_per_night": float(rate_per_night or 0),
            "stay_total": float(stay_total or 0),
            "selected_inclusions": selected_inclusions or [],
            "selected_services": selected_services or [],
        }]

    accommodation_total = sum(
        room["stay_total"] for room in normalized_rooms
    )

    lines = []
    lines.append(t["reservation_confirmation"].upper())
    lines.append(f"{t['conf_number']}: {confirmation_number}")
    lines.append("")
    lines.append(f"{t['dear']} {guest_name},")
    lines.append(t["conf_intro"])
    lines.append("")
    lines.append(t["reservation_details"].upper())

    if children > 0:
        lines.append(
            f"{t['guests']}: {adults} {t['adults']}, "
            f"{children} {t['children']}"
        )
    else:
        lines.append(f"{t['guests']}: {adults} {t['adults']}")

    lines.append(f"{t['arrival']}: {format_date_email(arrival, lang)}")
    lines.append(f"{t['departure']}: {format_date_email(departure, lang)}")
    lines.append(f"{t['nights']}: {nights}")
    lines.append("")

    room_label = "HABITACIÓN" if lang == "es" else "ROOM"
    room_total_label = "Total de la habitación" if lang == "es" else "Room Total"

    for index, room in enumerate(normalized_rooms, start=1):
        room_rate_before_tax = room["rate_per_night"] / (1 + TAX_RATE)

        lines.append(f"{room_label} {index}")
        lines.append(f"{t['room_type']}: {room['room_type']}")

        room_guests = f"{room['adults']} {t['adults']}"
        if room["children"] > 0:
            room_guests += f", {room['children']} {t['children']}"

        lines.append(f"{t['guests']}: {room_guests}")
        lines.append(f"{t['nights']}: {room['nights']}")
        lines.append(
            f"{t['rate_before_taxes']}: "
            f"{money(room_rate_before_tax, currency)}"
        )
        lines.append(
            f"{t['rate_with_taxes']}: "
            f"{money(room['rate_per_night'], currency)}"
        )
        lines.append(
            f"{room_total_label}: {money(room['stay_total'], currency)}"
        )
        lines.append("")

    combined_inclusions = []
    for room in normalized_rooms:
        for inc in room.get("selected_inclusions", []):
            if inc not in combined_inclusions:
                combined_inclusions.append(inc)

    if not combined_inclusions:
        combined_inclusions = list(selected_inclusions or [])

    lines.append(f"{t['included_benefits']}:")

    if combined_inclusions:
        for inc in combined_inclusions:
            translated_inc = t.get("inclusions_map", {}).get(inc, inc)
            lines.append(f"• {translated_inc}")
    else:
        lines.append(t["no_inclusions"])

    service_entries = []

    if rooms:
        for room_index, room in enumerate(normalized_rooms, start=1):
            for srv in room.get("selected_services", []):
                service_entries.append((room_index, srv))
    else:
        for srv in selected_services or []:
            service_entries.append((None, srv))

    additional_services_total = 0.0

    if service_entries:
        lines.append("")
        lines.append(f"{t['additional_services']}:")

        for room_index, srv in service_entries:
            price = get_service_price(srv, currency)
            additional_services_total += price
            translated_srv = t.get("services_map", {}).get(srv, srv)

            if room_index is not None and len(normalized_rooms) > 1:
                suffix = (
                    f" ({'Habitación' if lang == 'es' else 'Room'} "
                    f"{room_index})"
                )
            else:
                suffix = ""

            lines.append(
                f"• {translated_srv}{suffix}: {money(price, currency)}"
            )

        lines.append(
            f"{t['additional_total']}: "
            f"{money(additional_services_total, currency)}"
        )

    if total_amount is None:
        final_total = accommodation_total + additional_services_total
    else:
        final_total = float(total_amount)

    lines.append("")
    lines.append(
        f"{'Alojamiento' if lang == 'es' else 'Accommodation'}: "
        f"{money(accommodation_total, currency)}"
    )
    lines.append(f"{t['total_amount']}: {money(final_total, currency)}")
    lines.append("")
    lines.append(f"{t['deposit_policy']}:")
    lines.append(deposit_policy)
    lines.append("")
    lines.append(f"{t['cancellation_policy']}:")
    lines.append(translated_cancel)

    if special_requests:
        lines.append("")
        lines.append(f"{t['special_requests']}:")
        lines.append(special_requests)

    if lang == "es":
        lines.append("")
        lines.append("POLÍTICAS DEL RESORT:")
        lines.append("• Impuesto de Saneamiento Ambiental: El gobierno del municipio de Los Cabos implementa un impuesto de $82.12 MXN por habitación por noche (~$4.71 USD). Esta cantidad no está incluida en su tarifa prepagada, se reflejará en su cuenta final y debe pagarse al momento del check-in.")
        lines.append("• Depósito para Incidentales: Tenga en cuenta que se solicitará una tarjeta de crédito válida al momento del check-in para cubrir cualquier cargo incidental.")
        lines.append("• Política sin Efectivo (Cashless): Casa Dorada es un resort sin uso de efectivo. No se aceptan pagos en efectivo en nuestros restaurantes o bares.")
        lines.append("• Check-in: 3:00 p.m. | Check-out: 12:00 p.m. (mediodía)")
    else:
        lines.append("")
        lines.append("RESORT POLICIES:")
        lines.append("• Environmental Sanitation Tax: The County of Los Cabos government implements a tax of MXN $82.12 per room per night (~USD $4.71). This amount is not included in your prepaid rate, will be reflected on your final statement, and is payable at check-in.")
        lines.append("• Incidental Deposit: Please note that a valid credit card will be requested upon check-in to cover any incidental charges.")
        lines.append("• Cashless Policy: Casa Dorada is a cashless resort. Cash payments are not accepted at our restaurants or bars.")
        lines.append("• Check-in: 3:00 p.m. | Check-out: 12:00 noon")

    lines.append("")
    lines.append("----------------------------------------")
    lines.append("Casa Dorada Los Cabos Resort & Spa")
    lines.append("Av. del Pescador s/n, Cabo San Lucas, B.C.S.")
    lines.append("US: 1-866-448-0151")

    return "\\n".join(lines)

# ============================================================
# GMAIL MESSAGE
# ============================================================

def create_gmail_message(
    to_email,
    subject,
    html_body,
    plain_text_body,
):

    message = EmailMessage()

    message["To"] = to_email

    message["Subject"] = subject

    message.set_content(
        plain_text_body
    )

    message.add_alternative(
        html_body,
        subtype="html",
    )

    encoded_message = (
        base64.urlsafe_b64encode(
            message.as_bytes()
        )
        .decode()
    )

    return {
        "raw": encoded_message
    }


# ============================================================
# SAVE DRAFT
# ============================================================

def save_gmail_draft(
    to_email,
    subject,
    html_body,
    plain_text_body,
):

    service = get_gmail_service()

    if not service:

        raise Exception(
            "No hay una cuenta de Gmail conectada."
        )

    message = create_gmail_message(

        to_email=to_email,

        subject=subject,

        html_body=html_body,

        plain_text_body=plain_text_body,
    )

    return (
        service.users()
        .drafts()
        .create(
            userId="me",
            body={
                "message": message
            },
        )
        .execute()
    )


# ============================================================
# SEND EMAIL
# ============================================================

def send_gmail_message(
    to_email,
    subject,
    html_body,
    plain_text_body,
):

    service = get_gmail_service()

    if not service:

        raise Exception(
            "No hay una cuenta de Gmail conectada."
        )

    message = create_gmail_message(

        to_email=to_email,

        subject=subject,

        html_body=html_body,

        plain_text_body=plain_text_body,
    )

    return (
        service.users()
        .messages()
        .send(
            userId="me",
            body=message,
        )
        .execute()
    )


# ============================================================
# UPGRADES & ALL INCLUSIVE
# ============================================================

AI_DEFAULT_RATE = 149.00
AI_DEFAULT_BENEFITS = [
    "Full national bar service in all resort bars.",
    "In-room minibar includes 8 soft drinks, 4 bottles of water, 6 domestic beers and 2 daily coffee kits.",
    "National bar hours are from 7:00 am to 11:00 pm.",
    "30% Discount on Room Service.",
    "Free access to our gym and wet areas at Saltwater Spa.",
    "20% Discount at Saltwater Spa (No salon services).",
]


def upsell_insert(table, payload):
    config = get_supabase_config()
    if not config:
        raise RuntimeError("Supabase is not configured.")
    response = requests.post(
        f"{config['url']}/rest/v1/{table}",
        headers=get_supabase_headers("return=representation"),
        json=payload,
        timeout=25,
    )
    if response.status_code not in (200, 201):
        raise RuntimeError(f"Supabase {response.status_code}: {response.text}")
    rows = response.json()
    return rows[0] if rows else payload


def upsell_email_content(kind, data):
    is_upgrade = kind == "upgrade"
    title = "Room Upgrade Confirmation" if is_upgrade else "All Inclusive Confirmation"
    subject = f"{title} | {data['confirmation_number']}"

    def detail_row(label, value, last=False):
        border = "" if last else "border-bottom:1px solid #e2e8f0;"
        return f"""
        <tr>
            <td style="padding:12px 15px; width:45%; color:#64748b; font-size:13px; font-weight:bold; text-align:left; {border}">{label}</td>
            <td style="padding:12px 15px; color:#0f172a; font-size:14px; font-weight:bold; text-align:right; {border}">{value}</td>
        </tr>"""

    rows = "".join([
        detail_row("Guest", html_escape(data['guest_name'])),
        detail_row("Arrival", html_escape(format_date_email(data['arrival'], "en"))),
        detail_row("Departure", html_escape(format_date_email(data['departure'], "en"))),
        detail_row("Nights", str(data['nights']), last=True),
    ])

    if is_upgrade:
        service_title = "Room Upgrade Details"
        service_rows = "".join([
            detail_row("Original Room", html_escape(data['original_room_type'])),
            detail_row("Upgraded Room", html_escape(data['upgraded_room_type'])),
            detail_row("Upgrade Charge per Night (Taxes Included)", f"${data['charge_per_night']:,.2f} USD", last=True),
        ])
        price_rows = f"""
            <tr><td style="padding:7px 0;color:#555;font-size:14px;">Upgrade Subtotal</td><td style="padding:7px 0;text-align:right;color:#222;font-size:14px;">${data['subtotal']:,.2f} USD</td></tr>
            <tr><td style="padding:7px 0;color:#555;font-size:14px;">Tax Included (30%)</td><td style="padding:7px 0;text-align:right;color:#222;font-size:14px;">${data['tax_amount']:,.2f} USD</td></tr>
        """
        total_label = "Total Upgrade Charge"
        total = data['grand_total']
        benefit_section = ""
        plain_price = (f"Upgrade Subtotal: ${data['subtotal']:,.2f} USD\nTax Included (30%): ${data['tax_amount']:,.2f} USD\n")
        plain_service = (f"Original Room: {data['original_room_type']}\nUpgraded Room: {data['upgraded_room_type']}\n"
                         f"Upgrade Charge per Night (Taxes Included): ${data['charge_per_night']:,.2f} USD\n")
    else:
        service_title = "All Inclusive Package Details"
        service_rows = "".join([
            detail_row("Number of Guests", str(data['people'])),
            detail_row("Rate per Person per Night (Taxes Included)", f"${data['rate_per_person']:,.2f} USD", last=True),
        ])
        # The All Inclusive rate is already tax-inclusive. Do not add the 30% tax again.
        price_rows = f"<tr><td style=\"padding:7px 0;color:#555;font-size:14px;\">Package Subtotal</td><td style=\"padding:7px 0;text-align:right;color:#222;font-size:14px;\">${data['subtotal']:,.2f} USD</td></tr><tr><td style=\"padding:7px 0;color:#555;font-size:14px;\">Tax Included (30%)</td><td style=\"padding:7px 0;text-align:right;color:#222;font-size:14px;\">${data['tax_amount']:,.2f} USD</td></tr>"
        total_label = "Total All Inclusive (Taxes Included)"
        total = data['grand_total']
        benefits = "".join(f"<li style=\"margin-bottom:7px;color:#444;font-size:14px;line-height:1.5;\">{html_escape(item)}</li>" for item in data['benefits'])
        benefit_section = f"""
        <div style="color:#1f4f78;font-size:15px;font-weight:bold;margin-top:20px;margin-bottom:8px;">Package Benefits</div>
        <ul style="padding-left:22px;margin-top:8px;margin-bottom:15px;">{benefits}</ul>
        """
        plain_price = f"Package Subtotal: ${data['subtotal']:,.2f} USD\nTax Included (30%): ${data['tax_amount']:,.2f} USD\n"
        plain_service = f"Number of Guests: {data['people']}\nRate per Person per Night (Taxes Included): ${data['rate_per_person']:,.2f} USD\n"

    notes_html = ""
    if data.get("comments"):
        notes_html = f"""
        <div style="color:#1f4f78;font-size:14px;font-weight:bold;margin-top:18px;margin-bottom:6px;">Additional Information</div>
        <div style="color:#555;font-size:13px;line-height:1.5;">{html_escape(data['comments'])}</div>
        """

    html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"></head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:Arial,Helvetica,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td align="left" style="padding:30px 10px;">
<table width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:100%;background:#ffffff;border:1px solid #dddddd;">
<tr><td style="background:#ffffff;padding:25px 35px 15px 35px;"><img src="{EMAIL_LOGO_URL}" alt="Casa Dorada" style="max-width:220px;width:100%;height:auto;display:block;"></td></tr>
<tr><td style="padding:15px 35px 5px 35px;text-align:left;">
<div style="color:#1f4f78;font-size:25px;font-weight:bold;">{title}</div>
<div style="color:#222;font-size:16px;font-weight:bold;margin-top:5px;">Confirmation Number: {html_escape(data['confirmation_number'])}</div>
</td></tr>
<tr><td style="padding:15px 35px 10px 35px;text-align:left;">
<p style="color:#333;font-size:15px;line-height:1.6;margin:0 0 12px;">Dear {html_escape(data['guest_name'])},</p>
<p style="color:#555;font-size:14px;line-height:1.6;margin:0;">We are pleased to confirm the following additional service at Casa Dorada Los Cabos.</p>
</td></tr>
<tr><td style="padding:20px 35px;text-align:left;">
<div style="color:#1f4f78;font-size:19px;font-weight:bold;margin-bottom:12px;">Reservation Details</div>
<table width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:6px;margin-bottom:18px;">{rows}</table>
<div style="color:#1f4f78;font-size:15px;font-weight:bold;margin:18px 0 10px;">{service_title}</div>
<table width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:6px;">{service_rows}</table>
{benefit_section}
<div style="margin-top:18px;padding:15px;background:#f5f7fa;border-radius:6px;">
<table width="100%" cellpadding="0" cellspacing="0" border="0">{price_rows}
<tr><td style="border-top:1px solid #d8dee7;padding-top:11px;color:#1f4f78;font-size:17px;font-weight:bold;text-align:left;">{total_label}</td>
<td style="border-top:1px solid #d8dee7;padding-top:11px;color:#1f4f78;font-size:20px;font-weight:bold;text-align:right;">${total:,.2f} USD</td></tr>
</table></div>
{notes_html}
</td></tr>
<tr><td style="background:#1f4f78;padding:22px 30px;text-align:left;color:#ffffff;font-size:13px;line-height:1.5;">Warm regards,<br><strong>Reservations Department</strong><br>Casa Dorada Los Cabos Resort &amp; Spa<br>Av. del Pescador s/n, Cabo San Lucas, B.C.S.</td></tr>
</table></td></tr></table></body></html>"""

    plain = (f"{title.upper()}\nConfirmation Number: {data['confirmation_number']}\n\n"
             f"Dear {data['guest_name']},\n\nReservation Details\nArrival: {format_date_email(data['arrival'], 'en')}\n"
             f"Departure: {format_date_email(data['departure'], 'en')}\nNights: {data['nights']}\n"
             f"{plain_service}{plain_price}Total: ${total:,.2f} USD\n")
    if not is_upgrade:
        plain += "\nPackage Benefits:\n- " + "\n- ".join(data['benefits'])
    if data.get("comments"):
        plain += f"\n\nAdditional Information: {data['comments']}"
    plain += "\n\nWarm regards,\nReservations Department\nCasa Dorada Los Cabos Resort & Spa"
    return subject, html, plain


def render_upsell_form(kind):
    is_upgrade = kind == "upgrade"
    title = "Upgrade Confirmation" if is_upgrade else "All Inclusive Confirmation"
    st.title(title)
    notice = st.session_state.pop(f"{kind}_notice", None)
    if notice:
        st.info(notice)
    st.caption("Create an additional service confirmation for an existing reservation.")

    email = get_logged_in_email()
    if not email:
        st.warning("Please sign in with your @casadorada.com account.")
        if st.button("Sign in", key=f"{kind}_signin"):
            st.login()
        return

    pending = st.session_state.get(f"{kind}_pending_data")
    if pending and pending.get("created_by") == email:
        return  # Finish or discard the existing confirmation first.
    if pending:
        st.session_state[f"{kind}_pending_data"] = None
        st.session_state[f"{kind}_saved_record"] = None

    # Dates are intentionally outside a Streamlit form so the stay length
    # recalculates immediately whenever either date changes.
    st.markdown("## Guest & Stay Information")
    guest_col1, guest_col2 = st.columns(2)
    with guest_col1:
        confirmation_number = st.text_input(
            "Confirmation Number", key=f"{kind}_conf"
        )
        guest_name = st.text_input("Guest Name", key=f"{kind}_guest")
    with guest_col2:
        guest_email = st.text_input("Guest Email", key=f"{kind}_email")

    date_col1, date_col2 = st.columns(2)
    with date_col1:
        arrival = st.date_input(
            "Arrival", value=date.today(), key=f"{kind}_arrival"
        )
    # If arrival is moved beyond the previously selected departure, move
    # departure forward before rendering its widget so the date range stays valid.
    departure_key = f"{kind}_departure"
    if st.session_state.get(departure_key) is not None and st.session_state[departure_key] <= arrival:
        st.session_state[departure_key] = arrival + timedelta(days=1)
    with date_col2:
        departure = st.date_input(
            "Departure", value=arrival + timedelta(days=1),
            key=departure_key, min_value=arrival + timedelta(days=1)
        )

    nights = (departure - arrival).days
    if nights > 0:
        st.info(f"**Total Nights:** {nights}")
    else:
        st.warning("Departure date must be after arrival date.")

    st.divider()
    if is_upgrade:
        st.markdown("## Upgrade Information")
        room_col1, room_col2 = st.columns(2)
        room_options = list(ROOM_TYPES.keys())
        with room_col1:
            original_room = st.selectbox(
                "Original Room Type", room_options, key="upgrade_original"
            )
        with room_col2:
            upgraded_room = st.selectbox(
                "Upgraded Room Type", room_options,
                key="upgrade_new", index=min(1, len(room_options) - 1)
            )
        charge = st.number_input(
            "Upgrade Charge Per Night (Taxes Included)", min_value=0.0,
            value=0.0, step=10.0, format="%.2f", key="upgrade_charge"
        )
        grand_total = float(charge) * max(nights, 0)
        # The amount entered already includes the 30% tax. Extract the
        # pre-tax amount and the tax portion included in the total.
        subtotal = grand_total / (1 + TAX_RATE)
        tax_amount = grand_total - subtotal
        amount_col1, amount_col2, amount_col3 = st.columns(3)
        amount_col1.metric("Subtotal Before Tax", f"${subtotal:,.2f} USD")
        amount_col2.metric("Tax Included (30%)", f"${tax_amount:,.2f} USD")
        amount_col3.metric("Total Upgrade", f"${grand_total:,.2f} USD")
    else:
        st.markdown("## All Inclusive Package")
        ai_col1, ai_col2 = st.columns(2)
        with ai_col1:
            people = st.number_input(
                "Number of Guests", min_value=1, max_value=30,
                value=2, step=1, key="ai_people"
            )
        with ai_col2:
            rate = st.number_input(
                "Rate Per Person Per Night (Taxes Included)", min_value=0.0,
                value=float(AI_DEFAULT_RATE), step=1.0,
                format="%.2f", key="ai_rate"
            )
        grand_total = float(rate) * int(people) * max(nights, 0)
        subtotal = grand_total / (1 + TAX_RATE)
        tax_amount = grand_total - subtotal
        amount_col1, amount_col2, amount_col3 = st.columns(3)
        amount_col1.metric("Subtotal Before Tax", f"${subtotal:,.2f} USD")
        amount_col2.metric("Tax Included (30%)", f"${tax_amount:,.2f} USD")
        amount_col3.metric("All Inclusive Total", f"${grand_total:,.2f} USD")
        st.markdown("### Package Benefits")
        benefits_text = st.text_area(
            "Benefits (one per line)", value="\n".join(AI_DEFAULT_BENEFITS),
            height=170, key="ai_benefits"
        )

    st.divider()
    st.markdown("## Additional Information")
    notes = st.text_area("Comments / Notes", key=f"{kind}_notes")
    submitted = st.button(
        "Continue to Confirmation", use_container_width=True,
        key=f"{kind}_continue"
    )

    if not submitted:
        return
    if not confirmation_number.strip() or not guest_name.strip() or not guest_email.strip():
        st.error("Please complete the confirmation number, guest name, and guest email.")
        return
    if "@" not in guest_email or nights <= 0:
        st.error("Please enter a valid guest email and a departure date after arrival.")
        return

    if is_upgrade:
        if original_room == upgraded_room:
            st.error("Select a different upgraded room type.")
            return
        data = {
            "confirmation_number": confirmation_number.strip(),
            "guest_name": guest_name.strip(), "guest_email": guest_email.strip(),
            "arrival": str(arrival), "departure": str(departure), "nights": nights,
            "original_room_type": original_room, "upgraded_room_type": upgraded_room,
            "charge_per_night": float(charge), "subtotal": round(subtotal, 2),
            "tax_amount": round(tax_amount, 2), "grand_total": round(grand_total, 2),
            "comments": notes.strip(), "created_by": email,
        }
        table = "upgrade_confirmations"
    else:
        benefit_list = [line.strip() for line in benefits_text.splitlines() if line.strip()]
        data = {
            "confirmation_number": confirmation_number.strip(),
            "guest_name": guest_name.strip(), "guest_email": guest_email.strip(),
            "arrival": str(arrival), "departure": str(departure), "nights": nights,
            "people": int(people), "rate_per_person": float(rate),
            "subtotal": round(subtotal, 2), "tax_amount": round(tax_amount, 2),
            "grand_total": round(grand_total, 2), "benefits": benefit_list,
            "comments": notes.strip(), "created_by": email,
        }
        table = "all_inclusive_confirmations"

    st.session_state[f"{kind}_saved_record"] = None
    st.session_state[f"{kind}_pending_data"] = data
    st.session_state[f"{kind}_pending_table"] = table
    st.session_state[f"{kind}_pending_email"] = guest_email.strip()
    st.rerun()


def render_upsell_preview(kind):
    data = st.session_state.get(f"{kind}_pending_data")
    if not data or data.get("created_by") != get_logged_in_email():
        return
    table = st.session_state[f"{kind}_pending_table"]
    if not get_gmail_service():
        st.info("Connect Gmail before saving or sending this confirmation.")
        st.markdown(f'<a href="{get_google_login_url()}">Connect Gmail</a>', unsafe_allow_html=True)
        if st.button("Discard", key=f"{kind}_discard_unconnected"):
            if st.session_state.get(f"{kind}_saved_record"):
                st.session_state[f"{kind}_notice"] = "The saved sale remains in Supabase; only the pending email was discarded."
            st.session_state[f"{kind}_pending_data"] = None
            st.session_state[f"{kind}_saved_record"] = None
            st.rerun()
        return
    st.subheader("Confirmation Summary")
    st.write(f"**Guest:** {data['guest_name']}  |  **Confirmation:** {data['confirmation_number']}")
    st.write(f"**Stay:** {data['arrival']} to {data['departure']}  |  **Nights:** {data['nights']}")
    if kind == "upgrade":
        st.write(f"**Room:** {data['original_room_type']} → {data['upgraded_room_type']}")
        st.write(f"**Upgrade per night:** ${data['charge_per_night']:,.2f}")
    else:
        st.write(f"**Guests:** {data['people']}  |  **Rate per person/night (taxes included):** ${data['rate_per_person']:,.2f}")
        with st.expander("Package Benefits"):
            for benefit in data['benefits']:
                st.write(f"• {benefit}")
        st.write(f"Subtotal before tax: **${data['subtotal']:,.2f} USD**")
        st.write(f"Tax included (30%): **${data['tax_amount']:,.2f} USD**")
        st.markdown(f"### Total All Inclusive (taxes included): ${data['grand_total']:,.2f} USD")
    if kind == "upgrade":
        st.write(f"Subtotal before tax: **${data['subtotal']:,.2f} USD**")
        st.write(f"Tax included (30%): **${data['tax_amount']:,.2f} USD**")
        st.markdown(f"### Total Upgrade (taxes included): ${data['grand_total']:,.2f} USD")
    subject, html, plain = upsell_email_content(kind, data)
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("Save Gmail Draft", key=f"{kind}_draft", use_container_width=True):
            try:
                if not st.session_state.get(f"{kind}_saved_record"):
                    st.session_state[f"{kind}_saved_record"] = upsell_insert(table, data)
                    admin_get_supabase_rows.clear()
                save_gmail_draft(data['guest_email'], subject, html, plain)
                st.session_state[f"{kind}_pending_data"] = None
                st.session_state[f"{kind}_saved_record"] = None
                st.success("Confirmation saved and email draft created in Gmail.")
            except Exception as exc:
                st.error(f"The confirmation may already be saved. Correct the Gmail connection and try again. Details: {exc}")
    with col2:
        if st.button("Save and Send Email", key=f"{kind}_send", use_container_width=True):
            try:
                if not st.session_state.get(f"{kind}_saved_record"):
                    st.session_state[f"{kind}_saved_record"] = upsell_insert(table, data)
                    admin_get_supabase_rows.clear()
                send_gmail_message(data['guest_email'], subject, html, plain)
                st.session_state[f"{kind}_pending_data"] = None
                st.session_state[f"{kind}_saved_record"] = None
                st.success("Confirmation saved and email sent successfully.")
            except Exception as exc:
                st.error(f"The confirmation may already be saved. Correct the Gmail connection and try again. Details: {exc}")
    with col3:
        if st.button("Discard", key=f"{kind}_discard", use_container_width=True):
            if st.session_state.get(f"{kind}_saved_record"):
                st.session_state[f"{kind}_notice"] = "The saved sale remains in Supabase; only the pending email was discarded."
            st.session_state[f"{kind}_pending_data"] = None
            st.session_state[f"{kind}_saved_record"] = None
            st.rerun()


def sales_report_authorized():
    """Protect all sales queries, display and exports before they are executed."""
    email = get_logged_in_email()
    if not email:
        st.session_state.pop("sales_report_authorized_email", None)
        st.warning("Sign in with your @casadorada.com account to access Sales Reports.")
        if st.button("Sign in", key="sales_report_sign_in"):
            st.login()
        return False

    if st.session_state.get("sales_report_login_email") != email:
        st.session_state["sales_report_login_email"] = email
        st.session_state.pop("sales_report_authorized_email", None)
        st.session_state["sales_report_bad_attempts"] = 0

    if st.session_state.get("sales_report_authorized_email") != email:
        if st.session_state.get("sales_report_bad_attempts", 0) >= 5:
            st.error("Too many incorrect attempts. Reopen the app in a new session.")
            return False
        with st.form("sales_report_login", clear_on_submit=True):
            pin = st.text_input("Sales Reports password", type="password")
            submitted = st.form_submit_button("Unlock Sales Reports", use_container_width=True)
        if submitted:
            try:
                password = str(st.secrets.get("sales_report_password", "5103"))
            except Exception:
                password = "5103"
            if hmac.compare_digest(pin.encode("utf-8"), password.encode("utf-8")):
                st.session_state["sales_report_authorized_email"] = email
                st.session_state["sales_report_bad_attempts"] = 0
                st.rerun()
            else:
                st.session_state["sales_report_bad_attempts"] = st.session_state.get("sales_report_bad_attempts", 0) + 1
                st.error("Incorrect password.")
        return False

    if st.button("Lock Sales Reports", key="sales_report_lock"):
        st.session_state.pop("sales_report_authorized_email", None)
        st.rerun()
        return False
    return True


def _sales_counts(upgrades, packages):
    return {
        "upgrade_revenue": sum(admin_number(r.get("grand_total")) for r in upgrades),
        "ai_revenue": sum(admin_number(r.get("grand_total")) for r in packages),
        "ai_guests": sum(max(0, int(admin_number(r.get("people")))) for r in packages),
        "ai_guest_nights": sum(
            max(0, int(admin_number(r.get("people")))) * max(0, int(admin_number(r.get("nights"))))
            for r in packages
        ),
    }


def render_sales_reports():
    st.title("Sales Reports | Upgrades & All Inclusive")
    if not sales_report_authorized():
        return
    if st.button("Refresh sales data", key="sales_report_refresh"):
        admin_get_supabase_rows.clear()

    # A failure in one table should not prevent reviewing the other.
    results = {}
    for kind, table in (("upgrade", "upgrade_confirmations"), ("ai", "all_inclusive_confirmations")):
        try:
            results[kind] = admin_get_supabase_rows(table)
        except Exception as exc:
            st.error(f"Could not load {table}: {exc}")
            results[kind] = None

    upgrades, packages = results["upgrade"], results["ai"]
    tabs = st.tabs(["Overall Dashboard", "Room Upgrades", "All Inclusive"])
    with tabs[0]:
        if upgrades is None or packages is None:
            st.warning("Overall totals are unavailable until both sales tables can be loaded.")
        else:
            counts = _sales_counts(upgrades, packages)
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Room Upgrades", len(upgrades))
            c2.metric("Upgrade Revenue (USD)", f"${counts['upgrade_revenue']:,.2f}")
            c3.metric("All Inclusive Packages", len(packages))
            c4.metric("All Inclusive Revenue (USD)", f"${counts['ai_revenue']:,.2f}")
            c5, c6 = st.columns(2)
            c5.metric("AI Guests", counts["ai_guests"])
            c6.metric("AI Guest-Nights", counts["ai_guest_nights"])
            combined = []
            for label, rows in (("Upgrade", upgrades), ("All Inclusive", packages)):
                for row in rows:
                    combined.append({
                        "Type": label,
                        "Confirmation": str(row.get("confirmation_number") or ""),
                        "Guest": row.get("guest_name"),
                        "Arrival": row.get("arrival"),
                        "Departure": row.get("departure"),
                        "Nights": row.get("nights"),
                        "Guests": row.get("people") if label == "All Inclusive" else None,
                        "Total (USD)": admin_number(row.get("grand_total")),
                        "Agent": admin_seller_name(row.get("created_by")),
                    })
            if combined:
                df = pd.DataFrame(combined)
                st.dataframe(df, use_container_width=True, hide_index=True)
                _sales_download(df, "Download Overall Report (Excel)",
                                "Casa_Dorada_Upsell_Sales.xlsx", "sales_overall_download")
            else:
                st.info("No sales records found yet.")

    for tab, rows, kind in [(tabs[1], upgrades, "upgrade"), (tabs[2], packages, "ai")]:
        with tab:
            st.subheader("Room Upgrade Sales" if kind == "upgrade" else "All Inclusive Sales")
            if rows is None:
                st.warning("This report could not be loaded. Refresh after checking the table in Supabase.")
            else:
                _render_sales_table(rows, kind)


def _sales_cell_value(value):
    """Convert JSON fields and pandas missing values to safe spreadsheet cells."""
    if isinstance(value, (list, tuple, dict)):
        return json.dumps(value, ensure_ascii=False, default=str)
    if value is None or pd.isna(value):
        return None
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.isoformat()
    if hasattr(value, "item"):
        value = value.item()
    return value


def _sales_excel_bytes(df, sheet_name="Sales", format_report=False):
    from io import BytesIO
    from openpyxl import Workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name
    ws.append([str(value) for value in df.columns])
    for row_index, row in enumerate(df.itertuples(index=False, name=None), start=2):
        values = [_sales_cell_value(value) for value in row]
        for col, value in enumerate(values, start=1):
            if isinstance(value, str):
                value = ILLEGAL_CHARACTERS_RE.sub("", value)
            cell = ws.cell(row_index, col, value)
            if isinstance(value, str):
                cell.data_type = "s"  # Guest comments must never become formulas.
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    if format_report:
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        money_columns = {
            "Depósito indicado (reserva completa)", "Saldo indicado (reserva completa)",
            "Revenue habitaciones neto", "Revenue habitaciones con impuestos",
            "Servicios registrados", "Total registrado", "Revenue neto",
            "Revenue con impuestos", "Revenue total registrado", "Impuestos alojamiento",
            "ADR neto", "Alojamiento opción 1 con impuestos (no vendido)",
            "Total (USD)", "grand_total",
        }
        count_columns = {"Habitaciones", "Noches habitación", "Ventas",
            "Ventas de cotizaciones", "Ventas manuales", "Ventas sin cotización localizada",
            "Confirmaciones", "Cotizaciones", "Confirmadas", "Confirmaciones generadas",
            "Habitaciones vendidas", "Noches habitación vendidas", "Sin confirmar",
            "Enviadas sin confirmar", "Cotizadas / borrador", "Pruebas", "Canceladas",
            "Versiones agrupadas (5 días)", "Noches estancia", "Opciones ofrecidas",
            "Venta vinculada", "Guests"}
        date_columns = {"Fecha confirmación", "Fecha cotización", "Fecha omitida",
                        "Fecha conservada", "Llegada", "Salida", "arrival", "departure"}
        for column, header in enumerate(df.columns, start=1):
            header_cell = ws.cell(1, column)
            header_cell.fill = PatternFill("solid", fgColor="173047")
            header_cell.font = Font(color="FFFFFF", bold=True)
            header_cell.alignment = Alignment(vertical="center", wrap_text=True)
            width = len(str(header))
            for row_index in range(2, ws.max_row + 1):
                cell = ws.cell(row_index, column)
                if header in date_columns and isinstance(cell.value, str) and cell.value:
                    try:
                        cell.value = date.fromisoformat(cell.value)
                    except ValueError:
                        pass
                    else:
                        cell.number_format = "dd/mm/yyyy"
                elif header in money_columns and isinstance(cell.value, (int, float)):
                    cell.number_format = "#,##0.00;[Red](#,##0.00)"
                elif header in count_columns and isinstance(cell.value, (int, float)):
                    cell.number_format = "0"
                elif header == "Conversión (%)" and isinstance(cell.value, (int, float)):
                    # The reporting layer already expresses this value in percentage points.
                    cell.number_format = '0.0"%"'
                if row_index % 2 == 0:
                    cell.fill = PatternFill("solid", fgColor="F0F4F8")
                width = max(width, min(44, len(str(cell.value or ""))))
            ws.column_dimensions[get_column_letter(column)].width = max(13, min(44, width + 3))
        ws.row_dimensions[1].height = 32
    output = BytesIO()
    wb.save(output)
    return output.getvalue()


def _sales_download(df, label, filename, key):
    try:
        data = _sales_excel_bytes(df, format_report=True)
    except ImportError:
        st.warning("Excel export requires openpyxl. Install it in requirements.txt.")
        return
    except Exception as exc:
        st.warning(f"Excel export could not be prepared: {exc}")
        return
    st.download_button(label, data=data, file_name=filename,
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=key)


def _render_sales_table(rows, kind):
    if not rows:
        st.info("No sales records found yet.")
        return
    df = pd.DataFrame(rows)
    for field in ("arrival", "created_by", "confirmation_number", "guest_name", "grand_total"):
        if field not in df.columns:
            df[field] = None
    df["_arrival"] = df["arrival"].map(admin_date)
    df["_agent"] = df["created_by"].map(admin_seller_name)
    valid_dates = [v for v in df["_arrival"] if isinstance(v, date)]
    agents = sorted(df["_agent"].unique())
    c1, c2, c3 = st.columns(3)
    start = end = None
    if valid_dates:
        with c1:
            start = st.date_input("Arrival from", value=min(valid_dates), key=f"{kind}_from")
        with c2:
            end = st.date_input("Arrival to", value=max(valid_dates), key=f"{kind}_to")
    else:
        st.caption("No valid arrival dates are available; the date filter is disabled.")
    with c3:
        agent = st.selectbox("Agent", ["All"] + agents, key=f"{kind}_agent")

    room_fields = [field for field in ("original_room_type", "upgraded_room_type")
                   if kind == "upgrade" and field in df.columns]
    room_values = sorted({str(value) for field in room_fields for value in df[field].dropna().unique()})
    room_filter = st.selectbox("Room Category", ["All"] + room_values, key=f"{kind}_room") if room_values else "All"

    filtered = df.copy()
    if start is not None and end is not None:
        if end < start:
            st.warning("The end date must be on or after the start date.")
            return
        # Only filter valid dates; indicate records excluded because their date is missing.
        if len(valid_dates) < len(df):
            st.caption(f"{len(df) - len(valid_dates)} records without a valid arrival date are excluded from the date range.")
        filtered = filtered[filtered["_arrival"].map(lambda v: isinstance(v, date) and start <= v <= end)]
    if agent != "All":
        filtered = filtered[filtered["_agent"] == agent]
    if room_filter != "All":
        room_mask = pd.Series(False, index=filtered.index)
        for field in room_fields:
            room_mask |= filtered[field].astype(str) == room_filter
        filtered = filtered[room_mask]
    search = st.text_input("Search confirmation number or guest", key=f"{kind}_search").strip().casefold()
    if search:
        mask = (filtered["confirmation_number"].astype(str).str.casefold().str.contains(search, regex=False, na=False)
                | filtered["guest_name"].astype(str).str.casefold().str.contains(search, regex=False, na=False))
        filtered = filtered[mask]
    c1, c2 = st.columns(2)
    c1.metric("Sales", len(filtered))
    c2.metric("Revenue (USD)", f"${sum(admin_number(v) for v in filtered['grand_total']):,.2f}")
    display = filtered.drop(columns=["_arrival", "_agent"]).copy()
    display["seller"] = filtered["_agent"]
    # JSONB lists/dicts are converted for Streamlit/Arrow as well as Excel.
    for column in display.columns:
        display[column] = display[column].map(_sales_cell_value)
    if display.empty:
        st.info("No sales match these filters.")
    st.dataframe(display, use_container_width=True, hide_index=True)
    _sales_download(display, "Download Report (Excel)", f"Casa_Dorada_{kind}_sales.xlsx", f"{kind}_download")


# ============================================================
# ADMIN - REPORTES DE REVENUE / RESERVACIONES CONFIRMADAS
# Los datos se leen de las tablas existentes de Supabase.
# ============================================================

def admin_number(value):
    try:
        number = float(value or 0)
        return number if math.isfinite(number) else 0.0
    except (TypeError, ValueError):
        return 0.0


def admin_json(value, default):
    if value is None:
        return default
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return default
    return value if isinstance(value, type(default)) else default


def admin_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def admin_created_date(value):
    """Usar fecha LOCAL de Los Cabos para el mes de confirmación."""
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        if parsed.tzinfo:
            return parsed.astimezone(ZoneInfo('America/Mazatlan')).date()
        return parsed.date()
    except (ValueError, TypeError):
        return admin_date(value)


@st.cache_data(ttl=120, show_spinner=False)
def admin_get_supabase_rows(table, select='*'):
    """Paginación: PostgREST normalmente devuelve un máximo de 1000 filas."""
    config = get_supabase_config()
    if not config:
        raise RuntimeError('No está configurada la conexión con Supabase.')
    endpoint = f"{config['url']}/rest/v1/{table}"
    rows = []
    size = 1000
    for offset in range(0, 200000, size):
        params = {
            'select': select,
            'limit': str(size),
            'offset': str(offset),
            'order': 'created_at.asc,id.asc',
        }
        response = requests.get(
            endpoint, headers=get_supabase_headers(),
            params=params, timeout=30,
        )
        response.raise_for_status()
        batch = response.json()
        if not isinstance(batch, list):
            raise RuntimeError(f'Respuesta inesperada al consultar {table}.')
        rows.extend(batch)
        if len(batch) < size:
            return rows
    raise RuntimeError('Se alcanzó el límite de 200,000 filas. ' 
                       'Configure un reporte de Supabase para este volumen.')


SELLER_NAMES = {
    "reservations@casadorada.com": "Eruby Rivera",
    "reservations3@casadorada.com": "Galilea Nafarrete",
    "reservationscd@casadorada.com": "Olivia Castorena",
}


def admin_seller_name(email):
    address = str(email or "").strip()
    return SELLER_NAMES.get(address.casefold(), address or "Sin asignar")


def admin_normalize_confirmations(raw_rows, legacy_currency='SIN DEFINIR', quote_owners=None):
    """Una confirmación -> N habitaciones, sin sumar dos veces su total."""
    # Si se vuelve a guardar el mismo número, conservar solo el último registro.
    deduplicated = {}
    earliest = datetime.min.replace(tzinfo=timezone.utc)
    def version_key(row):
        return (admin_quotation_datetime(row.get('updated_at') or row.get('created_at')) or earliest,
                admin_number(row.get('id')))
    for row in sorted(raw_rows, key=version_key):
        conf_number = str(row.get('confirmation_number') or '').strip()
        if not conf_number:
            # Do not discard legacy records just because no confirmation number was saved.
            if row.get('id') is None:
                continue
            conf_number = f"ID:{row['id']}"
        deduplicated[conf_number] = row

    bookings = []
    for conf_number, rec in deduplicated.items():
        if str(rec.get('status') or 'CONFIRMED').strip().upper() != 'CONFIRMED':
            continue
        arrival = admin_date(rec.get('arrival'))
        departure = admin_date(rec.get('departure'))
        booking_date = admin_created_date(rec.get('created_at'))
        fallback_nights = int(admin_number(rec.get('nights')))
        if arrival and departure and departure > arrival:
            fallback_nights = (departure - arrival).days
        if fallback_nights <= 0:
            fallback_nights = 1

        saved_rooms = [r for r in admin_json(rec.get('rooms'), []) if isinstance(r, dict)]
        if not saved_rooms:
            saved_rooms = [{
                'room_type': rec.get('room_type') or 'Sin categoría',
                'nights': fallback_nights,
                'stay_total': rec.get('stay_total'),
                'rate_per_night': rec.get('rate_per_night'),
                'selected_services': [],
            }]
        identified = {str(r.get('currency')).upper() for r in saved_rooms
                      if r.get('currency') in ('USD', 'MXN')}
        currency = ('MIXTA' if len(identified) > 1 else
                    next(iter(identified)) if identified else legacy_currency)
        rooms = []
        for index, room in enumerate(saved_rooms, start=1):
            nights = int(admin_number(room.get('nights'))) or fallback_nights
            gross = admin_number(room.get('stay_total'))
            services = room.get('selected_services') or []
            # Usar solo importes históricos guardados, NO precios actuales.
            saved_services_total = room.get('additional_services_total')
            unknown_services = saved_services_total is None and bool(services)
            ancillary = admin_number(saved_services_total)
            rooms.append({
                'room_key': f'{conf_number}|{index}',
                'room_type': str(room.get('room_type') or 'Sin categoría'),
                'nights': nights,
                'room_gross': gross,
                'room_net': gross / (1 + TAX_RATE),
                'services': ancillary,
                'services_unquantified': unknown_services,
            })

        # Solo usar el total guardado a nivel de confirmación si es diferente
        # al detalle; distribuir la diferencia proporcionalmente entre cuartos.
        total_header = admin_number(rec.get('stay_total'))
        details_sum = sum(r['room_gross'] for r in rooms)
        if total_header > 0 and abs(total_header - details_sum) > 0.02:
            if details_sum > 0:
                ratio = total_header / details_sum
                for room in rooms:
                    room['room_gross'] *= ratio
                    room['room_net'] = room['room_gross'] / (1 + TAX_RATE)
            else:
                # Recuperar el total global cuando un registro antiguo carece
                # de desglose; la distribución por categoría será estimada.
                for room in rooms:
                    room['room_gross'] = total_header / len(rooms)
                    room['room_net'] = room['room_gross'] / (1 + TAX_RATE)

        quotation_number = str(rec.get('quotation_number') or '').strip() or None
        if quotation_number:
            owner = (quote_owners or {}).get(quotation_number)
            if not owner and rec.get('created_by') != rec.get('confirmed_by'):
                owner = rec.get('created_by')
        else:
            owner = rec.get('created_by') or rec.get('confirmed_by')

        bookings.append({
            'confirmation_number': conf_number,
            'quotation_number': quotation_number,
            'guest_name': rec.get('guest_name') or '',
            'arrival': arrival,
            'departure': departure,
            'booking_date': booking_date,
            'created_by': admin_seller_name(owner),
            'payment_status': str(rec.get('payment_status') or 'Sin dato'),
            'deposit': admin_number(rec.get('first_night_amount')),
            'balance_due': admin_number(rec.get('balance_due')),
            'source': 'Cotización' if rec.get('quotation_number') else 'Manual',
            'currency': currency,
            'rooms': rooms,
        })
    return bookings, len(raw_rows) - len(bookings)


def admin_allocate(bookings, period_mode):
    """Registro por cuarto y mes. Mes de estancia reparte según noches ocupadas."""
    allocations = []
    for book in bookings:
        if period_mode == 'Mes de cotización':
            month_day = book.get('quote_created_at')
        elif period_mode == 'Mes de llegada':
            month_day = book['arrival']
        else:
            month_day = book['booking_date']
        for room in book['rooms']:
            base = {
                'confirmation_number': book['confirmation_number'],
                'quotation_number': book['quotation_number'],
                'quotation_group': book.get('quotation_group'),
                'sale_key': book.get('sale_key', ('confirmacion', book['confirmation_number'])),
                'guest_name': book['guest_name'],
                'arrival': book['arrival'],
                'departure': book['departure'],
                'booking_date': book['booking_date'],
                'created_by': book['created_by'],
                'payment_status': book['payment_status'],
                'deposit': book['deposit'],
                'balance_due': book['balance_due'],
                'source': book['source'],
                'currency': book['currency'],
                'room_key': room['room_key'],
                'room_type': room['room_type'],
                'services_unquantified': room['services_unquantified'],
            }
            if period_mode != 'Mes de estancia':
                allocations.append({
                    **base,
                    'report_date': month_day,
                    'month': month_day.strftime('%Y-%m') if month_day else 'Sin fecha',
                    'room_nights': room['nights'],
                    'room_gross': room['room_gross'],
                    'room_net': room['room_net'],
                    'services': room['services'],
                })
            elif book['arrival'] and book['departure'] and book['departure'] > book['arrival']:
                # Prorrateo de alojamiento por cada noche ocupada.
                duration = (book['departure'] - book['arrival']).days
                for n in range(duration):
                    night_date = book['arrival'] + timedelta(days=n)
                    allocations.append({
                        **base,
                        'report_date': night_date,
                        'month': night_date.strftime('%Y-%m'),
                        'room_nights': 1,
                        'room_gross': room['room_gross'] / duration,
                        'room_net': room['room_net'] / duration,
                        # Servicios asociados al mes de llegada, una sola vez.
                        'services': room['services'] if n == 0 else 0.0,
                    })
            else:
                allocations.append({
                    **base,
                    'report_date': None,
                    'month': 'Sin fecha',
                    'room_nights': room['nights'],
                    'room_gross': room['room_gross'],
                    'room_net': room['room_net'],
                    'services': room['services'],
                })
    return allocations


# Nombres visibles de los meses; las claves YYYY-MM se conservan para filtrar,
# ordenar y calcular sin cambiar los importes ni las fechas de la base de datos.
ADMIN_MONTH_NAMES = (
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
)


def admin_month_label(value):
    """Convertir '2026-01' en 'Enero 2026' solo para visualización."""
    try:
        year, month = str(value).split('-')
        if len(year) == 4 and 1 <= int(month) <= 12:
            return f'{ADMIN_MONTH_NAMES[int(month) - 1]} {year}'
    except (ValueError, TypeError):
        pass
    return value


def admin_month_option(value):
    """Mostrar el nombre en el selector conservando el valor 01-12."""
    if value == 'Todos':
        return value
    try:
        return ADMIN_MONTH_NAMES[int(value) - 1]
    except (ValueError, TypeError, IndexError):
        return value


def admin_add_sales_counts(target, row):
    key = row['sale_key']
    target['Ventas'].add(key)
    field = {'Cotización': 'Ventas de cotizaciones', 'Manual': 'Ventas manuales',
             'Cotización sin registro': 'Ventas sin cotización localizada'}[row['source']]
    target[field].add(key)


def admin_finish_sales_counts(target):
    for field in ('Ventas', 'Ventas de cotizaciones', 'Ventas manuales', 'Ventas sin cotización localizada'):
        target[field] = len(target[field])


def admin_sales_counts(allocations):
    totals = {field: set() for field in ('Ventas', 'Ventas de cotizaciones', 'Ventas manuales',
                                         'Ventas sin cotización localizada')}
    for row in allocations:
        admin_add_sales_counts(totals, row)
    admin_finish_sales_counts(totals)
    return totals


def admin_monthly_summary(allocations):
    monthly = {}
    for a in allocations:
        key = a['month']
        target = monthly.setdefault(key, {
            'Mes': admin_month_label(key), 'Ventas': set(), 'Ventas de cotizaciones': set(),
            'Ventas manuales': set(), 'Ventas sin cotización localizada': set(),
            'Confirmaciones': set(), 'Habitaciones': set(),
            'Noches habitación': 0, 'Revenue habitaciones neto': 0.0,
            'Impuestos alojamiento': 0.0, 'Revenue habitaciones con impuestos': 0.0,
            'Servicios registrados': 0.0, 'Revenue total registrado': 0.0,
            'ADR neto': 0.0,
        })
        admin_add_sales_counts(target, a)
        target['Confirmaciones'].add(a['confirmation_number'])
        target['Habitaciones'].add(a['room_key'])
        target['Noches habitación'] += a['room_nights']
        target['Revenue habitaciones neto'] += a['room_net']
        target['Revenue habitaciones con impuestos'] += a['room_gross']
        target['Impuestos alojamiento'] += a['room_gross'] - a['room_net']
        target['Servicios registrados'] += a['services']
        target['Revenue total registrado'] += a['room_gross'] + a['services']
    result = []
    for m in sorted(monthly):
        row = dict(monthly[m])
        admin_finish_sales_counts(row)
        row['Confirmaciones'] = len(row['Confirmaciones'])
        row['Habitaciones'] = len(row['Habitaciones'])
        nights = row['Noches habitación']
        row['ADR neto'] = row['Revenue habitaciones neto'] / nights if nights else 0
        result.append(row)
    return result


def admin_table(allocations, group_field, label):
    groups = {}
    for row in allocations:
        key = row[group_field]
        agg = groups.setdefault(key, {
            label: key, 'Ventas': set(), 'Ventas de cotizaciones': set(),
            'Ventas manuales': set(), 'Ventas sin cotización localizada': set(),
            'Confirmaciones': set(), 'Habitaciones': set(),
            'Noches habitación': 0, 'Revenue neto': 0.0,
            'Revenue con impuestos': 0.0, 'Servicios registrados': 0.0,
        })
        admin_add_sales_counts(agg, row)
        agg['Confirmaciones'].add(row['confirmation_number'])
        agg['Habitaciones'].add(row['room_key'])
        agg['Noches habitación'] += row['room_nights']
        agg['Revenue neto'] += row['room_net']
        agg['Revenue con impuestos'] += row['room_gross']
        agg['Servicios registrados'] += row['services']
    values = []
    for group in groups.values():
        admin_finish_sales_counts(group)
        group['Confirmaciones'] = len(group['Confirmaciones'])
        group['Habitaciones'] = len(group['Habitaciones'])
        nights = group['Noches habitación']
        group['ADR neto'] = group['Revenue neto'] / nights if nights else 0.0
        values.append(group)
    return sorted(values, key=lambda r: r['Revenue neto'], reverse=True)


def admin_confirmation_detail(allocations):
    result = {}
    for a in allocations:
        key = a['confirmation_number']
        v = result.setdefault(key, {
            'Confirmación': key,
            'Cotización': a['quotation_number'] or '',
            'Cotización agrupada (venta)': a.get('quotation_group') or '',
            'Huésped': a['guest_name'],
            'Fecha confirmación': str(a['booking_date'] or ''),
            'Llegada': str(a['arrival'] or ''),
            'Salida': str(a['departure'] or ''),
            'Agente': a['created_by'],
            'Origen': a['source'],
            'Estado de pago': a['payment_status'],
            'Depósito indicado (reserva completa)': a['deposit'],
            'Saldo indicado (reserva completa)': a['balance_due'],
            'Habitaciones': set(), 'Categorías': set(),
            'Noches habitación': 0, 'Revenue habitaciones neto': 0.0,
            'Revenue habitaciones con impuestos': 0.0,
            'Servicios registrados': 0.0, 'Total registrado': 0.0,
        })
        v['Habitaciones'].add(a['room_key'])
        v['Categorías'].add(a['room_type'])
        v['Noches habitación'] += a['room_nights']
        v['Revenue habitaciones neto'] += a['room_net']
        v['Revenue habitaciones con impuestos'] += a['room_gross']
        v['Servicios registrados'] += a['services']
        v['Total registrado'] += a['room_gross'] + a['services']
    rows = []
    for v in result.values():
        v['Habitaciones'] = len(v['Habitaciones'])
        v['Categorías'] = ', '.join(sorted(v['Categorías']))
        rows.append(v)
    return sorted(rows, key=lambda row: row['Fecha confirmación'], reverse=True)


def admin_download_excel(label, rows, file_name, key, sheet_name="Reporte"):
    if not rows:
        return
    try:
        data = _sales_excel_bytes(pd.DataFrame(rows), sheet_name=sheet_name,
                                  format_report=True)
    except Exception as exc:
        st.warning(f"No se pudo preparar el archivo Excel: {exc}")
        return
    st.download_button(
        label, data=data, file_name=file_name,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=key, use_container_width=True,
    )


# ============================================================
# ADMIN - SEGUIMIENTO COMERCIAL DE TODAS LAS COTIZACIONES
# Una cotización puede tener varias opciones ALTERNATIVAS.
# Nunca se suman dichas opciones como revenue confirmado.
# ============================================================


def admin_quotation_datetime(value):
    """Fecha/hora original de la cotización, UTC, sin perder precisión."""
    if not value:
        return None
    try:
        timestamp = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=ZoneInfo('America/Mazatlan'))
        return timestamp.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        return None


def admin_normalize_guest_name(value):
    """Compara nombres ignorando mayúsculas, acentos y espacios repetidos."""
    if not value or not str(value).strip():
        return ''
    normalized = unicodedata.normalize('NFKD', str(value).casefold())
    normalized = ''.join(ch for ch in normalized if not unicodedata.combining(ch))
    return ' '.join(re.sub(r'[^\w]+', ' ', normalized).split())


def admin_deduplicate_quotations(quotations, days=5):
    """Agrupa versiones del mismo huésped y estancia en una ventana real de 5 días.

    Se compara cada versión antigua contra una versión CONSERVADA más reciente,
    evitando agrupar cotizaciones separadas por más de 5 días mediante cadenas.
    Las conversiones de versiones anteriores se preservan al agrupar, sin tocar
    ninguna fila de Supabase ni el revenue de las confirmaciones.
    """
    window = timedelta(days=days)
    earliest = datetime.min.replace(tzinfo=timezone.utc)
    by_guest = {}
    kept = []
    omitted = []
    sorted_quotes = sorted(
        quotations,
        key=lambda q: (q.get('created_timestamp') or earliest, q['quotation_number']),
        reverse=True,
    )
    for quotation in sorted_quotes:
        name = admin_normalize_guest_name(quotation['guest_name'])
        timestamp = quotation.get('created_timestamp')
        newer = None
        if name and timestamp:
            for representative in by_guest.get(name, []):
                difference = representative['created_timestamp'] - timestamp
                same_stay = all(not quotation.get(field) or not representative.get(field)
                                or quotation[field] == representative[field]
                                for field in ('arrival', 'departure'))
                distinct_sales = (quotation['confirmed'] and representative['confirmed']
                                  and not (set(quotation['linked_bookings'])
                                           & set(representative['linked_bookings'])))
                same_eligibility = quotation['excluded'] == representative['excluded']
                if (timedelta(0) <= difference <= window and same_stay
                        and not distinct_sales and same_eligibility):
                    newer = representative
                    break

        if newer is None:
            representative = dict(quotation)
            representative['versions_grouped'] = 1
            representative['omitted_numbers'] = []
            representative['linked_bookings'] = dict(quotation['linked_bookings'])
            kept.append(representative)
            if name and timestamp:
                by_guest.setdefault(name, []).append(representative)
            continue

        newer['versions_grouped'] += 1
        newer['omitted_numbers'].append(quotation['quotation_number'])
        omitted.append({
            'Cotización omitida': quotation['quotation_number'],
            'Fecha omitida': str(quotation['created_at'] or ''),
            'Huésped': quotation['guest_name'],
            'Estado original': quotation['status'],
            'Cotización conservada': newer['quotation_number'],
            'Fecha conservada': str(newer['created_at'] or ''),
        })
        # Si la cotización antigua generó una reserva, la operación comercial
        # sigue siendo una conversión del grupo, aunque la última versión no
        # tenga enlace directo. No se alteran números ni ingresos reales.
        if quotation['confirmed']:
            if not newer['confirmed']:
                newer['status'] = 'Confirmada (otra versión en 5 días)'
                # Keep sales credit with the agent of the actually converted quote,
                # even when a later unconverted version was retained.
                newer['created_by'] = quotation['created_by']
            newer['confirmed'] = True
            newer['excluded'] = False
            newer['linked_bookings'].update(quotation['linked_bookings'])
            newer['confirmation_numbers'] = ', '.join(sorted(newer['linked_bookings']))
    return kept, omitted


def admin_normalize_quotations(raw_rows, confirmed_bookings):
    """Una fila por número de cotización, enlazada por confirmaciones reales."""
    linked = {}
    for b in confirmed_bookings:
        qn = str(b.get('quotation_number') or '').strip()
        if qn:
            linked.setdefault(qn, {})[b['confirmation_number']] = {
                'rooms': len(b['rooms']),
                'room_nights': sum(r['nights'] for r in b['rooms']),
            }

    # En el improbable caso de duplicados, conservar la última versión.
    unique = {}
    for record in sorted(raw_rows, key=lambda r: str(r.get('updated_at') or r.get('created_at') or '')):
        qn = str(record.get('quotation_number') or '').strip()
        if qn:
            unique[qn] = record

    quotations = []
    for qn, rec in unique.items():
        options = [op for op in admin_json(rec.get('options'), []) if isinstance(op, dict)]
        seen_currency = {
            str(op.get('currency')).upper()
            for op in options
            if str(op.get('currency')).upper() in ('USD', 'MXN')
        }
        # No asignar moneda a cotizaciones anteriores que no la guardaron.
        currency = ('MIXTA' if len(seen_currency) > 1 else
                    next(iter(seen_currency)) if seen_currency else 'SIN DEFINIR')
        currency_unmarked = any(str(op.get('currency')).upper() not in ('USD', 'MXN')
                                for op in options)
        if currency_unmarked and seen_currency:
            currency = 'MIXTA / SIN DEFINIR'

        original_status = str(rec.get('status') or 'QUOTED').upper().strip()
        confirmed = bool(linked.get(qn))
        is_test = original_status in ('TEST', 'PRUEBA')
        is_cancelled = original_status in ('CANCELED', 'CANCELLED', 'ANULADA', 'CANCELADA')
        if confirmed:
            display_status = 'Confirmada'
        elif is_test:
            display_status = 'Prueba'
        elif is_cancelled:
            display_status = 'Cancelada'
        elif original_status == 'SENT':
            display_status = 'Enviada sin confirmar'
        elif original_status in ('QUOTED', 'DRAFT'):
            display_status = 'Cotizada / borrador'
        elif original_status == 'CONFIRMED':
            display_status = 'Marcada confirmada (sin reserva vinculada)'
        else:
            display_status = f'{original_status} (sin confirmar)'

        # SOLO la primera opción como referencia individual de la propuesta.
        # Las demás opciones son alternativas, no se suman entre sí.
        first = options[0] if options else {}
        # Valor de ALOJAMIENTO: los servicios legacy se registraban en USD,
        # incluso en cotizaciones MXN; nunca sumarlos o convertirlos aquí.
        first_total = first.get('stay_total_tax_included')
        first_total = admin_number(first_total) if first_total is not None else None
        created = admin_created_date(rec.get('created_at'))
        arrival = admin_date(rec.get('arrival'))
        departure = admin_date(rec.get('departure'))
        nights = int(admin_number(rec.get('nights')))
        if nights <= 0 and arrival and departure and departure > arrival:
            nights = (departure - arrival).days

        quotations.append({
            'quotation_number': qn,
            'guest_name': rec.get('guest_name') or '',
            'guest_email': rec.get('guest_email') or '',
            'created_at': created,
            'created_timestamp': admin_quotation_datetime(rec.get('created_at')),
            'month': created.strftime('%Y-%m') if created else 'Sin fecha',
            'created_by': admin_seller_name(rec.get('created_by')),
            'arrival': arrival,
            'departure': departure,
            'nights': nights,
            'currency': currency,
            'status': display_status,
            'original_status': original_status,
            'confirmed': confirmed,
            'excluded': (is_test or is_cancelled) and not confirmed,
            'option_count': len(options),
            'room_types': ', '.join(dict.fromkeys(str(o.get('room_type') or 'Sin categoría') for o in options)),
            'reference_option_1': first_total,
            'confirmation_numbers': ', '.join(sorted(linked.get(qn, {}))),
            'linked_bookings': dict(linked.get(qn, {})),
        })
    earliest = datetime.min.replace(tzinfo=timezone.utc)
    return sorted(quotations, key=lambda q: (q['created_timestamp'] or earliest,
                                            q['quotation_number']), reverse=True)


def admin_commercial_data(quotes_raw, confirmations_raw, remove_duplicates=True):
    # The same grouping, seller and IDs drive both Admin tabs.
    owners = {str(q['quotation_number']).strip(): q['created_by'] for q in quotes_raw
              if q.get('quotation_number') and q.get('created_by')}
    bookings, removed_count = admin_normalize_confirmations(confirmations_raw, quote_owners=owners)
    quotes = admin_normalize_quotations(quotes_raw, bookings)
    report_quotes, omitted = (admin_deduplicate_quotations(quotes) if remove_duplicates
                             else (quotes, []))
    by_number = {}
    for q in report_quotes:
        for qn in [q['quotation_number'], *q.get('omitted_numbers', [])]:
            by_number[qn] = q
    for booking in bookings:
        q = by_number.get(booking['quotation_number'])
        if q:
            booking.update({
                'quotation_group': q['quotation_number'],
                'quote_created_at': q['created_at'],
                'sale_key': ('cotizacion', q['quotation_number']),
                'created_by': q['created_by'],
                'source': 'Cotización',
            })
        else:
            booking.update({
                'quotation_group': None,
                'quote_created_at': None,
                'sale_key': ('confirmacion', booking['confirmation_number']),
                'source': 'Cotización sin registro' if booking['quotation_number'] else 'Manual',
            })
    return report_quotes, bookings, omitted, removed_count


def admin_quote_sales_counts(quotes):
    linked = {}
    for q in quotes:
        linked.update(q.get('linked_bookings', {}))
    return {
        'quotes': len(quotes),
        'converted': sum(bool(q['confirmed']) for q in quotes),
        'confirmations': len(linked),
        'rooms': sum(b['rooms'] for b in linked.values()),
        'room_nights': sum(b['room_nights'] for b in linked.values()),
    }


def admin_quote_summary(rows, group_by):
    """Reportes de volumen; NO convierten valores de cotización a ventas."""
    aggregated = {}
    for q in rows:
        key = q[group_by]
        result = aggregated.setdefault(key, {
            '_key': key,
            'Cotizaciones': 0,
            'Confirmadas': 0,
            'Confirmaciones generadas': 0,
            'Habitaciones vendidas': 0,
            'Noches habitación vendidas': 0,
            'Sin confirmar': 0,
            'Enviadas sin confirmar': 0,
            'Cotizadas / borrador': 0,
            'Pruebas': 0,
            'Canceladas': 0,
            'Elegibles': 0,
        })
        result['Cotizaciones'] += 1
        if q['confirmed']:
            result['Confirmadas'] += 1
            linked = q['linked_bookings']
            result['Confirmaciones generadas'] += len(linked)
            result['Habitaciones vendidas'] += sum(b['rooms'] for b in linked.values())
            result['Noches habitación vendidas'] += sum(b['room_nights'] for b in linked.values())
        elif q['excluded']:
            if q['status'] == 'Prueba':
                result['Pruebas'] += 1
            else:
                result['Canceladas'] += 1
        else:
            result['Sin confirmar'] += 1
            if q['original_status'] == 'SENT':
                result['Enviadas sin confirmar'] += 1
            elif q['original_status'] in ('QUOTED', 'DRAFT'):
                result['Cotizadas / borrador'] += 1
        if not q['excluded']:
            result['Elegibles'] += 1

    output = []
    for key in sorted(aggregated):
        row = aggregated[key]
        denominator = row['Elegibles']
        result = {
            'Mes' if group_by == 'month' else 'Agente':
                admin_month_label(key) if group_by == 'month' else key,
            **{k: v for k, v in row.items() if k not in ('_key', 'Elegibles')},
            'Conversión (%)': round(100 * row['Confirmadas'] / denominator, 1)
            if denominator else 0.0,
        }
        output.append(result)
    return output


def admin_quote_details(rows):
    """Datos específicos de cada cotización, incluida la no confirmada."""
    return [{
        'Cotización': q['quotation_number'],
        'Versiones agrupadas (5 días)': q.get('versions_grouped', 1),
        'Cotizaciones anteriores omitidas': ', '.join(q.get('omitted_numbers', [])),
        'Fecha cotización': str(q['created_at'] or ''),
        'Estado': q['status'],
        'Huésped': q['guest_name'],
        'Correo': q['guest_email'],
        'Agente': q['created_by'],
        'Llegada': str(q['arrival'] or ''),
        'Salida': str(q['departure'] or ''),
        'Noches estancia': q['nights'],
        'Opciones ofrecidas': q['option_count'],
        'Categorías cotizadas': q['room_types'],
        'Moneda': q['currency'],
        'Alojamiento opción 1 con impuestos (no vendido)': q['reference_option_1'],
        'Venta vinculada': int(q['confirmed']),
        'Confirmaciones generadas': len(q['linked_bookings']),
        'Habitaciones vendidas': sum(b['rooms'] for b in q['linked_bookings'].values()),
        'Noches habitación vendidas': sum(b['room_nights'] for b in q['linked_bookings'].values()),
        'Confirmación(es)': q['confirmation_numbers'],
    } for q in rows]


def admin_period_rows(rows, date_field, key, label):
    mode = st.radio('Periodo del reporte', ['Por mes o año', 'Rango de fechas'],
                    horizontal=True, key=f'{key}_mode')
    dates = [row[date_field] for row in rows if row[date_field]]
    left, right = st.columns(2)
    if mode == 'Rango de fechas':
        latest = max(dates) if dates else datetime.now(ZoneInfo('America/Mazatlan')).date()
        start = left.date_input(f'Desde ({label})', latest.replace(day=1), key=f'{key}_from')
        end = right.date_input(f'Hasta ({label})', latest, key=f'{key}_to')
        if end < start:
            st.warning('La fecha final debe ser igual o posterior a la inicial.')
            return []
        return [row for row in rows if row[date_field] and start <= row[date_field] <= end]

    years = sorted({str(day.year) for day in dates}, reverse=True)
    year = left.selectbox(f'Año de {label}', ['Todos'] + years, index=1 if years else 0,
                          key=f'{key}_year')
    month = right.selectbox(f'Mes de {label}', ['Todos'] + [f'{i:02d}' for i in range(1, 13)],
                            format_func=admin_month_option, key=f'{key}_month')
    return [row for row in rows
            if (year == 'Todos' or (row[date_field] and str(row[date_field].year) == year))
            and (month == 'Todos' or (row[date_field] and f'{row[date_field].month:02d}' == month))]


def admin_show_quotation_dashboard(report_quotes, duplicates_omitted):
    st.subheader('Cotizaciones | Seguimiento comercial')
    st.caption('Cada cotización representa una oportunidad de venta. Una cotización confirmada '
               'cuenta como una venta vinculada, aunque genere varias habitaciones o confirmaciones. '
               'Las opciones ofrecidas no son necesariamente habitaciones vendidas.')
    if not report_quotes:
        st.info('Todavía no hay cotizaciones guardadas en Supabase.')
        return []
    if duplicates_omitted:
        st.caption(f'{len(duplicates_omitted):,} versión(es) anterior(es) agrupada(s) en este reporte.')

    # Los filtros se derivan de COTIZACIONES, no de confirmaciones.
    period_quotes = admin_period_rows(report_quotes, 'created_at', 'aq', 'cotización')
    qcurrency = st.selectbox('Moneda de cotizaciones (sin conversión)',
                             ['Todas'] + sorted({q['currency'] for q in report_quotes}),
                             key='aq_currency')

    col4, col5, col6 = st.columns(3)
    with col4:
        qagent = st.selectbox('Agente de cotización', ['Todos'] + sorted({q['created_by'] for q in report_quotes}),
                              key='aq_agent')
    with col5:
        qstatuses = ['Todos'] + sorted({q['status'] for q in report_quotes})
        qstatus = st.selectbox('Estado de cotización', qstatuses, key='aq_status')
    with col6:
        qsearch = st.text_input('Buscar cotización o huésped',
                                placeholder='Número, nombre o correo', key='aq_search').strip().casefold()

    filtered = [q for q in period_quotes
                if (qcurrency == 'Todas' or q['currency'] == qcurrency)
                and (qagent == 'Todos' or q['created_by'] == qagent)
                and (qstatus == 'Todos' or q['status'] == qstatus)
                and (not qsearch or qsearch in ' '.join([
                    q['quotation_number'], q['guest_name'], q['guest_email']]).casefold())]

    confirmed = sum(q['confirmed'] for q in filtered)
    not_confirmed = sum(not q['confirmed'] and not q['excluded'] for q in filtered)
    valid = sum(not q['excluded'] for q in filtered)
    st.divider()
    kpis = st.columns(4)
    kpis[0].metric('Cotizaciones registradas', f'{len(filtered):,}')
    kpis[1].metric('Ventas vinculadas', f'{confirmed:,}')
    kpis[2].metric('Sin confirmar', f'{not_confirmed:,}')
    kpis[3].metric('Tasa de conversión', f'{confirmed / valid * 100:.1f}%' if valid else 'N/D')
    st.caption('Conversión = cotizaciones vinculadas a una confirmación real / cotizaciones '
               'elegibles creadas en el periodo. Se excluyen las marcadas TEST o canceladas '
               'del denominador, pero permanecen disponibles en el detalle. '
               'La confirmación puede haberse realizado en otro mes.')
    linked_counts = admin_quote_sales_counts(filtered)
    linked_metrics = st.columns(3)
    linked_metrics[0].metric('Confirmaciones generadas', f"{linked_counts['confirmations']:,}")
    linked_metrics[1].metric('Habitaciones vendidas', f"{linked_counts['rooms']:,}")
    linked_metrics[2].metric('Noches habitación vendidas', f"{linked_counts['room_nights']:,}")
    st.caption('Una venta vinculada puede incluir más de una confirmación o habitación; '
               'las ventas manuales no participan en esta conversión.')

    if not filtered:
        st.info('No hay cotizaciones con los filtros seleccionados.')
        return []

    # No sumar propuestas de monedas mezcladas ni opciones alternativas.
    if qcurrency in ('USD', 'MXN'):
        suggested = [q['reference_option_1'] for q in filtered
                     if not q['confirmed'] and not q['excluded']
                     and q['reference_option_1'] is not None]
        if suggested:
            st.metric('Valor referencial de alojamiento pendiente (opción 1)',
                      money(sum(suggested), qcurrency))
            st.caption('No es revenue ni un forecast de cierre: se utiliza únicamente '
                       'la primera alternativa de alojamiento de cada cotización pendiente, con impuestos.')

    monthly = admin_quote_summary(filtered, 'month')
    by_agent = admin_quote_summary(filtered, 'created_by')
    details = admin_quote_details(filtered)

    st.markdown('### Cotizaciones por mes de creación')
    st.dataframe(pd.DataFrame(monthly), use_container_width=True, hide_index=True)
    admin_download_excel('Descargar reporte mensual de cotizaciones (Excel)', monthly,
                       'casa_dorada_cotizaciones_mensual.xlsx', 'aq_month_xlsx', sheet_name='Cotizaciones por mes')

    st.markdown('### Cotizaciones por agente')
    st.dataframe(pd.DataFrame(by_agent), use_container_width=True, hide_index=True)
    admin_download_excel('Descargar reporte de cotizaciones por agente (Excel)', by_agent,
                       'casa_dorada_cotizaciones_agentes.xlsx', 'aq_agent_xlsx', sheet_name='Cotizaciones por agente')

    st.markdown('### Detalle de todas las cotizaciones')
    st.dataframe(pd.DataFrame(details), hide_index=True, use_container_width=True)
    admin_download_excel('Descargar detalle de cotizaciones (Excel)', details,
                       'casa_dorada_cotizaciones_detalle.xlsx', 'aq_details_xlsx', sheet_name='Cotizaciones')

    if duplicates_omitted:
        with st.expander(f'Ver cotizaciones duplicadas omitidas ({len(duplicates_omitted)})'):
            st.caption('Información para auditoría: estas versiones siguen guardadas '
                       'en Supabase y no participan en los indicadores ni los archivos Excel principales.')
            st.dataframe(pd.DataFrame(duplicates_omitted), hide_index=True,
                         use_container_width=True)
            admin_download_excel('Descargar cotizaciones omitidas (Excel)',
                               duplicates_omitted,
                               'casa_dorada_cotizaciones_duplicadas.xlsx',
                               'aq_duplicates_xlsx', sheet_name='Cotizaciones omitidas')

    if any(q['currency'] == 'SIN DEFINIR' for q in filtered):
        st.caption('Las cotizaciones históricas sin moneda guardada se identifican como '
                   'SIN DEFINIR. No se atribuyen automáticamente a USD ni MXN.')
    return filtered


def admin_show_revenue_dashboard(bookings, removed_count, selected_quotes):
    st.subheader('Ventas confirmadas')
    # Exact comparison with the other tab's period, status, seller and quote filters.
    selected_groups = {q['quotation_number'] for q in selected_quotes if q['confirmed']}
    cohort_bookings = [b for b in bookings if b['quotation_group'] in selected_groups]
    cohort_allocations = admin_allocate(cohort_bookings, 'Mes de cotización')
    cohort_sales = admin_sales_counts(cohort_allocations)
    cohort_quotes = admin_quote_sales_counts(selected_quotes)
    st.markdown('#### Conciliación con cotizaciones filtradas')
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Cotizaciones', f"{cohort_quotes['quotes']:,}")
    c2.metric('Ventas vinculadas', f"{cohort_sales['Ventas de cotizaciones']:,}")
    c3.metric('Confirmaciones', f"{len({b['confirmation_number'] for b in cohort_bookings}):,}")
    c4.metric('Habitaciones', f"{sum(len(b['rooms']) for b in cohort_bookings):,}")
    st.caption('Mismo periodo y filtros que Cotizaciones y conversión, todas las monedas. '
               'Solo operaciones vinculadas a esas cotizaciones, aunque se confirmen después. '
               'El reporte de revenue inferior puede usar un periodo de venta distinto.')
    compare_quotes = st.checkbox('Limitar el reporte de revenue a estas cotizaciones',
                                 value=False, key='revenue_quote_cohort')
    if not bookings:
        st.info('Todavía no se encuentran confirmaciones vigentes guardadas en Supabase.')
        return
    base_bookings = cohort_bookings if compare_quotes else bookings
    if not base_bookings:
        st.info('Las cotizaciones filtradas aún no tienen ventas vinculadas.')
        return
    with st.expander('Filtros del reporte', expanded=False):
        legacy_choice = st.selectbox(
            'Moneda de confirmaciones antiguas sin moneda guardada',
            ['SIN DEFINIR', 'USD', 'MXN'], index=0,
            help='Las confirmaciones anteriores a este módulo no guardaban su moneda. '
                 'Selecciona USD o MXN únicamente si puedes corroborarlo.',
        )
        bookings = [dict(b, currency=legacy_choice if b['currency'] == 'SIN DEFINIR' else b['currency'])
                    for b in base_bookings]
        if not bookings:
            st.info('No hay confirmaciones vigentes para analizar.')
            return
        if any(b['currency'] == 'SIN DEFINIR' for b in bookings):
            st.warning('Hay registros históricos sin identificación de moneda. '
                       'Se muestran separados; no se suman como USD o MXN sin tu autorización.')
        if any(b['currency'] == 'MIXTA' for b in bookings):
            st.error('Hay confirmaciones con habitaciones en diferentes monedas; '
                     'están separadas en MIXTA y requieren revisión manual.')
        if removed_count:
            st.caption(f'{removed_count} registros repetidos o no confirmados no se contabilizaron.')

        filter1, filter2, filter3 = st.columns(3)
        with filter1:
            if compare_quotes:
                period_mode = 'Mes de cotización'
                st.caption('Fechas y filtros heredados de Cotizaciones y conversión.')
            else:
                period_mode = st.selectbox(
                    'Agrupar por', ['Mes de confirmación', 'Mes de llegada', 'Mes de estancia'],
                    format_func=lambda mode: 'Fecha de venta (confirmación)' if mode == 'Mes de confirmación' else mode,
                    help='Mes de estancia prorratea el importe de alojamiento entre las noches de cada mes. '
                         'Los servicios se asignan al mes de llegada.',
                )
        with filter2:
            currencies = sorted({b['currency'] for b in bookings})
            currency = st.selectbox('Moneda del reporte (sin conversión)', currencies,
                index=currencies.index('USD') if 'USD' in currencies else 0)
        with filter3:
            if compare_quotes:
                source = 'Cotización'
                st.caption('Origen: Cotización')
            else:
                source = st.selectbox('Origen', ['Todos', 'Cotización', 'Manual', 'Cotización sin registro'])

        currency_bookings = [b for b in bookings if b['currency'] == currency and
                             (source == 'Todos' or b['source'] == source)]
        all_allocations = admin_allocate(currency_bookings, period_mode)
        if not all_allocations:
            st.info('No hay datos en esta combinación de filtros.')
            return

        date_label = {'Mes de confirmación': 'venta', 'Mes de llegada': 'llegada',
                      'Mes de estancia': 'estancia', 'Mes de cotización': 'cotización'}[period_mode]
        period_rows = (all_allocations if compare_quotes else
                       admin_period_rows(all_allocations, 'report_date', 'revenue', date_label))
        agents = sorted({b['created_by'] for b in currency_bookings})
        agent = st.selectbox('Agente', ['Todos'] + agents)

        room_types = sorted({r['room_type'] for b in currency_bookings for r in b['rooms']})
        room_type = st.selectbox('Categoría de habitación', ['Todas'] + room_types)

    allocations = [a for a in period_rows
                   if (agent == 'Todos' or a['created_by'] == agent)
                   and (room_type == 'Todas' or a['room_type'] == room_type)]
    if not allocations:
        st.info('No hay confirmaciones para estos filtros.')
        return

    revenue_net = sum(a['room_net'] for a in allocations)
    revenue_gross = sum(a['room_gross'] for a in allocations)
    ancillary = sum(a['services'] for a in allocations)
    room_nights = sum(a['room_nights'] for a in allocations)
    unique_confs = {a['confirmation_number'] for a in allocations}
    unique_rooms = {a['room_key'] for a in allocations}
    sales = admin_sales_counts(allocations)
    if compare_quotes:
        period_label = 'Cotizaciones filtradas (ver conciliación superior)'
    elif st.session_state.get('revenue_mode') == 'Rango de fechas':
        period_label = (f"{st.session_state['revenue_from']:%d/%m/%Y} – "
                        f"{st.session_state['revenue_to']:%d/%m/%Y}")
    else:
        year = st.session_state.get('revenue_year', 'Todos')
        month = st.session_state.get('revenue_month', 'Todos')
        period_label = ' · '.join([
            'Todos los meses' if month == 'Todos' else admin_month_option(month),
            'Todos los años' if year == 'Todos' else year,
        ])
    st.caption(f'Fecha de {date_label} · {period_label} · {currency} · '
               f'Agente: {agent} · Origen: {source} · Categoría: {room_type}')
    st.markdown('#### Resumen del periodo')
    primary = st.columns(3)
    primary[0].metric('Ventas (operaciones únicas)', f"{sales['Ventas']:,}")
    primary[1].metric('Ingreso neto de hospedaje', money(revenue_net, currency))
    primary[2].metric('ADR neto', money(revenue_net / room_nights if room_nights else 0, currency))
    sources = st.columns(3)
    sources[0].metric('Ventas de cotizaciones', f"{sales['Ventas de cotizaciones']:,}")
    sources[1].metric('Ventas manuales', f"{sales['Ventas manuales']:,}")
    sources[2].metric('Sin cotización localizada', f"{sales['Ventas sin cotización localizada']:,}")
    units = st.columns(3)
    units[0].metric('Confirmaciones', f'{len(unique_confs):,}')
    units[1].metric('Habitaciones vendidas', f'{len(unique_rooms):,}')
    units[2].metric('Noches habitación', f'{room_nights:,}')
    st.caption('Cada cotización (o grupo de versiones) cuenta una sola vez, aunque tenga varias '
               'confirmaciones. Las ventas manuales o sin cotización localizada cuentan por '
               'confirmación. Los ingresos siempre incluyen todas las habitaciones seleccionadas.')
    with st.expander('Desglose de habitaciones, servicios y promedios'):
        st.metric('Noches promedio por habitación', f'{room_nights / len(unique_rooms):.1f}')
        amounts = st.columns(3)
        amounts[0].metric('Hospedaje con impuestos', money(revenue_gross, currency))
        amounts[1].metric('Servicios registrados', money(ancillary, currency))
        amounts[2].metric('Valor total registrado', money(revenue_gross + ancillary, currency))
        st.caption(f'Ingreso promedio por confirmación: '
                   f'{money((revenue_gross + ancillary) / len(unique_confs), currency)}.')

    if currency in ('SIN DEFINIR', 'MIXTA'):
        st.warning('Los importes de este reporte NO tienen moneda verificada; revisa '
                   'los registros históricos antes de utilizarlos en un reporte financiero.')

    monthly_rows = admin_monthly_summary(allocations)
    category_rows = admin_table(allocations, 'room_type', 'Categoría')
    agent_rows = admin_table(allocations, 'created_by', 'Agente')
    detail_rows = admin_confirmation_detail(allocations)

    st.divider()
    tab_agents, tab_months, tab_rooms, tab_detail = st.tabs([
        'Ventas por vendedor', 'Mensual', 'Categorías', 'Reservaciones',
    ])

    with tab_months:
        st.subheader('Evolución mensual')
        st.caption('Una operación puede aparecer en varios meses si tiene confirmaciones o noches '
                   'en meses distintos. No sumes los conteos mensuales para obtener operaciones únicas.')
        st.dataframe(pd.DataFrame(monthly_rows), hide_index=True, use_container_width=True)
        admin_download_excel('Descargar reporte mensual (Excel)', monthly_rows,
            'casa_dorada_revenue_mensual.xlsx', 'admin_monthly_xlsx', sheet_name='Revenue mensual')
    with tab_rooms:
        st.subheader('Producción por categoría')
        st.caption('Una venta con varias categorías puede aparecer en varias filas. '
                   'El total de operaciones únicas se muestra en el resumen.')
        st.dataframe(pd.DataFrame(category_rows), hide_index=True, use_container_width=True)
        admin_download_excel('Descargar reporte por categoría (Excel)', category_rows,
            'casa_dorada_categorias.xlsx', 'admin_rooms_xlsx', sheet_name='Categorías')
    with tab_agents:
        st.subheader('¿Quién vende más?')
        choices = ['Ventas (operaciones únicas)', 'Habitaciones vendidas', 'Ingreso neto de hospedaje']
        if currency in ('SIN DEFINIR', 'MIXTA'):
            choices = choices[:2]
        measure = st.radio('Comparar por', choices, horizontal=True, key='sales_rank_measure')
        field = {'Ventas (operaciones únicas)': 'Ventas', 'Habitaciones vendidas': 'Habitaciones',
                 'Ingreso neto de hospedaje': 'Revenue neto'}[measure]
        ranked = sorted(agent_rows, key=lambda row: (-row[field], row['Agente'].casefold()))
        chart_rows = [{'Vendedor': row['Agente'], 'Valor': row[field],
                       'Etiqueta': (f"{row[field]:,}" if field in ('Ventas', 'Habitaciones')
                                    else money(row[field], currency))}
                      for row in ranked]
        st.caption('Cada operación cuenta una vez por vendedor, según su origen.'
                   if field == 'Ventas' else ('Se contabiliza cada habitación confirmada.' if field == 'Habitaciones'
                   else f'Hospedaje antes de impuestos, expresado en {currency}.'))
        st.vega_lite_chart(spec={
            'data': {'values': chart_rows},
            'height': {'step': 34},
            'encoding': {
                'y': {'field': 'Vendedor', 'type': 'nominal', 'title': None,
                      'sort': [row['Vendedor'] for row in chart_rows],
                      'axis': {'labelLimit': 230}},
                'x': {'field': 'Valor', 'type': 'quantitative',
                      'title': measure if field in ('Ventas', 'Habitaciones') else f'{measure} ({currency})',
                      'scale': {'zero': True},
                      'axis': {'tickMinStep': 1} if field in ('Ventas', 'Habitaciones') else {}},
                'tooltip': [{'field': 'Vendedor'}, {'field': 'Etiqueta', 'title': measure}],
            },
            'layer': [
                {'mark': {'type': 'bar', 'color': '#197C83', 'height': 16}},
                {'mark': {'type': 'text', 'align': 'left', 'dx': 5},
                 'encoding': {'text': {'field': 'Etiqueta'}}},
            ],
            'padding': {'left': 4, 'right': 85, 'top': 6, 'bottom': 4},
        }, use_container_width=True)
        st.dataframe(pd.DataFrame(ranked), hide_index=True, use_container_width=True)
        admin_download_excel('Descargar reporte por agente (Excel)', ranked,
            'casa_dorada_agentes.xlsx', 'admin_agents_xlsx', sheet_name='Ventas por agente')
    with tab_detail:
        st.subheader('Confirmaciones incluidas en el reporte')
        st.caption('Depósito y saldo son importes indicados en cada reserva, NO cobros verificados. '
                   'En filtros de categorías corresponden a la reserva completa. '
                   'En el modo Mes de estancia, los montos mostrados se limitan '
                   'a las noches correspondientes al periodo seleccionado.')
        reservations_df = pd.DataFrame(detail_rows)
        st.dataframe(reservations_df, hide_index=True, use_container_width=True)
        admin_download_excel(
            "Descargar reservaciones (Excel)", detail_rows,
            f"Casa_Dorada_Reservaciones_{currency.replace(' ', '_')}.xlsx",
            "admin_detail_xlsx", sheet_name="Reservaciones",
        )


def admin_show_dashboard():
    st.title('Admin | Cotizaciones y Revenue')
    email = get_logged_in_email()
    if not email:
        st.warning('Inicia sesión con tu cuenta @casadorada.com para acceder a Admin.')
        return

    if st.session_state.get('admin_authorized_email') != email:
        st.session_state['admin_authorized_email'] = None

    if st.session_state.get('admin_authorized_email') != email:
        if st.session_state.get('admin_bad_attempts', 0) >= 5:
            st.error('Demasiados intentos fallidos en esta sesión. Cierra la sesión y contacta al administrador.')
            return
        with st.form('admin_login'):
            pin = st.text_input('Contraseña de Admin', type='password')
            submit = st.form_submit_button('Entrar a Admin', use_container_width=True)
        if submit:
            try:
                configured_password = str(st.secrets.get('admin_password', '1234'))
            except Exception:
                configured_password = '1234'
            if hmac.compare_digest(str(pin).encode('utf-8'), configured_password.encode('utf-8')):
                st.session_state['admin_authorized_email'] = email
                st.session_state['admin_bad_attempts'] = 0
                st.rerun()
            else:
                st.session_state['admin_bad_attempts'] = st.session_state.get('admin_bad_attempts', 0) + 1
                st.error('Contraseña incorrecta.')
        return

    left, right = st.columns([5, 1])
    with left:
        st.caption(f'Sesión administrativa: {email}')
    with right:
        if st.button('Cerrar Admin', use_container_width=True):
            st.session_state['admin_authorized_email'] = None
            st.rerun()

    if st.button('Actualizar datos de Supabase', key='admin_refresh'):
        admin_get_supabase_rows.clear()
        st.rerun()

    remove_duplicates = st.checkbox(
        'Agrupar versiones duplicadas (mismo huésped en 5 días)',
        value=True, key='aq_dedup_five_days',
        help='Conserva la versión más reciente si las fechas de estancia conocidas coinciden. '
             'No fusiona dos cotizaciones con ventas distintas ni una elegible con una cancelada '
             'o de prueba. Se conserva el vendedor de la cotización que convirtió. '
             'No cambia ningún registro de Supabase.',
    )
    try:
        quotes_raw = admin_get_supabase_rows('quotations')
        confirmations_raw = admin_get_supabase_rows('confirmations')
        report_quotes, bookings, omitted, removed_count = admin_commercial_data(
            quotes_raw, confirmations_raw, remove_duplicates)
    except Exception as exc:
        st.error('No fue posible preparar los reportes comerciales desde Supabase.')
        st.code(str(exc))
        return

    quotes_tab, revenue_tab = st.tabs(['Cotizaciones y conversión', 'Revenue confirmado'])
    with quotes_tab:
        selected_quotes = admin_show_quotation_dashboard(report_quotes, omitted)
    with revenue_tab:
        admin_show_revenue_dashboard(bookings, removed_count, selected_quotes)

# ============================================================
# SESSION STATE
# ============================================================

SESSION_DEFAULTS = {

    "google_connected":
        False,

    "google_credentials":
        None,

    "google_email":
        None,

    "gmail_auth_error":
        None,

    "supabase_save_error":
        None,

    "supabase_get_error":
        None,

    "quotation_database_error":
        None,

    "pending_quote":
        None,

    "pending_modified_quote":
        None,

    "pending_confirmation":
        None,

    "pending_action":
        None,

    "auto_draft_success":
        False,

    "auto_send_success":
        False,

    "conf_auto_draft_success":
        False,

    "conf_auto_send_success":
        False,

    "pending_action_error":
        None,

    "confirm_search_results":
        [],

    "selected_quote":
        None,

    "modify_search_results":
        [],

    "modify_selected_quote":
        None,

    "modify_success":
        False,

    "app_lang": 
        "English",

    "app_currency": 
        "USD"

}


for key, default_value in (
    SESSION_DEFAULTS.items()
):

    if key not in st.session_state:

        st.session_state[
            key
        ] = default_value


# ============================================================
# VALIDAR USUARIO OIDC
# ============================================================

validate_logged_in_user()


# ============================================================
# GMAIL CALLBACK
# ============================================================

if (
    "code" in st.query_params
    and "state" in st.query_params
):

    process_google_callback()


# ============================================================
# RESTORE GMAIL CONNECTION
# ============================================================

logged_email = (
    get_logged_in_email()
)

if st.session_state.get("active_oidc_email") != logged_email:
    for key in ("admin_authorized_email", "sales_report_authorized_email",
                "confirm_search_results", "selected_quote", "modify_search_results", "modify_selected_quote"):
        if key in SESSION_DEFAULTS:
            st.session_state[key] = SESSION_DEFAULTS[key]
        else:
            st.session_state.pop(key, None)
    st.session_state["active_oidc_email"] = logged_email

if st.session_state.get("sales_report_authorized_email") != logged_email or not logged_email:
    st.session_state.pop("sales_report_authorized_email", None)

if logged_email:

    if st.session_state.get("google_email") not in (None, logged_email):
        st.session_state.google_credentials = None
        st.session_state.google_connected = False
    restored_credentials = (
        get_credentials()
    )

    if restored_credentials:

        st.session_state.google_connected = True

    else:

        st.session_state.google_connected = False


# ============================================================
# MOSTRAR RESULTADOS AUTOMÁTICOS
# ============================================================

if st.session_state.get(
    "auto_draft_success"
):

    result = (
        st.session_state.auto_draft_success
    )

    if isinstance(result, str) and result.startswith(
        "CD"
    ):

        st.success(
            f"Draft saved successfully in Gmail. "
            f"Quotation #{result}"
        )

    else:

        st.success(
            "Draft saved successfully in Gmail."
        )

    st.session_state.auto_draft_success = False


if st.session_state.get(
    "auto_send_success"
):

    result = (
        st.session_state.auto_send_success
    )

    if isinstance(result, str) and result.startswith(
        "CD"
    ):

        st.success(
            f"Email sent successfully. "
            f"Quotation #{result}"
        )

    else:

        st.success(
            "Email sent successfully."
        )

    st.session_state.auto_send_success = False


if st.session_state.get(
    "pending_action_error"
):

    st.error(
        "The operation was recovered, "
        "but the email action could not be completed."
    )

    with st.expander(
        "Technical details"
    ):

        st.code(
            st.session_state.pending_action_error
        )

    st.session_state.pending_action_error = None


if st.session_state.get(
    "quotation_database_error"
):

    with st.expander(
        "Database diagnostics"
    ):

        st.code(
            st.session_state[
                "quotation_database_error"
            ]
        )

    st.session_state[
        "quotation_database_error"
    ] = None


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown(
        "## Navigation"
    )

    app_mode = st.radio(
        "Select View", 
        [
            "Create Quotation", 
            "Modify Quotation",
            "Confirm Quotation", 
            "Manual Confirmation",
            "Upgrade Confirmation",
            "All Inclusive Confirmation",
            "Sales Reports",
            "Admin"
        ]
    )

    st.divider()

    st.markdown(
        "## Global Settings"
    )

    st.session_state.app_lang = st.radio(
        "Language / Idioma", 
        ["English", "Español"], 
        index=0 if st.session_state.app_lang == "English" else 1
    )

    st.session_state.app_currency = st.radio(
        "Currency / Moneda", 
        ["USD", "MXN"], 
        index=0 if st.session_state.app_currency == "USD" else 1
    )

    lang_code = "en" if st.session_state.app_lang == "English" else "es"
    curr_code = st.session_state.app_currency

    st.divider()

    st.markdown(
        "## Gmail"
    )

    connected_email = (
        get_connected_email()
    )

    if connected_email:

        st.markdown(
            f"""
            <div class="connected-box">

                <div class="connected-title">
                    ✓ Connected
                </div>

                <div class="connected-email">
                    {html_escape(connected_email)}
                </div>

            </div>
            """,
            unsafe_allow_html=True,
        )

        st.caption(
            "Tu conexión de Gmail se guarda de forma "
            "segura y puede recuperarse después de "
            "actualizar la página."
        )

        if st.button("Reset Gmail Connection", key="reset_gmail_connection", use_container_width=True):
            config = get_supabase_config()
            try:
                if config:
                    requests.delete(
                        f"{config['url']}/rest/v1/google_tokens",
                        headers=get_supabase_headers(),
                        params={"email": f"eq.{logged_email}"},
                        timeout=15,
                    ).raise_for_status()
                st.session_state.google_credentials = None
                st.session_state.google_connected = False
                st.session_state.google_email = None
                st.session_state.gmail_auth_error = None
                st.success("Gmail connection reset. Connect Gmail again to reauthorize.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not reset Gmail connection: {exc}")

    else:

        try:

            user_logged_in = (
                st.user.is_logged_in
            )

        except Exception:

            user_logged_in = False

        if not user_logged_in:

            st.info(
                "Gmail se conectará automáticamente "
                "cuando intentes guardar o enviar una cotización."
            )

        else:

            login_url = (
                get_google_login_url()
            )

            st.markdown(
                f"""
                <a href="{login_url}"
                   rel="noopener noreferrer"
                   style="
                       display:block;
                       width:100%;
                       box-sizing:border-box;
                       text-align:center;
                       text-decoration:none;
                       background:#2563eb;
                       color:#ffffff;
                       padding:12px 10px;
                       border-radius:9px;
                       font-weight:600;
                       margin-bottom:10px;
                   ">
                   Connect Gmail
                </a>
                """,
                unsafe_allow_html=True,
            )

            st.caption(
                "Opcional. También puedes conectar Gmail "
                "antes de crear una cotización."
            )

            gmail_error = (
                st.session_state.get(
                    "gmail_auth_error"
                )
            )

            supabase_error = (
                st.session_state.get(
                    "supabase_get_error"
                )
            )

            if gmail_error or supabase_error:

                with st.expander(
                    "Connection diagnostics"
                ):

                    if gmail_error:

                        st.write(
                            "Gmail:"
                        )

                        st.code(
                            gmail_error
                        )

                    if supabase_error:

                        st.write(
                            "Supabase:"
                        )

                        st.code(
                            supabase_error
                        )

    if app_mode == "Create Quotation":

        st.divider()

        st.markdown(
            "### Quote Settings"
        )

        number_options = st.selectbox(

            "Number of quotation options",

            [1, 2, 3, 4, 5],

            index=0,
        )

        st.divider()

        st.caption(
            "Cada opción es independiente y puede "
            "tener diferente habitación, tarifa, "
            "beneficios, servicios y políticas."
        )


# ============================================================
# WORKFLOW: CREATE QUOTATION
# ============================================================

if app_mode == "Create Quotation":

    st.title(
        "Create Quotation"
    )

    st.caption(
        "Create a professional quotation "
        "for your guest."
    )

    st.markdown(
        "## Guest Information"
    )

    st.caption(
        "Basic information for the quotation."
    )

    guest_col1, guest_col2 = (
        st.columns(2)
    )

    with guest_col1:

        guest_name = st.text_input(
            "Guest name",
            placeholder="John Smith",
        )

    with guest_col2:

        guest_email = st.text_input(
            "Guest email",
            placeholder="guest@email.com",
        )

    guest_col3, guest_col4, guest_col5 = (
        st.columns(3)
    )

    with guest_col3:

        arrival = st.date_input(
            "Arrival",
            value=date.today(),
        )

    with guest_col4:

        departure = st.date_input(
            "Departure",
            value=date.today() + timedelta(days=1),
        )

    calculated_nights = (
        departure - arrival
    ).days

    if not 1 <= calculated_nights <= 365:
        st.warning("Departure must be after arrival, with a stay of 1 to 365 nights.")
        st.stop()

    with guest_col5:

        nights = calculated_nights
        st.number_input("Nights", value=nights, disabled=True)

    st.divider()

    all_options = []

    for option_number in range(
        1,
        number_options + 1,
    ):

        st.markdown(
            f"## Quotation Option {option_number}"
        )

        st.caption(
            "Configure this quotation option independently."
        )

        room_type = st.selectbox(

            "Room type",

            list(
                ROOM_TYPES.keys()
            ),

            key=(
                f"room_type_"
                f"{option_number}"
            ),
        )

        st.markdown(
            "### Guests"
        )

        opt_g1, opt_g2 = (
            st.columns(2)
        )

        with opt_g1:

            opt_adults = st.number_input(
                "Adults", 
                min_value=1, 
                max_value=20, 
                value=2, 
                step=1, 
                key=f"adults_{option_number}"
            )

        with opt_g2:

            opt_children = st.number_input(
                "Children", 
                min_value=0, 
                max_value=20, 
                value=0, 
                step=1, 
                key=f"children_{option_number}"
            )

        st.markdown(
            "### Rate"
        )

        st.caption(
            "Enter the total stay amount with taxes included. "
            "The system will calculate all rates automatically."
        )

        rate_col1, rate_col2 = (
            st.columns(2)
        )

        with rate_col1:

            stay_total_tax_included = (
                st.number_input(

                    f"Stay Total Taxes Included ({curr_code})",

                    min_value=0.00,

                    value=0.00,

                    step=100.00,

                    format="%.2f",

                    key=(
                        f"stay_total_tax_included_"
                        f"{option_number}"
                    ),
                )
            )

        with rate_col2:

            valid_until = st.date_input(

                "Quote valid until",

                value=date.today(),

                key=(
                    f"valid_until_"
                    f"{option_number}"
                ),
            )

        calculations = (
            calculate_rate_values(
                stay_total_tax_included,
                nights,
            )
        )

        rate_col3, rate_col4, rate_col5, rate_col6 = (
            st.columns(4)
        )

        with rate_col3:

            st.metric(
                "Nightly Before Taxes",
                money(
                    calculations[
                        "nightly_before_tax"
                    ],
                    curr_code
                ),
            )

        with rate_col4:

            st.metric(
                "Nightly Taxes Included",
                money(
                    calculations[
                        "nightly_with_tax"
                    ],
                    curr_code
                ),
            )

        with rate_col5:

            st.metric(
                "Stay Before Taxes",
                money(
                    calculations[
                        "total_before_tax"
                    ],
                    curr_code
                ),
            )

        with rate_col6:

            st.metric(
                "Taxes 30%",
                money(
                    calculations[
                        "taxes"
                    ],
                    curr_code
                ),
            )

        st.markdown(
            "### Included Benefits"
        )

        st.caption(
            "Select independently the benefits included "
            "in this quotation option."
        )

        defaults = list(
            ROOM_TYPES[
                room_type
            ][
                "default_inclusions"
            ]
        )

        inclusion_signature = (
            room_type
            + "|"
            + "|".join(
                AVAILABLE_INCLUSIONS
            )
        )

        signature_key = (
            "inclusion_signature_"
            + str(option_number)
        )

        old_signature = (
            st.session_state.get(
                signature_key
            )
        )

        if old_signature != inclusion_signature:

            for index, inclusion in enumerate(
                AVAILABLE_INCLUSIONS
            ):

                checkbox_key = (
                    f"inclusion_"
                    f"{option_number}_"
                    f"{index}"
                )

                st.session_state[
                    checkbox_key
                ] = (
                    inclusion in defaults
                )

            st.session_state[
                signature_key
            ] = inclusion_signature

        inclusion_columns = (
            st.columns(2)
        )

        selected_inclusions = []

        for index, inclusion in enumerate(
            AVAILABLE_INCLUSIONS
        ):

            with inclusion_columns[
                index % 2
            ]:

                checkbox_key = (
                    f"inclusion_"
                    f"{option_number}_"
                    f"{index}"
                )

                checked = st.checkbox(

                    inclusion,

                    key=checkbox_key,
                )

                if checked:

                    selected_inclusions.append(
                        inclusion
                    )

        st.markdown(
            "### Additional Services"
        )

        st.caption(
            "Select any additional services. "
            "Their prices will be added automatically."
        )

        service_columns = (
            st.columns(2)
        )

        selected_services = []

        for index, (
            service,
            price
        ) in enumerate(
            ADDITIONAL_SERVICES.items()
        ):

            with service_columns[
                index % 2
            ]:

                service_key = (
                    f"service_"
                    f"{option_number}_"
                    f"{index}"
                )

                selected = st.checkbox(

                    f"{service} — {money(get_service_price(service, curr_code), curr_code)}",

                    key=service_key,
                )

                if selected:

                    selected_services.append(
                        service
                    )

        services_total = sum(

            get_service_price(service, curr_code)
            for service in selected_services
        )

        final_total = (

            calculations[
                "total_with_tax"
            ]

            + services_total
        )

        st.metric(
            "Total Amount",
            money(final_total, curr_code),
        )

        st.markdown(
            "### Deposit Policy"
        )

        if lang_code == "es":

            quotation_deposit_policies = [
                "Se requiere el pago total de la estadía con impuestos incluidos al momento de reservar.",
                "Se requiere el depósito de la primera noche con impuestos incluidos al momento de reservar."
            ]

        else:

            quotation_deposit_policies = [
                "The deposit for the whole stay with taxes included is required upon booking.",
                "The deposit for the first night with taxes included is required upon booking."
            ]

        deposit_policy = st.selectbox(

            "Select deposit policy",

            quotation_deposit_policies,

            key=(
                f"deposit_policy_"
                f"{option_number}"
            ),
        )
        st.markdown(
            "### Cancellation Policy"
        )

        cancellation_policy = st.selectbox(

            "Select cancellation policy",

            CANCELLATION_POLICIES,

            key=(
                f"cancellation_policy_"
                f"{option_number}"
            ),
        )

        st.markdown(
            "### Optional Links"
        )

        link_col1, link_col2 = (
            st.columns(2)
        )

        with link_col1:

            room_360_url = (
                ROOM_TYPES[
                    room_type
                ].get(
                    "360_url",
                    ""
                )
            )

            st.text_input(

                "360° Room View Link",

                value=room_360_url,

                placeholder="https://...",

                key=(
                    f"room_360_url_display_"
                    f"{option_number}_"
                    f"{room_type}"
                ),

                disabled=True,
            )

        with link_col2:

            payment_url = st.text_input(

                "Payment Link",

                placeholder="https://...",

                key=(
                    f"payment_url_"
                    f"{option_number}"
                ),
            )

        option_data = {

            "room_type":
                room_type,

            "adults":
                opt_adults,

            "children":
                opt_children,

            "valid_until":
                valid_until,

            "stay_total_tax_included":
                stay_total_tax_included,

            "selected_inclusions":
                selected_inclusions,

            "selected_services":
                selected_services,

            "deposit_policy":
                deposit_policy,

            "cancellation_policy":
                cancellation_policy,

            "payment_url":
                payment_url,

            "room_360_url":
                room_360_url,

            "currency": curr_code,
        }

        all_options.append(
            option_data
        )

        st.divider()

    email_html = build_email_html(

        guest_name=(
            guest_name
            or "Guest"
        ),

        arrival=arrival,

        departure=departure,

        nights=nights,

        options=all_options,

        lang=lang_code,

        currency=curr_code
    )

    plain_text_email = build_plain_text(

        guest_name=(
            guest_name
            or "Guest"
        ),

        arrival=arrival,

        departure=departure,

        nights=nights,

        options=all_options,

        lang=lang_code,

        currency=curr_code
    )

    st.markdown(
        "## Email Preview"
    )

    st.caption(
        "This preview simulates the actual email your guest will receive."
    )

    b64_email = base64.b64encode(email_html.encode('utf-8')).decode('utf-8')
    iframe_height = 850 + number_options * 750
    iframe_html = f'<iframe src="data:text/html;base64,{b64_email}" width="100%" height="{iframe_height}" style="border:none; border-radius:8px; background:#fff;"></iframe>'
    st.markdown(iframe_html, unsafe_allow_html=True)

    st.markdown(
        "## Actions"
    )

    action_col1, action_col2 = (
        st.columns(2)
    )

    subject = (
        f"{TRANSLATIONS[lang_code]['custom_quotation']} | "
        "Casa Dorada Los Cabos"
    )

    def store_pending_quote_ui(
        action
    ):

        st.session_state.pending_quote = {

            "guest_name":
                guest_name,

            "guest_email":
                guest_email,

            "arrival":
                arrival,

            "departure":
                departure,

            "nights":
                nights,

            "options":
                all_options,

            "subject":
                subject,

            "email_html":
                email_html,

            "plain_text_email":
                plain_text_email,
        }

        st.session_state.pending_action = (
            action
        )

    with action_col1:

        if st.button(

            "💾 Save Draft to Gmail",

            use_container_width=True,
        ):

            if not guest_name:

                st.error(
                    "Please enter the guest name."
                )

            elif not guest_email:

                st.error(
                    "Please enter the guest email."
                )

            else:

                store_pending_quote_ui("draft")

                gmail_service = (
                    get_gmail_service()
                )

                if gmail_service:

                    execute_pending_quote()
                    st.rerun()

                else:

                    try:

                        user_logged_in = (
                            st.user.is_logged_in
                        )

                    except Exception:

                        user_logged_in = False

                    if not user_logged_in:

                        st.info(
                            "Your quotation has been saved. "
                            "Sign in with your @casadorada.com account "
                            "to continue."
                        )

                        st.login()

                    else:

                        login_url = (
                            get_google_login_url()
                        )

                        st.warning(
                            "Your quotation is saved. "
                            "Connect Gmail to continue."
                        )

                        st.markdown(
                            f"""
                            <a href="{login_url}"
                               rel="noopener noreferrer"
                               style="
                                   display:inline-block;
                                   background:#2563eb;
                                   color:#ffffff;
                                   padding:13px 22px;
                                   border-radius:9px;
                                   text-decoration:none;
                                   font-weight:600;
                                   margin-top:8px;
                               ">
                               Continue with Google
                            </a>
                            """,
                            unsafe_allow_html=True,
                        )

                        st.caption(
                            "After authorization, your quotation "
                            "will be saved automatically as a Gmail draft."
                        )

    with action_col2:

        if st.button(

            "📤 Send Email",

            use_container_width=True,
        ):

            if not guest_name:

                st.error(
                    "Please enter the guest name."
                )

            elif not guest_email:

                st.error(
                    "Please enter the guest email."
                )

            else:

                store_pending_quote_ui("send")

                gmail_service = (
                    get_gmail_service()
                )

                if gmail_service:

                    execute_pending_quote()
                    st.rerun()

                else:

                    try:

                        user_logged_in = (
                            st.user.is_logged_in
                        )

                    except Exception:

                        user_logged_in = False

                    if not user_logged_in:

                        st.info(
                            "Your quotation has been saved. "
                            "Sign in with your @casadorada.com account "
                            "to continue."
                        )

                        st.login()

                    else:

                        login_url = (
                            get_google_login_url()
                        )

                        st.warning(
                            "Your quotation is saved. "
                            "Connect Gmail to continue."
                        )

                        st.markdown(
                            f"""
                            <a href="{login_url}"
                               rel="noopener noreferrer"
                               style="
                                   display:inline-block;
                                   background:#2563eb;
                                   color:#ffffff;
                                   padding:13px 22px;
                                   border-radius:9px;
                                   text-decoration:none;
                                   font-weight:600;
                                   margin-top:8px;
                               ">
                               Continue with Google
                            </a>
                            """,
                            unsafe_allow_html=True,
                        )

                        st.caption(
                            "After authorization, the email "
                            "will be sent automatically."
                        )


# ============================================================
# WORKFLOW: MODIFY QUOTATION
# ============================================================

elif app_mode == "Modify Quotation":

    if not get_logged_in_email():
        st.warning("Please sign in with your @casadorada.com account.")
        if st.button("Sign in", key="login_modify_quotation"):
            st.login()
        st.stop()

    st.title(
        "Modify Quotation"
    )

    st.caption(
        "Search for an existing quotation, edit it, and save "
        "the updated version without creating a new quotation number."
    )

    if st.session_state.get("modify_success"):

        st.success(
            st.session_state.modify_success
        )

        st.session_state.modify_success = False

    st.markdown(
        "## Search Quotation"
    )

    modify_search_term = st.text_input(
        "Enter Quotation Number, Guest Name, or Guest Email",
        placeholder="e.g. CD240101-1234 or guest@email.com",
        key="modify_search_term",
    )

    if st.button(
        "Search",
        use_container_width=True,
        key="modify_search_button",
    ):

        if modify_search_term:

            results = search_quotations_in_supabase(
                modify_search_term
            )

            st.session_state.modify_search_results = results
            st.session_state.modify_selected_quote = None

        else:

            st.warning(
                "Please enter a search term."
            )

    modify_results = (
        st.session_state.modify_search_results
    )

    if modify_results:

        st.markdown(
            "### Search Results"
        )

        for q in modify_results:

            with st.container():

                col1, col2, col3, col4, col5 = (
                    st.columns([2, 3, 2, 2, 1])
                )

                col1.write(
                    f"**{q['quotation_number']}**"
                )

                col2.write(
                    f"{q['guest_name']} ({q['guest_email']})"
                )

                col3.write(
                    f"{q['arrival']} to {q['departure']}"
                )

                col4.write(
                    f"Status: **{q['status']}**"
                )

                if col5.button(
                    "Select",
                    key=(
                        "modify_sel_"
                        f"{q['quotation_number']}"
                    ),
                ):

                    if q.get("status") in [
                        "CONFIRMED",
                        "CANCELLED",
                    ]:

                        st.error(
                            "This quotation cannot be modified because "
                            f"its current status is {q.get('status')}."
                        )

                        st.session_state.modify_selected_quote = None

                    else:

                        st.session_state.modify_selected_quote = q
                        st.rerun()

                st.divider()

    modify_quote = (
        st.session_state.modify_selected_quote
    )

    if modify_quote:

        quotation_number = modify_quote[
            "quotation_number"
        ]

        st.markdown(
            f"## Editing: {quotation_number}"
        )

        st.caption(
            "The quotation number will remain unchanged."
        )

        try:
            default_arrival = date.fromisoformat(
                str(modify_quote.get("arrival"))
            )
        except Exception:
            default_arrival = date.today()

        try:
            default_departure = date.fromisoformat(
                str(modify_quote.get("departure"))
            )
        except Exception:
            default_departure = date.today()

        edit_col1, edit_col2 = st.columns(2)

        with edit_col1:

            m_guest_name = st.text_input(
                "Guest name",
                value=modify_quote.get(
                    "guest_name",
                    "",
                ),
                key=(
                    "modify_guest_name_"
                    f"{quotation_number}"
                ),
            )

        with edit_col2:

            m_guest_email = st.text_input(
                "Guest email",
                value=modify_quote.get(
                    "guest_email",
                    "",
                ),
                key=(
                    "modify_guest_email_"
                    f"{quotation_number}"
                ),
            )

        edit_col3, edit_col4, edit_col5 = (
            st.columns(3)
        )

        with edit_col3:

            m_arrival = st.date_input(
                "Arrival",
                value=default_arrival,
                key=(
                    "modify_arrival_"
                    f"{quotation_number}"
                ),
            )

        with edit_col4:

            m_departure = st.date_input(
                "Departure",
                value=default_departure,
                key=(
                    "modify_departure_"
                    f"{quotation_number}"
                ),
            )

        m_calculated_nights = (m_departure - m_arrival).days
        if not 1 <= m_calculated_nights <= 365:
            st.warning("Departure must be after arrival, with a stay of 1 to 365 nights.")
            st.stop()

        with edit_col5:

            m_nights = m_calculated_nights
            st.number_input("Nights", value=m_nights, disabled=True,
                            key=f"modify_nights_{quotation_number}_{m_nights}")

        original_options = modify_quote.get(
            "options",
            [],
        ) or []

        known_currencies = {o.get("currency") for o in original_options if o.get("currency") in ("USD", "MXN")}
        if known_currencies and known_currencies != {curr_code}:
            st.warning("Select the original quotation currency in Global Settings before editing. Mixed-currency quotations must be reviewed separately.")
            st.stop()

        original_count = max(
            1,
            min(5, len(original_options)),
        )

        m_number_options = st.selectbox(
            "Number of quotation options",
            [1, 2, 3, 4, 5],
            index=original_count - 1,
            key=(
                "modify_number_options_"
                f"{quotation_number}"
            ),
        )

        st.divider()

        modified_options = []

        for option_index in range(
            m_number_options
        ):

            option_number = option_index + 1

            if option_index < len(original_options):
                existing_option = original_options[
                    option_index
                ] or {}
            else:
                existing_option = {}

            st.markdown(
                f"## Quotation Option {option_number}"
            )

            existing_room = existing_option.get(
                "room_type",
                list(ROOM_TYPES.keys())[0],
            )

            room_choices = list(
                ROOM_TYPES.keys()
            )

            if existing_room not in room_choices:
                room_choices.insert(
                    0,
                    existing_room,
                )

            room_index = room_choices.index(
                existing_room
            )

            m_room_type = st.selectbox(
                "Room type",
                room_choices,
                index=room_index,
                key=(
                    "modify_room_type_"
                    f"{quotation_number}_"
                    f"{option_number}"
                ),
            )

            st.markdown(
                "### Guests"
            )

            opt_g1, opt_g2 = st.columns(2)

            with opt_g1:

                m_opt_adults = st.number_input(
                    "Adults",
                    min_value=1,
                    max_value=20,
                    value=int(
                        existing_option.get(
                            "adults",
                            modify_quote.get(
                                "adults",
                                2,
                            ),
                        )
                    ),
                    step=1,
                    key=(
                        "modify_adults_"
                        f"{quotation_number}_"
                        f"{option_number}"
                    ),
                )

            with opt_g2:

                m_opt_children = st.number_input(
                    "Children",
                    min_value=0,
                    max_value=20,
                    value=int(
                        existing_option.get(
                            "children",
                            modify_quote.get(
                                "children",
                                0,
                            ),
                        )
                    ),
                    step=1,
                    key=(
                        "modify_children_"
                        f"{quotation_number}_"
                        f"{option_number}"
                    ),
                )

            st.markdown(
                "### Rate"
            )

            rate_col1, rate_col2 = st.columns(2)

            current_total = float(
                existing_option.get(
                    "stay_total_tax_included",
                    0.0,
                ) or 0.0
            )

            with rate_col1:

                m_stay_total = st.number_input(
                    f"Stay Total Taxes Included ({curr_code})",
                    min_value=0.00,
                    value=current_total,
                    step=100.00,
                    format="%.2f",
                    key=(
                        "modify_total_"
                        f"{quotation_number}_"
                        f"{option_number}"
                    ),
                )

            current_valid_until = (
                existing_option.get(
                    "valid_until"
                )
            )

            try:
                current_valid_until = (
                    date.fromisoformat(
                        str(current_valid_until)
                    )
                )
            except Exception:
                current_valid_until = date.today()

            with rate_col2:

                m_valid_until = st.date_input(
                    "Quote valid until",
                    value=current_valid_until,
                    key=(
                        "modify_valid_until_"
                        f"{quotation_number}_"
                        f"{option_number}"
                    ),
                )

            calculations = calculate_rate_values(
                m_stay_total,
                m_nights,
            )

            metric_col1, metric_col2, metric_col3 = (
                st.columns(3)
            )

            metric_col1.metric(
                "Rate per night before taxes",
                money(
                    calculations[
                        "nightly_before_tax"
                    ],
                    curr_code,
                ),
            )

            metric_col2.metric(
                "Rate per night taxes included",
                money(
                    calculations[
                        "nightly_with_tax"
                    ],
                    curr_code,
                ),
            )

            metric_col3.metric(
                "Stay total taxes included",
                money(
                    calculations[
                        "total_with_tax"
                    ],
                    curr_code,
                ),
            )

            st.markdown(
                "### Included Benefits"
            )

            current_inclusions = set(
                existing_option.get(
                    "selected_inclusions",
                    [],
                ) or []
            )

            m_selected_inclusions = []

            for inc_index, inclusion in enumerate(
                AVAILABLE_INCLUSIONS
            ):

                if st.checkbox(
                    inclusion,
                    value=(
                        inclusion in current_inclusions
                    ),
                    key=(
                        "modify_inc_"
                        f"{quotation_number}_"
                        f"{option_number}_"
                        f"{inc_index}"
                    ),
                ):

                    m_selected_inclusions.append(
                        inclusion
                    )

            st.markdown(
                "### Additional Services"
            )

            current_services = set(
                existing_option.get(
                    "selected_services",
                    [],
                ) or []
            )

            m_selected_services = []

            for service_index, service in enumerate(
                ADDITIONAL_SERVICES.keys()
            ):

                service_label = (
                    f"{service} - "
                    f"{money(get_service_price(service, curr_code), curr_code)}"
                )

                if st.checkbox(
                    service_label,
                    value=(
                        service in current_services
                    ),
                    key=(
                        "modify_service_"
                        f"{quotation_number}_"
                        f"{option_number}_"
                        f"{service_index}"
                    ),
                ):

                    m_selected_services.append(
                        service
                    )

            services_total = sum(
                get_service_price(
                    service,
                    curr_code,
                )
                for service in m_selected_services
            )

            st.metric(
                "Total Amount",
                money(
                    calculations[
                        "total_with_tax"
                    ] + services_total,
                    curr_code,
                ),
            )

            st.markdown(
                "### Deposit Policy"
            )

            if lang_code == "es":

                modify_deposit_policies = [
                    "Se requiere el pago total de la estadía con impuestos incluidos al momento de reservar.",
                    "Se requiere el depósito de la primera noche con impuestos incluidos al momento de reservar.",
                ]

            else:

                modify_deposit_policies = [
                    "The deposit for the whole stay with taxes included is required upon booking.",
                    "The deposit for the first night with taxes included is required upon booking.",
                ]

            current_deposit = existing_option.get(
                "deposit_policy",
                modify_deposit_policies[0],
            )

            if current_deposit not in modify_deposit_policies:
                modify_deposit_policies.insert(
                    0,
                    current_deposit,
                )

            m_deposit_policy = st.selectbox(
                "Select deposit policy",
                modify_deposit_policies,
                index=modify_deposit_policies.index(
                    current_deposit
                ),
                key=(
                    "modify_deposit_"
                    f"{quotation_number}_"
                    f"{option_number}"
                ),
            )

            st.markdown(
                "### Cancellation Policy"
            )

            current_cancellation = existing_option.get(
                "cancellation_policy",
                CANCELLATION_POLICIES[0],
            )

            cancellation_choices = list(
                CANCELLATION_POLICIES
            )

            if current_cancellation not in cancellation_choices:
                cancellation_choices.insert(
                    0,
                    current_cancellation,
                )

            m_cancellation_policy = st.selectbox(
                "Select cancellation policy",
                cancellation_choices,
                index=cancellation_choices.index(
                    current_cancellation
                ),
                key=(
                    "modify_cancel_"
                    f"{quotation_number}_"
                    f"{option_number}"
                ),
            )

            st.markdown(
                "### Optional Links"
            )

            link_col1, link_col2 = st.columns(2)

            m_room_360_url = ROOM_TYPES.get(
                m_room_type,
                {},
            ).get(
                "360_url",
                existing_option.get(
                    "room_360_url",
                    "",
                ),
            )

            with link_col1:

                st.text_input(
                    "360° Room View Link",
                    value=m_room_360_url,
                    key=(
                        "modify_360_"
                        f"{quotation_number}_"
                        f"{option_number}_"
                        f"{m_room_type}"
                    ),
                    disabled=True,
                )

            with link_col2:

                m_payment_url = st.text_input(
                    "Payment Link",
                    value=existing_option.get(
                        "payment_url",
                        "",
                    ) or "",
                    placeholder="https://...",
                    key=(
                        "modify_payment_"
                        f"{quotation_number}_"
                        f"{option_number}"
                    ),
                )

            modified_options.append({
                "room_type": m_room_type,
                "adults": m_opt_adults,
                "children": m_opt_children,
                "valid_until": m_valid_until,
                "stay_total_tax_included": m_stay_total,
                "selected_inclusions": m_selected_inclusions,
                "selected_services": m_selected_services,
                "deposit_policy": m_deposit_policy,
                "cancellation_policy": m_cancellation_policy,
                "payment_url": m_payment_url,
                "room_360_url": m_room_360_url,
                "currency": curr_code,
            })

            st.divider()

        modified_email_html = build_email_html(
            guest_name=(
                m_guest_name or "Guest"
            ),
            arrival=m_arrival,
            departure=m_departure,
            nights=m_nights,
            options=modified_options,
            lang=lang_code,
            currency=curr_code,
        )

        modified_plain_text = build_plain_text(
            guest_name=(
                m_guest_name or "Guest"
            ),
            arrival=m_arrival,
            departure=m_departure,
            nights=m_nights,
            options=modified_options,
            lang=lang_code,
            currency=curr_code,
        )

        st.markdown(
            "## Updated Email Preview"
        )

        st.caption(
            "This is the updated quotation that will be saved "
            "to Gmail Drafts."
        )

        b64_modified_email = base64.b64encode(
            modified_email_html.encode(
                "utf-8"
            )
        ).decode(
            "utf-8"
        )

        modify_iframe_height = (
            850 + m_number_options * 750
        )

        modify_iframe_html = (
            '<iframe '
            f'src="data:text/html;base64,{b64_modified_email}" '
            'width="100%" '
            f'height="{modify_iframe_height}" '
            'style="border:none; border-radius:8px; background:#fff;">'
            '</iframe>'
        )

        st.markdown(
            modify_iframe_html,
            unsafe_allow_html=True,
        )

        st.markdown(
            "## Actions"
        )

        modify_action_col1, modify_action_col2 = (
            st.columns(2)
        )

        modified_subject = (
            f"{TRANSLATIONS[lang_code]['custom_quotation']} | "
            "Casa Dorada Los Cabos"
        )

        with modify_action_col1:

            if st.button(
                "Save Changes",
                use_container_width=True,
                key=(
                    "modify_save_"
                    f"{quotation_number}"
                ),
            ):

                if not m_guest_name:

                    st.error(
                        "Please enter the guest name."
                    )

                elif not m_guest_email:

                    st.error(
                        "Please enter the guest email."
                    )

                else:

                    updated_quote = update_quotation_in_supabase(
                        quotation_number=quotation_number,
                        guest_name=m_guest_name,
                        guest_email=m_guest_email,
                        arrival=m_arrival,
                        departure=m_departure,
                        nights=m_nights,
                        options=modified_options,
                        status=modify_quote.get(
                            "status",
                            "QUOTED",
                        ),
                    )

                    if updated_quote:

                        st.success(
                            f"Quotation #{quotation_number} updated successfully."
                        )

                    else:

                        st.error(
                            "The quotation could not be updated."
                        )

        with modify_action_col2:

            if st.button(
                "Save Changes & Create Gmail Draft",
                use_container_width=True,
                key=(
                    "modify_draft_"
                    f"{quotation_number}"
                ),
            ):

                if not m_guest_name:

                    st.error(
                        "Please enter the guest name."
                    )

                elif not m_guest_email:

                    st.error(
                        "Please enter the guest email."
                    )

                else:

                    st.session_state.pending_modified_quote = {
                        "quotation_number": quotation_number,
                        "guest_name": m_guest_name,
                        "guest_email": m_guest_email,
                        "arrival": m_arrival,
                        "departure": m_departure,
                        "nights": m_nights,
                        "options": modified_options,
                        "status": modify_quote.get(
                            "status",
                            "QUOTED",
                        ),
                        "subject": modified_subject,
                        "email_html": modified_email_html,
                        "plain_text_email": modified_plain_text,
                    }

                    st.session_state.pending_action = (
                        "modify_draft"
                    )

                    gmail_service = get_gmail_service()

                    if gmail_service:

                        execute_pending_modified_quote()
                        st.rerun()

                    else:

                        try:

                            user_logged_in = (
                                st.user.is_logged_in
                            )

                        except Exception:

                            user_logged_in = False

                        if not user_logged_in:

                            st.info(
                                "Your changes have been saved temporarily. "
                                "Sign in with your @casadorada.com account "
                                "to continue."
                            )

                            st.login()

                        else:

                            login_url = get_google_login_url()

                            st.warning(
                                "Your changes are saved temporarily. "
                                "Connect Gmail to create the updated draft."
                            )

                            st.markdown(
                                f"""
                                <a href="{login_url}"
                                   rel="noopener noreferrer"
                                   style="
                                       display:inline-block;
                                       background:#2563eb;
                                       color:#ffffff;
                                       padding:13px 22px;
                                       border-radius:9px;
                                       text-decoration:none;
                                       font-weight:600;
                                       margin-top:8px;
                                   ">
                                   Continue with Google
                                </a>
                                """,
                                unsafe_allow_html=True,
                            )

                            st.caption(
                                "After authorization, the quotation will be "
                                "updated and the new Gmail draft will be "
                                "created automatically."
                            )


# ============================================================
# WORKFLOW: CONFIRM QUOTATION
# ============================================================

elif app_mode == "Confirm Quotation":

    if not get_logged_in_email():
        st.warning("Please sign in with your @casadorada.com account.")
        if st.button("Sign in", key="login_confirm_quotation"):
            st.login()
        st.stop()

    st.title(
        "Confirm Quotation"
    )

    st.caption(
        "Search for an existing quotation and convert it "
        "into a confirmed reservation."
    )
    
    st.markdown(
        "## Search Quotation"
    )

    search_term = st.text_input(
        "Enter Quotation Number, Guest Name, or Guest Email", 
        placeholder="e.g. CD240101-1234 or guest@email.com"
    )
    
    if st.button("Search", use_container_width=True):

        if search_term:

            results = search_quotations_in_supabase(search_term)
            st.session_state.confirm_search_results = results
            st.session_state.selected_quote = None

        else:

            st.warning("Please enter a search term.")
            
    results = st.session_state.confirm_search_results

    if results:

        st.markdown(
            "### Search Results"
        )

        for q in results:

            with st.container():

                col1, col2, col3, col4 = st.columns([2, 3, 2, 2])

                col1.write(f"**{q['quotation_number']}**")
                col2.write(f"{q['guest_name']} ({q['guest_email']})")
                col3.write(f"{q['arrival']} to {q['departure']}")
                col4.write(f"Status: **{q['status']}**")
                
                if st.button("Select", key=f"sel_{q['quotation_number']}"):

                    if q['status'] in ['CONFIRMED', 'CANCELLED']:

                        st.error(
                            f"Cannot confirm this quotation. "
                            f"Current status is {q['status']}."
                        )

                        st.session_state.selected_quote = None

                    else:

                        st.session_state.selected_quote = q

                st.divider()

    selected_quote = st.session_state.selected_quote

    if selected_quote:

        st.markdown(
            f"## Confirming: {selected_quote['quotation_number']}"
        )

        st.write(
            f"**Guest:** {selected_quote['guest_name']} | "
            f"**Email:** {selected_quote['guest_email']}"
        )

        st.write(
            f"**Stay:** {selected_quote['arrival']} to {selected_quote['departure']} "
            f"({selected_quote['nights']} nights)"
        )
        
        st.markdown(
            "### Select Options to Confirm"
        )

        options = selected_quote.get("options", [])
        
        selected_options = []

        for i, opt in enumerate(options):

            if st.checkbox(
                f"Option {i+1}: {opt['room_type']} - {money(opt['final_total'], opt.get('currency') or curr_code)}", 
                key=f"chk_opt_{selected_quote['quotation_number']}_{i}"
            ):
                selected_options.append(opt)
            
        if not selected_options:

            st.warning("Please select at least one option to continue.")

        else:

            # ============================================================
            # MULTIPLE ROOMS / SELECTED OPTIONS
            # ============================================================

            known_currencies = {opt.get("currency") for opt in selected_options if opt.get("currency") in ("USD", "MXN")}
            if known_currencies and known_currencies != {curr_code}:
                st.warning("Select the quotation currency in Global Settings before confirming. Do not combine USD and MXN options.")
                st.stop()
            confirmation_rooms = []

            for opt in selected_options:

                confirmation_rooms.append({
                    "room_type": opt.get("room_type", ""),
                    "adults": int(
                        opt.get(
                            "adults",
                            selected_quote.get("adults", 2),
                        )
                    ),
                    "children": int(
                        opt.get(
                            "children",
                            selected_quote.get("children", 0),
                        )
                    ),
                    "nights": int(selected_quote.get("nights", 1)),
                    # Metadata guardada en JSONB rooms para reportes.
                    # Las cotizaciones antiguas no traían moneda;
                    # no inventar esa información al confirmar.
                    "currency": opt.get("currency"),
                    "additional_services_total": (
                        round(sum(
                            get_service_price(service, opt["currency"])
                            for service in (opt.get("selected_services") or [])
                        ), 2) if opt.get("currency") in ("USD", "MXN")
                        else None
                    ),
                    "rate_per_night": float(
                        opt.get("nightly_taxes_included", 0)
                    ),
                    # Base de habitación únicamente. Los servicios se agregan después
                    # para evitar contarlos dos veces.
                    "stay_total": float(
                        opt.get(
                            "stay_total_tax_included",
                            opt.get("final_total", 0)
                            - opt.get("additional_services_total", 0),
                        )
                    ),
                    "selected_inclusions": opt.get(
                        "selected_inclusions", []
                    ),
                    "selected_services": opt.get(
                        "selected_services", []
                    ),
                })

            selected_opt_adults = sum(
                room["adults"] for room in confirmation_rooms
            )

            selected_opt_children = sum(
                room["children"] for room in confirmation_rooms
            )

            stay_total = sum(
                room["stay_total"] for room in confirmation_rooms
            )

            rate_per_night = sum(
                room["rate_per_night"] for room in confirmation_rooms
            )

            # Legacy room_type field: keep the first room only.
            # The complete multi-room detail is stored in `rooms`.
            legacy_room_type = (
                confirmation_rooms[0]["room_type"]
                if confirmation_rooms
                else ""
            )

            # Combinar inclusiones y servicios sin duplicados.
            comb_inclusions = []
            comb_services = []

            for room in confirmation_rooms:
                for inc in room.get("selected_inclusions", []):
                    if inc not in comb_inclusions:
                        comb_inclusions.append(inc)

                for srv in room.get("selected_services", []):
                    if srv not in comb_services:
                        comb_services.append(srv)

            can_policy_default = selected_options[0].get(
                "cancellation_policy",
                CANCELLATION_POLICIES[0],
            )

            st.markdown("### Payment & Comments")

            payment_status = st.radio(
                "Payment Status",
                ["First Night Deposit", "Fully Paid"],
            )

            # ============================================================
            # ADDITIONAL SERVICES TOTAL
            # ============================================================

            additional_services_total = 0.00

            for room in confirmation_rooms:
                for service in room.get("selected_services", []):
                    additional_services_total += get_service_price(
                        service,
                        curr_code,
                    )

            # ============================================================
            # GRAND TOTAL
            # ============================================================

            grand_total = stay_total + additional_services_total

            # ============================================================
            # PAYMENT STATUS
            # ============================================================

            if payment_status == "Fully Paid":
                deposit = grand_total
                balance = 0.00
                payment_status_trans = TRANSLATIONS[lang_code][
                    "fully_paid"
                ]
            else:
                # First night deposit = suma de la primera noche
                # de TODOS los cuartos. Los servicios NO forman parte
                # del depósito inicial.
                deposit = rate_per_night
                balance = max(grand_total - deposit, 0.00)
                payment_status_trans = TRANSLATIONS[lang_code][
                    "first_night_deposit"
                ]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Amount",
                money(grand_total, curr_code),
            )
            col2.metric(
                "Deposit",
                money(deposit, curr_code),
            )
            col3.metric(
                "Balance Due",
                money(balance, curr_code),
            )

            comments = st.text_area(
                "Comments (Internal Notes)",
                placeholder="e.g. Payment received by transfer.",
            )

            special_requests = st.text_area(
                "Special Requests (Guest Needs)",
                placeholder="e.g. Early check-in, Anniversary setup.",
            )

            st.markdown("### Confirmation Details")

            hotel_conf_number = st.text_input(
                "Hotel Confirmation Number",
                placeholder="Leave blank to auto-generate (CN...)",
            )

            t_ui = TRANSLATIONS.get(
                lang_code,
                TRANSLATIONS["en"],
            )

            if payment_status == "Fully Paid":
                conf_deposit_policy = t_ui.get(
                    "fully_paid_policy",
                    "Reservation is fully paid."
                    if lang_code == "en"
                    else "La reservación está totalmente pagada.",
                )
            else:
                conf_deposit_policy = (
                    t_ui.get(
                        "first_night_policy",
                        "Reservation is guaranteed with the first night deposit, "
                        "balance to pay due check in: ",
                    )
                    + money(balance, curr_code)
                )

            st.markdown("### Deposit Policy")
            st.info(conf_deposit_policy)

            st.markdown("### Actions")
            col_act1, col_act2 = st.columns(2)

            def store_pending_confirmation_ui(action):
                conf_number = (
                    hotel_conf_number.strip()
                    if hotel_conf_number.strip()
                    else generate_confirmation_number()
                )

                st.session_state.pending_confirmation = {
                    "confirmation_number": conf_number,
                    "quotation_number": selected_quote[
                        "quotation_number"
                    ],
                    "quoted_by": selected_quote.get("created_by"),
                    "guest_name": selected_quote["guest_name"],
                    "guest_email": selected_quote["guest_email"],
                    "arrival": selected_quote["arrival"],
                    "departure": selected_quote["departure"],
                    "nights": selected_quote["nights"],
                    "adults": selected_opt_adults,
                    "children": selected_opt_children,
                    "room_type": legacy_room_type,
                    "rate_per_night": rate_per_night,
                    "stay_total": stay_total,
                    "first_night_amount": deposit,
                    "rooms": confirmation_rooms,
                    "total_amount": grand_total,
                    "balance_due": balance,
                    "payment_status": payment_status_trans,
                    "comments": comments,
                    "special_requests": special_requests,
                    # Conservamos cada opción original para mantener
                    # los detalles de habitaciones/servicios en Supabase.
                    "additional_services": selected_options,
                    "subject": (
                        f"Booking Confirmation #{conf_number} | "
                        "Casa Dorada Los Cabos"
                    ),
                    "email_html": build_confirmation_email_html(
                        conf_number,
                        selected_quote["guest_name"],
                        selected_quote["arrival"],
                        selected_quote["departure"],
                        selected_opt_adults,
                        selected_opt_children,
                        selected_quote["nights"],
                        legacy_room_type,
                        rate_per_night,
                        stay_total,
                        deposit,
                        balance,
                        payment_status_trans,
                        special_requests,
                        conf_deposit_policy,
                        can_policy_default,
                        comb_inclusions,
                        comb_services,
                        lang_code,
                        curr_code,
                        rooms=confirmation_rooms,
                        total_amount=grand_total,
                    ),
                    "plain_text_email": build_confirmation_plain_text(
                        conf_number,
                        selected_quote["guest_name"],
                        selected_quote["arrival"],
                        selected_quote["departure"],
                        selected_opt_adults,
                        selected_opt_children,
                        selected_quote["nights"],
                        legacy_room_type,
                        rate_per_night,
                        stay_total,
                        deposit,
                        balance,
                        payment_status_trans,
                        special_requests,
                        conf_deposit_policy,
                        can_policy_default,
                        comb_inclusions,
                        comb_services,
                        lang_code,
                        curr_code,
                        rooms=confirmation_rooms,
                        total_amount=grand_total,
                    ),
                }

                st.session_state.pending_action = action

            with col_act1:
                if st.button(
                    "💾 Generate & Save Draft",
                    use_container_width=True,
                ):
                    store_pending_confirmation_ui("draft")

                    if get_gmail_service():
                        execute_pending_confirmation()
                        st.rerun()
                    else:
                        st.warning(
                            "Connect Gmail to generate confirmation."
                        )
                        st.markdown(
                            f"""
                            <a href="{get_google_login_url()}"
                               style="display:inline-block; background:#2563eb; color:#ffffff; padding:13px 22px; border-radius:9px; text-decoration:none;">
                               Connect Google
                            </a>
                            """,
                            unsafe_allow_html=True,
                        )

                if st.session_state.get("conf_auto_draft_success"):
                    result = st.session_state.conf_auto_draft_success

                    if isinstance(result, str) and "failed" in result:
                        st.warning(result)
                    else:
                        st.success(
                            "✅ Reservation Confirmed! Draft saved "
                            f"successfully. Confirmation #{result}"
                        )
                        st.balloons()

                    st.session_state.conf_auto_draft_success = False

            with col_act2:
                if st.button(
                    "📤 Generate & Send Email",
                    use_container_width=True,
                ):
                    store_pending_confirmation_ui("send")

                    if get_gmail_service():
                        execute_pending_confirmation()
                        st.rerun()
                    else:
                        st.warning(
                            "Connect Gmail to generate confirmation."
                        )
                        st.markdown(
                            f"""
                            <a href="{get_google_login_url()}"
                               style="display:inline-block; background:#2563eb; color:#ffffff; padding:13px 22px; border-radius:9px; text-decoration:none;">
                               Connect Google
                            </a>
                            """,
                            unsafe_allow_html=True,
                        )

                if st.session_state.get("conf_auto_send_success"):
                    result = st.session_state.conf_auto_send_success

                    if isinstance(result, str) and "failed" in result:
                        st.warning(result)
                    else:
                        st.success(
                            "✅ Reservation Confirmed! Email sent "
                            f"successfully. Confirmation #{result}"
                        )
                        st.balloons()

                    st.session_state.conf_auto_send_success = False


# ============================================================
# WORKFLOW: MANUAL CONFIRMATION
# ============================================================

elif app_mode == "Manual Confirmation":

    if not get_logged_in_email():
        st.warning("Please sign in with your @casadorada.com account.")
        if st.button("Sign in", key="login_manual_confirmation"):
            st.login()
        st.stop()

    st.title(
        "Manual Confirmation"
    )

    st.caption(
        "Create a reservation confirmation directly "
        "without a previous quotation."
    )
    
    st.markdown(
        "## Guest & Stay Information"
    )
    
    mc_col1, mc_col2 = st.columns(2)

    with mc_col1:

        m_guest_name = st.text_input("Guest name", placeholder="John Smith", key="m_gname")

    with mc_col2:

        m_guest_email = st.text_input("Guest email", placeholder="guest@email.com", key="m_gemail")

    mc_col3, mc_col4 = st.columns(2)

    with mc_col3:

        m_arrival = st.date_input("Arrival", value=date.today(), key="m_arr")

    with mc_col4:

        m_departure = st.date_input("Departure", value=date.today() + timedelta(days=1), key="m_dep")

    mc_col5, mc_col6, mc_col7 = st.columns(3)

    m_calculated_nights = (m_departure - m_arrival).days
    if m_calculated_nights <= 0:
        st.warning("Departure must be after arrival.")
        st.stop()

    with mc_col5:

        m_adults = st.number_input("Adults", min_value=1, max_value=20, value=2, step=1, key="m_adults")

    with mc_col6:

        m_children = st.number_input("Children", min_value=0, max_value=20, value=0, step=1, key="m_child")

    with mc_col7:

        m_nights = m_calculated_nights 
        st.number_input("Nights", min_value=1, value=m_nights, step=1, disabled=True,)
        
    st.divider()

    st.markdown(
        "## Reservation Information"
    )
    
    r_col1, r_col2 = st.columns(2)

    with r_col1:

        m_room_type = st.selectbox("Room type", list(ROOM_TYPES.keys()), key="m_rtype")

    with r_col2:

        m_stay_total = st.number_input(f"Stay Total Taxes Included ({curr_code})", min_value=0.00, value=0.00, step=100.00, format="%.2f", key="m_stotal")
        
    m_calc = calculate_rate_values(m_stay_total, m_nights)
    m_nightly_rate = m_calc["nightly_with_tax"]
    
    m_payment_status = st.radio("Payment Status", ["First Night Deposit", "Fully Paid"], key="m_pstat")
    
    if m_payment_status == "Fully Paid":

        m_deposit = float(m_stay_total)
        m_balance = 0.00
        payment_status_trans = TRANSLATIONS[lang_code]["fully_paid"]

    else:

        m_deposit = float(m_nightly_rate)
        m_balance = float(m_stay_total) - m_deposit
        payment_status_trans = TRANSLATIONS[lang_code]["first_night_deposit"]
        
    st.markdown(
        "### Included Benefits"
    )

    m_defaults = list(
        ROOM_TYPES[m_room_type]["default_inclusions"]
    )

    m_inc_signature = (
        m_room_type 
        + "|" 
        + "|".join(AVAILABLE_INCLUSIONS)
    )

    m_sig_key = "m_inclusion_signature"

    if st.session_state.get(m_sig_key) != m_inc_signature:

        for index, inclusion in enumerate(AVAILABLE_INCLUSIONS):

            st.session_state[f"m_inc_{index}"] = (inclusion in m_defaults)

        st.session_state[m_sig_key] = m_inc_signature

    m_inc_cols = st.columns(2)
    m_selected_inclusions = []

    for index, inclusion in enumerate(AVAILABLE_INCLUSIONS):

        with m_inc_cols[index % 2]:

            if st.checkbox(inclusion, key=f"m_inc_{index}"):

                m_selected_inclusions.append(inclusion)

    st.markdown(
        "### Additional Services"
    )

    m_srv_cols = st.columns(2)
    m_selected_services = []

    for index, (service, price) in enumerate(ADDITIONAL_SERVICES.items()):

        with m_srv_cols[index % 2]:

            if st.checkbox(f"{service} — {money(get_service_price(service, curr_code), curr_code)}", key=f"m_srv_{index}"):

                m_selected_services.append(service)

    m_services_total = sum(get_service_price(service, curr_code) for service in m_selected_services)
    m_grand_total = float(m_stay_total) + m_services_total
    if m_payment_status == "Fully Paid":
        m_deposit = m_grand_total
        m_balance = 0.0
    else:
        m_balance = max(m_grand_total - m_deposit, 0.0)
    p_col1, p_col2, p_col3 = st.columns(3)
    p_col1.metric("Total Amount", money(m_grand_total, curr_code))
    p_col2.metric("Deposit", money(m_deposit, curr_code))
    p_col3.metric("Balance Due", money(m_balance, curr_code))
    
    st.markdown(
        "### Payment & Comments"
    )

    m_comments = st.text_area(
        "Comments (Internal Notes)", 
        placeholder="e.g. Payment received by transfer.", 
        key="m_comm"
    )
    
    m_special = st.text_area(
        "Special Requests (Guest Needs)", 
        placeholder="e.g. Early check-in, Anniversary setup.", 
        key="m_spec"
    )
    
    st.markdown(
        "### Confirmation Details"
    )

    m_hotel_conf_number = st.text_input(
        "Hotel Confirmation Number", 
        placeholder="Leave blank to auto-generate (CN...)", 
        key="m_hconf"
    )

    st.markdown(
        "### Deposit Policy"
    )

    t_ui = TRANSLATIONS.get(lang_code, TRANSLATIONS["en"])

    if m_payment_status == "Fully Paid":
        dynamic_m_dep = t_ui.get("fully_paid_policy", "Reservation is fully paid." if lang_code == "en" else "La reservación está totalmente pagada.")
    else:
        dynamic_m_dep = f"{t_ui.get('first_night_policy', 'Reservation is guaranteed with the first night deposit, balance to pay due check in: ')}{money(m_balance, curr_code)}"
            
    m_dep_pol = dynamic_m_dep
    
    st.info(m_dep_pol)

    st.markdown(
        "### Cancellation Policy"
    )

    m_can_pol = st.selectbox(
        "Select cancellation policy", 
        CANCELLATION_POLICIES, 
        key="m_cpol"
    )

    st.markdown(
        "### Email Preview & Actions"
    )

    import streamlit.components.v1 as components

    # --- INICIO DEL PREVIEW ---
    with st.expander("👀 View Email Preview", expanded=False):
        if not m_guest_name:
            st.info("☝️ Enter the guest's name to generate the preview.")
        else:
            # Usamos un número temporal si aún no han escrito uno
            preview_conf_number = m_hotel_conf_number.strip() if m_hotel_conf_number.strip() else "CN-PREVIEW"
            
            preview_html = build_confirmation_email_html(
                preview_conf_number, m_guest_name, m_arrival, m_departure, m_adults, m_children, m_nights,
                m_room_type, m_nightly_rate, m_stay_total, m_deposit, m_balance, payment_status_trans,
                m_special, m_dep_pol, m_can_pol, m_selected_inclusions, m_selected_services, lang_code, curr_code
            )
            
            components.html(preview_html, height=650, scrolling=True)
    # --- FIN DEL PREVIEW ---

    m_act1, m_act2 = st.columns(2)

    def store_manual_pending_ui(action):
        # ... (aquí sigue tu código normal de store_manual_pending_ui) ...
        conf_number = m_hotel_conf_number.strip() if m_hotel_conf_number.strip() else generate_confirmation_number()

        st.session_state.pending_confirmation = {
            "confirmation_number": conf_number,
            "quotation_number": None,
            "guest_name": m_guest_name,
            "guest_email": m_guest_email,
            "arrival": m_arrival,
            "departure": m_departure,
            "nights": m_nights,
            "adults": m_adults,
            "children": m_children,
            "room_type": m_room_type,
            "rate_per_night": m_nightly_rate,
            "stay_total": m_stay_total,
            "first_night_amount": m_deposit,
            "rooms": [{
                "room_type": m_room_type,
                "adults": int(m_adults),
                "children": int(m_children),
                "nights": int(m_nights),
                "currency": curr_code,
                "additional_services_total": round(sum(
                    get_service_price(service, curr_code)
                    for service in m_selected_services
                ), 2),
                "rate_per_night": float(m_nightly_rate),
                "stay_total": float(m_stay_total),
                "selected_inclusions": m_selected_inclusions,
                "selected_services": m_selected_services,
            }],
            "balance_due": m_balance,
            "payment_status": payment_status_trans,
            "comments": m_comments,
            "special_requests": m_special,
            "additional_services": {"source": "manual"},
            "subject": f"Booking Confirmation #{conf_number} | Casa Dorada Los Cabos",
            "email_html": build_confirmation_email_html(
                conf_number, m_guest_name, m_arrival, m_departure, m_adults, m_children, m_nights,
                m_room_type, m_nightly_rate, m_stay_total, m_deposit, m_balance, payment_status_trans,
                m_special, m_dep_pol, m_can_pol, m_selected_inclusions, m_selected_services, lang_code, curr_code
            ),
            "plain_text_email": build_confirmation_plain_text(
                conf_number, m_guest_name, m_arrival, m_departure, m_adults, m_children, m_nights,
                m_room_type, m_nightly_rate, m_stay_total, m_deposit, m_balance, payment_status_trans,
                m_special, m_dep_pol, m_can_pol, m_selected_inclusions, m_selected_services, lang_code, curr_code
            )
        }
        st.session_state.pending_action = action

    with m_act1:
        if st.button("💾 Generate Manual Draft", use_container_width=True):
            if not m_guest_name or not m_guest_email:
                st.error("Guest name and email are required.")
            else:
                store_manual_pending_ui("draft")
                if get_gmail_service():
                    execute_pending_confirmation()
                    st.rerun()
                else:
                    st.warning("Connect Gmail to generate confirmation.")
                    st.markdown(
                        f"""
                        <a href="{get_google_login_url()}" 
                           style="display:inline-block; background:#2563eb; color:#ffffff; padding:13px 22px; border-radius:9px; text-decoration:none;">
                           Connect Google
                        </a>
                        """, 
                        unsafe_allow_html=True
                    )

        if st.session_state.get("conf_auto_draft_success"):
            result = st.session_state.conf_auto_draft_success
            if isinstance(result, str) and "failed" in result:
                st.warning(result)
            else:
                st.success(f"✅ Reservation Confirmed! Draft saved successfully. Confirmation #{result}")
                st.balloons()
            st.session_state.conf_auto_draft_success = False

    with m_act2:
        if st.button("📤 Generate & Send Email", use_container_width=True):
            if not m_guest_name or not m_guest_email:
                st.error("Guest name and email are required.")
            else:
                store_manual_pending_ui("send")
                if get_gmail_service():
                    execute_pending_confirmation()
                    st.rerun()
                else:
                    st.warning("Connect Gmail to generate confirmation.")
                    st.markdown(
                        f"""
                        <a href="{get_google_login_url()}" 
                           style="display:inline-block; background:#2563eb; color:#ffffff; padding:13px 22px; border-radius:9px; text-decoration:none;">
                           Connect Google
                        </a>
                        """, 
                        unsafe_allow_html=True
                    )

        if st.session_state.get("conf_auto_send_success"):
            result = st.session_state.conf_auto_send_success
            if isinstance(result, str) and "failed" in result:
                st.warning(result)
            else:
                st.success(f"✅ Reservation Confirmed! Email sent successfully. Confirmation #{result}")
                st.balloons()
            st.session_state.conf_auto_send_success = False

# ============================================================
# WORKFLOWS: UPGRADES, ALL INCLUSIVE & SALES REPORTS
# ============================================================

elif app_mode == "Upgrade Confirmation":
    render_upsell_form("upgrade")
    render_upsell_preview("upgrade")

elif app_mode == "All Inclusive Confirmation":
    render_upsell_form("ai")
    render_upsell_preview("ai")

elif app_mode == "Sales Reports":
    render_sales_reports()

# ============================================================
# WORKFLOW: ADMIN
# ============================================================

elif app_mode == "Admin":
    admin_show_dashboard()
