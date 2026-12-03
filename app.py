import io
import os
from datetime import date, timedelta
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import streamlit as st

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="CRM Télécom & Bureautique",
    layout="wide",
    page_icon="📞",
)

FICHIER_SECOURS = "crm_sauvegarde_secours.csv"
SPREADSHEET_ID_DEFAUT = "1WpeZOaw5UvUfEwJaZ_RpNoIYNYryhtGI_9zjSsFOlWg"

COLONNES_CRM = [
    "Entreprise",
    "Contact",
    "Téléphone",
    "Ville",
    "Adresse",
    "Activité",
    "Statut",
    "Fibre / Backup",
    "Téléphonie Fixe/Mob",
    "Copieurs A3/A4",
    "Alarme / Vidéo",
    "Date Relance",
    "Commentaires",
]

STATUTS_VALIDES = [
    "📞 Relance Tél",
    "📧 À mailer",
    "📅 OK - Mail + Relance RDV",
    "🤝 OK - RDV Fixé",
    "🔴 Perdu (Relance 2-3 ans)",
]

MAPPING_COLONNES = {
    "entreprise": "Entreprise",
    "agence": "Entreprise",
    "societe": "Entreprise",
    "société": "Entreprise",
    "raison sociale": "Entreprise",
    "nom": "Entreprise",
    "contact": "Contact",
    "directeur": "Contact",
    "interlocuteur": "Contact",
    "telephone": "Téléphone",
    "téléphone": "Téléphone",
    "tel": "Téléphone",
    "tél": "Téléphone",
    "ville": "Ville",
    "cp": "Ville",
    "département": "Ville",
    "adresse": "Adresse",
    "activité": "Activité",
    "activié": "Activité",
    "statut": "Statut",
    "situation": "Statut",
    "tache": "Statut",
    "qualification": "Statut",
    "date relance": "Date Relance",
    "situation / date relance": "Date Relance",
    "relance": "Date Relance",
    "date": "Date Relance",
    "date prise de contat": "Date Relance",
    "commentaires": "Commentaires",
    "commentaire": "Commentaires",
    "commentaire ": "Commentaires",
    "notes": "Commentaires",
    "fibre / backup": "Fibre / Backup",
    "fibre": "Fibre / Backup",
    "telephonie fixe/mob": "Téléphonie Fixe/Mob",
    "téléphonie fixe/mob": "Téléphonie Fixe/Mob",
    "téléphonie": "Téléphonie Fixe/Mob",
    "copieurs a3/a4": "Copieurs A3/A4",
    "copieurs": "Copieurs A3/A4",
    "alarme / video": "Alarme / Vidéo",
    "alarme / vidéo": "Alarme / Vidéo",
    "alarme": "Alarme / Vidéo",
}


# --- AUTHENTIFICATION ---
def verifier_connexion() -> None:
    if "authentifie" not in st.session_state:
        st.session_state.authentifie = False

    if st.session_state.authentifie:
        return

    st.title("🔒 Connexion au CRM")
    with st.form("login_crm"):
        user_saisi = st.text_input("Nom d'utilisateur")
        mdp_saisi = st.text_input("Mot de passe", type="password")
        valider = st.form_submit_button("Se connecter")

    if valider:
        if "auth" not in st.secrets:
            st.error("La section [auth] est manquante dans les Secrets Streamlit.")
            st.stop()

        if (
            user_saisi == st.secrets["auth"]["username"]
            and mdp_saisi == st.secrets["auth"]["password"]
        ):
            st.session_state.authentifie = True
            st.rerun()
        else:
            st.error("Identifiant ou mot de passe incorrect.")

    st.stop()


verifier_connexion()


# --- CONNEXION GOOGLE SHEETS ---
def get_spreadsheet_id() -> str:
    if "gsheets" in st.secrets and "spreadsheet_id" in st.secrets["gsheets"]:
        return str(st.secrets["gsheets"]["spreadsheet_id"]).strip()
    return SPREADSHEET_ID_DEFAUT


