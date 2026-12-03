import io
from datetime import date, timedelta
import pandas as pd
import streamlit as st

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="CRM Télécom & Bureautique",
    layout="wide",
    page_icon="📞",
)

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


# --- INITIALISATION SÉCURISÉE DU SESSION_STATE ---
def initialiser_etat() -> None:
    if "appels_passes" not in st.session_state:
        st.session_state.appels_passes = 0

    if "crm_data" not in st.session_state or not isinstance(st.session_state.crm_data, pd.DataFrame):
        st.session_state.crm_data = pd.DataFrame(
            [
                {
                    "Entreprise": "Garage Dupont",
                    "Contact": "M. Dupont",
                    "Téléphone": "06 12 34 56 78",
                    "Ville": "Tours (37)",
                    "Adresse": "12 avenue de la République",
                    "Activité": "Garage automobile",
                    "Statut": "📞 Relance Tél",
                    "Fibre / Backup": True,
                    "Téléphonie Fixe/Mob": True,
                    "Copieurs A3/A4": False,
                    "Alarme / Vidéo": False,
                    "Date Relance": date.today(),
                    "Commentaires": "Intéressé par fibre avec backup 4G.",
                },
                {
                    "Entreprise": "Cabinet Maître Martin",
                    "Contact": "Mme Martin",
                    "Téléphone": "02 47 00 00 00",
                    "Ville": "Tours (37)",
                    "Adresse": "5 rue Nationale",
                    "Activité": "Cabinet juridique",
                    "Statut": "🤝 OK - RDV Fixé",
                    "Fibre / Backup": False,
                    "Téléphonie Fixe/Mob": False,
                    "Copieurs A3/A4": True,
                    "Alarme / Vidéo": True,
                    "Date Relance": date.today() + timedelta(days=3),
                    "Commentaires": "Audit parc copieur A3 + vidéosurveillance.",
                },
                {
                    "Entreprise": "Boulangerie Le Pain Doré",
                    "Contact": "M. Bernard",
                    "Téléphone": "06 98 76 54 32",
                    "Ville": "Amboise (37)",
                    "Adresse": "8 place du Marché",
                    "Activité": "Boulangerie",
                    "Statut": "🔴 Perdu (Relance 2-3 ans)",
                    "Fibre / Backup": True,
                    "Téléphonie Fixe/Mob": False,
                    "Copieurs A3/A4": False,
                    "Alarme / Vidéo": True,
                    "Date Relance": date.today() + timedelta(days=730),
                    "Commentaires": "Engagé 24-36 mois chez un concurrent.",
                },
            ],
            columns=COLONNES_CRM,
        )

    # Garantie que toutes les colonnes attendues existent toujours
    for col in COLONNES_CRM:
        if col not in st.session_state.crm_data.columns:
            st.session_state.crm_data[col] = ""

    st.session_state.crm_data["Date Relance"] = pd.to_datetime(
        st.session_state.crm_data["Date Relance"], errors="coerce"
    ).dt.date.fillna(date.today())


initialiser_etat()


# --- FONCTIONS UTILITAIRES ---
def envoyer_vers_google_agenda(entreprise: str, statut: str, date_relance: date, commentaire: str) -> None:
    """Point d'entrée prêt pour l'API Google Calendar."""
    st.toast(
        f"📅 Relance prête pour Google Agenda : {entreprise} ({statut}) le {date_relance.strftime('%d/%m/%Y')}",
        icon="✅",
    )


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

    dates_conv = pd.to_datetime(df_clean["Date Relance"], errors="coerce", dayfirst=True)
    df_clean["Date Relance"] = dates_conv.dt.date.fillna(date.today())

    for col_txt in ["Entreprise", "Contact", "Téléphone", "Ville", "Adresse", "Activité", "Commentaires"]:
        df_clean[col_txt] = df_clean[col_txt].fillna("").astype(str).str.strip()

    df_clean = df_clean[df_clean["Entreprise"] != ""]
    return df_clean[COLONNES_CRM].reset_index(drop=True)


def generer_excel_bytes(df: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="CRM_Export")
    buffer.seek(0)
    return buffer.getvalue()


