import io
from datetime import date
import pandas as pd

COLONNES_CRM = [
    "Entreprise",
    "Contact",
    "Téléphone",
    "Ville",
    "Adresse",
    "Activité",
    "Statut",
    "Commentaires",
    "1er contact de contat",
    "Action Réalisée",
    "Effectif",
    "Fibre / Backup",
    "Téléphonie Fixe/Mob",
    "Copieurs A3/A4",
    "Alarme / Vidéo",
    "Date Relance",
]

COLONNES_SOLUTIONS = [
    "Fibre / Backup",
    "Téléphonie Fixe/Mob",
    "Copieurs A3/A4",
    "Alarme / Vidéo",
]

COLONNES_TEXTE = [
    "Entreprise",
    "Contact",
    "Téléphone",
    "Ville",
    "Adresse",
    "Activité",
    "Commentaires",
    "1er contact de contat",
    "Action Réalisée",
    "Effectif",
]

STATUTS_VALIDES = [
    "📞 Relance Tél",
    "📧 À mailer",
    "📅 OK - Mail + Relance RDV",
    "🤝 OK - RDV Fixé ou à Fixer",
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
    "activite": "Activité",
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
    "1er contact de contat": "1er contact de contat",
    "1er contact": "1er contact de contat",
    "action réalisée": "Action Réalisée",
    "action realisee": "Action Réalisée",
    "action réalisé": "Action Réalisée",
    "effectif": "Effectif",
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


def _vers_booleen(valeur) -> bool:
    if isinstance(valeur, str):
        return valeur.strip().lower() in ["true", "1", "oui", "yes", "x", "vrai"]
    if pd.isna(valeur):
        return False
    return bool(valeur)


def _vers_statut(valeur) -> str:
    texte = str(valeur or "").strip()
    return texte if texte in STATUTS_VALIDES else "📞 Relance Tél"


def _vers_date(valeur) -> date:
    if isinstance(valeur, date):
        return valeur
    convertie = pd.to_datetime(valeur, errors="coerce", dayfirst=True)
    if pd.isna(convertie):
        return date.today()
    return convertie.date()


def appliquer_mapping_colonnes(df: pd.DataFrame) -> pd.DataFrame:
    df_clean = df.copy()
    renommage = {}
    for col in df_clean.columns:
        cle = str(col).strip().lower()
        if cle in MAPPING_COLONNES:
            cible = MAPPING_COLONNES[cle]
            if cible not in df_clean.columns and cible not in renommage.values():
                renommage[col] = cible
    return df_clean.rename(columns=renommage)


def formater_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df_clean = df.copy()
    for col in COLONNES_CRM:
        if col not in df_clean.columns:
            if col in COLONNES_SOLUTIONS:
                df_clean[col] = False
            elif col == "Statut":
                df_clean[col] = "📞 Relance Tél"
            elif col == "Date Relance":
                df_clean[col] = date.today()
            else:
                df_clean[col] = ""

    for col_sol in COLONNES_SOLUTIONS:
        df_clean[col_sol] = df_clean[col_sol].apply(_vers_booleen)

    df_clean["Statut"] = df_clean["Statut"].apply(_vers_statut)
    df_clean["Date Relance"] = df_clean["Date Relance"].apply(_vers_date)

    for col_txt in COLONNES_TEXTE:
        df_clean[col_txt] = df_clean[col_txt].fillna("").astype(str).str.strip()

    return df_clean[COLONNES_CRM].reset_index(drop=True)


def construire_ligne_contact(
    entreprise: str,
    contact: str,
    telephone: str,
    ville: str,
    adresse: str,
    activite: str,
    statut: str,
    fibre: bool,
    tel_fixe_mob: bool,
    copieurs: bool,
    alarme_video: bool,
    date_relance: date,
    commentaires: str,
    resultat_net: str = "",
    effectif: str = "",
    premier_contact: str = "",
    action_realisee: str = "",
) -> pd.DataFrame:
    notes = commentaires.strip()
    if resultat_net.strip():
        notes = f"{notes}\nRésultat net : {resultat_net.strip()}".strip()

    return formater_dataframe(
        pd.DataFrame(
            [
                {
                    "Entreprise": entreprise.strip(),
                    "Contact": contact.strip(),
                    "Téléphone": telephone.strip(),
                    "Ville": ville.strip(),
                    "Adresse": adresse.strip(),
                    "Activité": activite.strip(),
                    "Statut": statut,
                    "Fibre / Backup": fibre,
                    "Téléphonie Fixe/Mob": tel_fixe_mob,
                    "Copieurs A3/A4": copieurs,
                    "Alarme / Vidéo": alarme_video,
                    "Date Relance": date_relance,
                    "Commentaires": notes,
                    "1er contact de contat": premier_contact.strip() or date.today().isoformat(),
                    "Action Réalisée": action_realisee.strip(),
                    "Effectif": effectif.strip(),
                }
            ]
        )
    )


def normaliser_dataframe_import(df_raw: pd.DataFrame) -> pd.DataFrame:
    df_clean = appliquer_mapping_colonnes(df_raw)
    df_clean = formater_dataframe(df_clean)
    df_clean = df_clean[df_clean["Entreprise"] != ""]
    return df_clean.reset_index(drop=True)


def generer_excel_bytes(df: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="CRM_Export")
    buffer.seek(0)
    return buffer.getvalue()