@st.cache_resource
def connecter_gsheet():
    if "gcp_service_account" not in st.secrets:
        return None, "Section [gcp_service_account] manquante dans les Secrets."
    try:
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_info(
            dict(st.secrets["gcp_service_account"]), scopes=scopes
        )
        client = gspread.authorize(creds)
        spreadsheet = client.open_by_key(get_spreadsheet_id())
        sheet = spreadsheet.sheet1
        return sheet, None
    except Exception as e:
        return None, str(e)


# --- FORMATAGE & SYNCHRONISATION ---
def formater_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df_clean = df.copy()
    for col in COLONNES_CRM:
        if col not in df_clean.columns:
            if col in ["Fibre / Backup", "Téléphonie Fixe/Mob", "Copieurs A3/A4", "Alarme / Vidéo"]:
                df_clean[col] = False
            elif col == "Statut":
                df_clean[col] = "📞 Relance Tél"
            elif col == "Date Relance":
                df_clean[col] = date.today()
            else:
                df_clean[col] = ""

    for col_sol in ["Fibre / Backup", "Téléphonie Fixe/Mob", "Copieurs A3/A4", "Alarme / Vidéo"]:
        df_clean[col_sol] = df_clean[col_sol].apply(
            lambda v: v.strip().lower() in ["true", "1", "oui", "yes", "x", "vrai"]
            if isinstance(v, str)
            else bool(v)
            if pd.notna(v)
            else False
        )

    df_clean["Statut"] = df_clean["Statut"].apply(
        lambda s: str(s).strip() if str(s).strip() in STATUTS_VALIDES else "📞 Relance Tél"
    )

    df_clean["Date Relance"] = pd.to_datetime(
        df_clean["Date Relance"], errors="coerce", dayfirst=True
    ).dt.date.fillna(date.today())

    for col_txt in ["Entreprise", "Contact", "Téléphone", "Ville", "Adresse", "Activité", "Commentaires"]:
        df_clean[col_txt] = df_clean[col_txt].fillna("").astype(str).str.strip()

    return df_clean[COLONNES_CRM].reset_index(drop=True)


def sauvegarder_donnees(df: pd.DataFrame) -> None:
    df_propre = formater_dataframe(df)
    st.session_state.crm_data = df_propre
    df_propre.to_csv(FICHIER_SECOURS, index=False, encoding="utf-8-sig")

    sheet, err = connecter_gsheet()
    if sheet is not None:
        try:
            df_export = df_propre.copy()
            df_export["Date Relance"] = df_export["Date Relance"].astype(str)
            valeurs = [df_export.columns.tolist()] + df_export.values.tolist()
            sheet.clear()
            sheet.update(values=valeurs, range_name="A1")
        except Exception as e:
            st.error(f"Erreur de synchronisation Google Sheets : {e}")
    elif err:
        st.warning(f"Sauvegarde locale effectuée (Google Sheets : {err})")


def charger_donnees_initiales() -> pd.DataFrame:
    sheet, _ = connecter_gsheet()
    if sheet is not None:
        try:
            records = sheet.get_all_records()
            if records:
                return formater_dataframe(pd.DataFrame(records))
        except Exception as e:
            st.warning(f"Lecture Google Sheets impossible ({e}), bascule sur le cache local.")

    if os.path.exists(FICHIER_SECOURS):
        try:
            return formater_dataframe(pd.read_csv(FICHIER_SECOURS))
        except Exception:
            pass

    return formater_dataframe(pd.DataFrame(columns=COLONNES_CRM))


def initialiser_etat() -> None:
    if "appels_passes" not in st.session_state:
        st.session_state.appels_passes = 0

    if "crm_data" not in st.session_state or not isinstance(st.session_state.crm_data, pd.DataFrame):
        st.session_state.crm_data = charger_donnees_initiales()
    else:
        st.session_state.crm_data = formater_dataframe(st.session_state.crm_data)


initialiser_etat()


def envoyer_vers_google_agenda(entreprise: str, statut: str, date_relance: date, commentaire: str) -> None:
    st.toast(
        f"📅 Relance prête pour Google Agenda : {entreprise} ({statut}) le {date_relance.strftime('%d/%m/%Y')}",
        icon="✅",
    )


def normaliser_dataframe_import(df_raw: pd.DataFrame) -> pd
