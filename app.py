import io
import pandas as pd
import streamlit as st
from datetime import date

COLONNES_CRM = [
    "Entreprise",
    "Contact",
    "Téléphone",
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
    "societe": "Entreprise",
    "société": "Entreprise",
    "raison sociale": "Entreprise",
    "nom entreprise": "Entreprise",
    "nom": "Entreprise",
    "contact": "Contact",
    "interlocuteur": "Contact",
    "dirigeant": "Contact",
    "responsable": "Contact",
    "telephone": "Téléphone",
    "téléphone": "Téléphone",
    "tel": "Téléphone",
    "tél": "Téléphone",
    "portable": "Téléphone",
    "mobile": "Téléphone",
    "statut": "Statut",
    "qualification": "Statut",
    "etat": "Statut",
    "état": "Statut",
    "date relance": "Date Relance",
    "date de relance": "Date Relance",
    "relance": "Date Relance",
    "prochaine relance": "Date Relance",
    "date": "Date Relance",
    "commentaires": "Commentaires",
    "commentaire": "Commentaires",
    "notes": "Commentaires",
    "note": "Commentaires",
    "remarques": "Commentaires",
    "fibre / backup": "Fibre / Backup",
    "fibre": "Fibre / Backup",
    "telephonie fixe/mob": "Téléphonie Fixe/Mob",
    "téléphonie fixe/mob": "Téléphonie Fixe/Mob",
    "telephonie": "Téléphonie Fixe/Mob",
    "téléphonie": "Téléphonie Fixe/Mob",
    "copieurs a3/a4": "Copieurs A3/A4",
    "copieurs": "Copieurs A3/A4",
    "alarme / video": "Alarme / Vidéo",
    "alarme / vidéo": "Alarme / Vidéo",
    "alarme": "Alarme / Vidéo",
}


def normaliser_dataframe_import(df_raw: pd.DataFrame) -> pd.DataFrame:
    df_clean = df_raw.copy()
    renommage = {}
    for col in df_clean.columns:
        cle = str(col).strip().lower()
        if cle in MAPPING_COLONNES:
            cible = MAPPING_COLONNES[cle]
            if cible not in df_clean.columns and cible not in renommage.values():
                renommage[col] = cible
    df_clean = df_clean.rename(columns=renommage)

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

    # Nettoyage des booléens (solutions)
    for col_sol in ["Fibre / Backup", "Téléphonie Fixe/Mob", "Copieurs A3/A4", "Alarme / Vidéo"]:
        df_clean[col_sol] = df_clean[col_sol].apply(
            lambda v: v.strip().lower() in ["true", "1", "oui", "yes", "x", "vrai"]
            if isinstance(v, str)
            else bool(v) if pd.notna(v) else False
        )

    # Nettoyage du statut
    df_clean["Statut"] = df_clean["Statut"].apply(
        lambda s: s if s in STATUTS_VALIDES else "📞 Relance Tél"
    )

    # Nettoyage de la date de relance
    dates_conv = pd.to_datetime(df_clean["Date Relance"], errors="coerce", dayfirst=True)
    df_clean["Date Relance"] = dates_conv.dt.date.fillna(date.today())

    # Nettoyage texte
    for col_txt in ["Entreprise", "Contact", "Téléphone", "Commentaires"]:
        df_clean[col_txt] = df_clean[col_txt].fillna("").astype(str).str.strip()

    # Garde uniquement les lignes ayant un nom d'entreprise
    df_clean = df_clean[df_clean["Entreprise"] != ""]
    return df_clean[COLONNES_CRM].reset_index(drop=True)


def generer_excel_bytes(df: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="CRM_Export")
    buffer.seek(0)
    return buffer.getvalue()


# --- BLOC UI : IMPORT & EXPORT DE SÉCURITÉ ---
with st.sidebar:
    st.divider()
    st.header("📂 Import & Sauvegarde")

    fichier_import = st.file_uploader(
        "Importer un fichier prospects (.xlsx / .csv)",
        type=["xlsx", "csv"],
    )
    mode_import = st.radio(
        "Mode d'import :",
        ["Ajouter aux données actuelles", "Remplacer les données actuelles"],
    )

    if fichier_import is not None:
        if st.button("📥 Lancer l'import", use_container_width=True):
            try:
                if fichier_import.name.lower().endswith(".csv"):
                    df_lu = pd.read_csv(fichier_import)
                else:
                    df_lu = pd.read_excel(fichier_import)

                df_importe = normaliser_dataframe_import(df_lu)

                if df_importe.empty:
                    st.warning("Aucune ligne valide (avec nom d'entreprise) trouvée dans le fichier.")
                else:
                    if mode_import == "Remplacer les données actuelles":
                        st.session_state.crm_data = df_importe
                    else:
                        st.session_state.crm_data = pd.concat(
                            [st.session_state.crm_data, df_importe],
                            ignore_index=True,
                        )
                    st.success(f"{len(df_importe)} ligne(s) importée(s) avec succès.")
                    st.rerun()
            except Exception as e:
                st.error(f"Erreur lors de l'import : {e}")

    st.markdown("**Sauvegarde de sécurité :**")
    df_sauvegarde = st.session_state.crm_data
    nom_base = f"crm_sauvegarde_{date.today().isoformat()}"

    st.download_button(
        label="⬇️ Télécharger sauvegarde Excel (.xlsx)",
        data=generer_excel_bytes(df_sauvegarde),
        file_name=f"{nom_base}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    st.download_button(
        label="⬇️ Télécharger sauvegarde CSV (.csv)",
        data=df_sauvegarde.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{nom_base}.csv",
        mime="text/csv",
        use_container_width=True,
    )