# --- BARRE LATÉRALE ---
with st.sidebar:
    st.markdown(f"**Connecté :** `{st.secrets['auth']['username']}`")
    if st.button("🚪 Se déconnecter", use_container_width=True):
        st.session_state.authentifie = False
        st.rerun()

    st.divider()
    st.header("➕ Nouveau Contact")
    with st.form("ajout_contact", clear_on_submit=True):
        nom_ent = st.text_input("Entreprise / Agence *")
        nom_ctc = st.text_input("Contact / Directeur")
        tel_ctc = st.text_input("Téléphone")
        ville_ctc = st.text_input("Ville / CP")
        adr_ctc = st.text_input("Adresse")
        act_ctc = st.text_input("Activité")

        statut_init = st.selectbox("Qualification", STATUTS_VALIDES)

        st.markdown("**Solutions (cases à cocher) :**")
        c1, c2 = st.columns(2)
        sol_fibre = c1.checkbox("Fibre / Backup")
        sol_tel = c2.checkbox("Tél Fixe/Mob")
        sol_copieur = c1.checkbox("Copieurs A3/A4")
        sol_alarme = c2.checkbox("Alarme / Vidéo")

        if "Perdu" in statut_init:
            delai_perdu = st.radio("Relance fin de contrat dans :", ["2 ans", "3 ans"], horizontal=True)
            jours = 730 if delai_perdu == "2 ans" else 1095
            date_rel = st.date_input("Date de relance", value=date.today() + timedelta(days=jours))
        else:
            date_rel = st.date_input("Date de relance / RDV", value=date.today() + timedelta(days=1))

        comm = st.text_area("Commentaires")
        sync_agenda = st.checkbox("Préparer relance Google Agenda", value=True)

        if st.form_submit_button("Enregistrer le contact", use_container_width=True):
            if nom_ent.strip():
                nouvelle_ligne = pd.DataFrame(
                    [
                        {
                            "Entreprise": nom_ent.strip(),
                            "Contact": nom_ctc.strip(),
                            "Téléphone": tel_ctc.strip(),
                            "Ville": ville_ctc.strip(),
                            "Adresse": adr_ctc.strip(),
                            "Activité": act_ctc.strip(),
                            "Statut": statut_init,
                            "Fibre / Backup": sol_fibre,
                            "Téléphonie Fixe/Mob": sol_tel,
                            "Copieurs A3/A4": sol_copieur,
                            "Alarme / Vidéo": sol_alarme,
                            "Date Relance": date_rel,
                            "Commentaires": comm.strip(),
                        }
                    ],
                    columns=COLONNES_CRM,
                )
                st.session_state.crm_data = pd.concat(
                    [st.session_state.crm_data, nouvelle_ligne],
                    ignore_index=True,
                )
                if sync_agenda:
                    envoyer_vers_google_agenda(nom_ent.strip(), statut_init, date_rel, comm.strip())
                st.rerun()
            else:
                st.error("Le nom de l'entreprise est obligatoire.")

    st.divider()
    st.header("📂 Import & Sauvegarde")

    fichier_import = st.file_uploader(
        "Importer un fichier (.xlsx / .csv)",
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
                    excel_file = pd.ExcelFile(fichier_import)
                    onglet_choisi = excel_file.sheet_names[0]
                    if "Nathan" in excel_file.sheet_names:
                        onglet_choisi = "Nathan"
                    df_lu = pd.read_excel(excel_file, sheet_name=onglet_choisi)

                df_importe = normaliser_dataframe_import(df_lu)
                if df_importe.empty:
                    st.warning("Aucune ligne valide trouvée dans le fichier.")
                else:
                    if mode_import == "Remplacer les données actuelles":
                        st.session_state.crm_data = df_importe
                    else:
                        st.session_state.crm_data = pd.concat(
                            [st.session_state.crm_data, df_importe],
                            ignore_index=True,
                        )
                    st.success(f"{len(df_importe)} ligne(s) importée(s).")
                    st.rerun()
            except Exception as e:
                st.error(f"Erreur lors de l'import : {e}")

    st.markdown("**Sauvegarde de sécurité :**")
    df_sauvegarde = st.session_state["crm_data"]
    nom_base = f"crm_sauvegarde_{date.today().isoformat()}"

    st.download_button(
        label="⬇️ Télécharger Excel (.xlsx)",
        data=generer_excel_bytes(df_sauvegarde),
        file_name=f"{nom_base}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    st.download_button(
        label="⬇️ Télécharger CSV (.csv)",
        data=df_sauvegarde.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{nom_base}.csv",
        mime="text/csv",
        use_container_width=True,
    )


# --- EN-TÊTE & COCKPIT SESSION PHONING ---
st.title("📊 CRM Commercial & Session Phoning")

with st.container(border=True):
    st.subheader("🎧 Cockpit Session Phoning")
    col_sess, col_prog, col_btn = st.columns([2, 3, 1.5])

    with col_sess:
        type_session = st.radio(
            "Durée de la session :",
            ["Demi-journée (Objectif : 50)", "Journée complète (Objectif : 100)"],
            horizontal=True,
        )
        objectif = 50 if "Demi-journée" in type_session else 100

    with col_prog:
        appels = st.session_state.appels_passes
        progression = min(appels / objectif, 1.0)
        restants = max(objectif - appels, 0)
        st.metric(
            label="Appels passés / Objectif",
            value=f"{appels} / {objectif}",
            delta=f"{restants} restants" if appels < objectif else "Objectif atteint !",
        )
        st.progress(progression)

    with col_btn:
        st.write("")
        if st.button("📞 +1 Appel passé", type="primary", use_container_width=True):
            st.session_state.appels_passes += 1
            st.rerun()
        if st.button("🔄 Réinitialiser", use_container_width=True):
            st.session_state.appels_passes = 0
            st.rerun()

st.divider()


# --- FILTRES ---
col_f1, col_f2 = st.columns([2.5, 1.5])
with col_f1:
    filtre_statut = st.multiselect(
        "Filtrer par statut :",
        options=STATUTS_VALIDES,
        default=[
            "📞 Relance Tél",
            "📧 À mailer",
            "📅 OK - Mail + Relance RDV",
            "🤝 OK - RDV Fixé",
        ],
    )
with col_f2:
    filtre_auj = st.checkbox("Relances d'aujourd'hui ou en retard uniquement")

df_affiche = st.session_state["crm_data"].copy()
if filtre_statut:
    df_affiche = df_affiche[df_affiche["Statut"].isin(filtre_statut)]
if filtre_auj:
    df_affiche = df_affiche[df_affiche["Date Relance"] <= date.today()]


# --- TABLEAU INTERACTIF PRINCIPAL ---
st.subheader("📋 Portefeuille Clients & Prospects")
st.caption("Modifiez directement les cases à cocher, les statuts, les dates ou les commentaires.")

df_edite = st.data_editor(
    df_affiche,
    use_container_width=True,
    hide_index=True,
    num_rows="dynamic",
    column_config={
        "Entreprise": st.column_config.TextColumn("Entreprise", required=True),
        "Contact": st.column_config.TextColumn("Contact"),
        "Téléphone": st.column_config.TextColumn("Téléphone"),
        "Ville": st.column_config.TextColumn("Ville / CP"),
        "Adresse": st.column_config.TextColumn("Adresse"),
        "Activité": st.column_config.TextColumn("Activité"),
        "Statut": st.column_config.SelectboxColumn(
            "Qualification",
            options=STATUTS_VALIDES,
            required=True,
        ),
        "Fibre / Backup": st.column_config.CheckboxColumn("🌐 Fibre/Backup", default=False),
        "Téléphonie Fixe/Mob": st.column_config.CheckboxColumn("📱 Tél Fixe/Mob", default=False),
        "Copieurs A3/A4": st.column_config.CheckboxColumn("🖨️ Copieurs A3/A4", default=False),
        "Alarme / Vidéo": st.column_config.CheckboxColumn("📹 Alarme/Vidéo", default=False),
        "Date Relance": st.column_config.DateColumn("📅 Date Relance / RDV", format="DD/MM/YYYY"),
        "Commentaires": st.column_config.TextColumn("📝 Commentaires", width="large"),
    },
)

if st.button("💾 Enregistrer les modifications du tableau", type="primary"):
    if not filtre_statut and not filtre_auj:
        st.session_state.crm_data = df_edite[COLONNES_CRM].reset_index(drop=True)
    else:
        for idx, row in df_edite.iterrows():
            if idx in st.session_state.crm_data.index:
                for col in COLONNES_CRM:
                    st.session_state.crm_data.at[idx, col] = row[col]
    st.success("Modifications enregistrées dans la session.")
    st.toast("Pensez à télécharger une sauvegarde Excel ou à connecter Google Sheets/Agenda.", icon="💾")
