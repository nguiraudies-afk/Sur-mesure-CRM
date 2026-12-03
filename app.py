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
    "Résultat net",
    "Effectif",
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
    "résultat net": "Résultat net",
    "resultat net": "Résultat net",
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
        return None, None, "Section [gcp_service_account] manquante dans les Secrets."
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
        return spreadsheet, sheet, None
    except Exception as e:
        return None, None, str(e)


def detecter_statut_par_couleur(color_dict: dict | None, texte_statut: str = "") -> str:
    txt = str(texte_statut or "").strip().lower()
    if any(k in txt for k in ["rdv", "chaud", "vert"]):
        return "🤝 OK - RDV Fixé"
    if any(k in txt for k in ["mail", "bleu"]):
        return "📧 À mailer"
    if any(k in txt for k in ["perdu", "froid", "2 ans", "2ans", "rouge"]):
        return "🔴 Perdu (Relance 2-3 ans)"
    if any(k in txt for k in ["relance", "jaune", "tél", "tel"]):
        return "📞 Relance Tél"

    if not color_dict:
        return "📞 Relance Tél"

    r = float(color_dict.get("red", 0.0) or 0.0)
    g = float(color_dict.get("green", 0.0) or 0.0)
    b = float(color_dict.get("blue", 0.0) or 0.0)

    # Ignore blanc / gris très clair / quasi noir
    if r > 0.92 and g > 0.92 and b > 0.92:
        return "📞 Relance Tél"

    # Rouge : forte composante rouge, faible vert et bleu
    if r > 0.65 and g < 0.45 and b < 0.45:
        return "🔴 Perdu (Relance 2-3 ans)"

    # Vert : forte composante verte
    if g > 0.55 and g > r * 1.15 and g > b * 1.15:
        return "🤝 OK - RDV Fixé"

    # Bleu : forte composante bleue
    if b > 0.55 and b > r * 1.15:
        return "📧 À mailer"

    # Jaune : rouge et vert élevés, bleu faible
    if r > 0.65 and g > 0.65 and b < 0.55:
        return "📞 Relance Tél"

    return "📞 Relance Tél"


def lire_feuille_avec_couleurs(spreadsheet, sheet) -> pd.DataFrame:
    meta = spreadsheet.fetch_sheet_metadata({"includeGridData": True})
    sheets_data = meta.get("sheets", [])
    grid_sheet = None
    for s in sheets_data:
        if s.get("properties", {}).get("sheetId") == sheet.id:
            grid_sheet = s
            break
    if grid_sheet is None and sheets_data:
        grid_sheet = sheets_data[0]

    row_data = grid_sheet.get("data", [{}])[0].get("rowData", [])
    if not row_data or len(row_data) < 2:
        return pd.DataFrame(columns=COLONNES_CRM)

    header_cells = row_data[0].get("values", [])
    headers = [str(c.get("formattedValue", "") or "").strip() for c in header_cells]

    idx_situation = None
    for i, h in enumerate(headers):
        if h.strip().lower() in ["situation", "statut", "qualification"]:
            idx_situation = i
            break

    lignes = []
    for r_idx in range(1, len(row_data)):
        cells = row_data[r_idx].get("values", [])
        if not cells:
            continue

        row_dict = {}
        couleur_situation = None
        texte_situation = ""

        for c_idx, h in enumerate(headers):
            if not h:
                continue
            cell = cells[c_idx] if c_idx < len(cells) else {}
            val = str(cell.get("formattedValue", "") or "").strip()
            row_dict[h] = val

            if c_idx == idx_situation:
                texte_situation = val
                eff_fmt = cell.get("effectiveFormat", {}) or {}
                bg = eff_fmt.get("backgroundColor") or eff_fmt.get("backgroundColorStyle", {}).get("rgbColor")
                couleur_situation = bg

        if any(str(v).strip() for v in row_dict.values()):
            row_dict["_statut_couleur"] = detecter_statut_par_couleur(
                couleur_situation, texte_situation
            )
            lignes.append(row_dict)

    if not lignes:
        return pd.DataFrame(columns=COLONNES_CRM)

    df_raw = pd.DataFrame(lignes)
    renommage = {}
    for col in df_raw.columns:
        if col == "_statut_couleur":
            continue
        cle = str(col).strip().lower()
        if cle in MAPPING_COLONNES:
            cible = MAPPING_COLONNES[cle]
            if cible not in df_raw.columns and cible not in renommage.values():
                renommage[col] = cible

    df_mapped = df_raw.rename(columns=renommage)
    if "_statut_couleur" in df_mapped.columns:
        df_mapped["Statut"] = df_mapped["_statut_couleur"]

    df_clean = formater_dataframe(df_mapped)
    df_clean = df_clean[df_clean["Entreprise"] != ""]
    return df_clean.reset_index(drop=True)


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

    for col_txt in [
        "Entreprise",
        "Contact",
        "Téléphone",
        "Ville",
        "Adresse",
        "Activité",
        "Commentaires",
        "Résultat net",
        "Effectif",
    ]:
        df_clean[col_txt] = df_clean[col_txt].fillna("").astype(str).str.strip()

    return df_clean[COLONNES_CRM].reset_index(drop=True)


def sauvegarder_donnees(df: pd.DataFrame) -> None:
    df_propre = formater_dataframe(df)
    st.session_state.crm_data = df_propre
    df_propre.to_csv(FICHIER_SECOURS, index=False, encoding="utf-8-sig")

    _, sheet, err = connecter_gsheet()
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
    spreadsheet, sheet, _ = connecter_gsheet()
    if spreadsheet is not None and sheet is not None:
        try:
            df_gs = lire_feuille_avec_couleurs(spreadsheet, sheet)
            if not df_gs.empty:
                return df_gs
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
    df_clean = formater_dataframe(df_clean)
    df_clean = df_clean[df_clean["Entreprise"] != ""]
    return df_clean.reset_index(drop=True)


def generer_excel_bytes(df: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="CRM_Export")
    buffer.seek(0)
    return buffer.getvalue()


# --- BARRE LATÉRALE ---
with st.sidebar:
    st.markdown(f"**Connecté :** `{st.secrets['auth']['username']}`")
    _, sheet_actif, err_gs = connecter_gsheet()
    if sheet_actif is not None:
        st.success("🟢 Connecté à Google Sheets")
    else:
        st.warning("🟠 Mode hors-ligne")
        if err_gs:
            st.caption(err_gs)

    if st.button("🔄 Actualiser depuis Google Sheets", use_container_width=True):
        connecter_gsheet.clear()
        st.session_state.crm_data = charger_donnees_initiales()
        st.rerun()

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
        res_net = st.text_input("Résultat net")
        eff_ctc = st.text_input("Effectif")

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
                            "Résultat net": res_net.strip(),
                            "Effectif": eff_ctc.strip(),
                        }
                    ],
                    columns=COLONNES_CRM,
                )
                df_maj = pd.concat([st.session_state.crm_data, nouvelle_ligne], ignore_index=True)
                sauvegarder_donnees(df_maj)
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
                    onglet_choisi = "Nathan" if "Nathan" in excel_file.sheet_names else excel_file.sheet_names[0]
                    df_lu = pd.read_excel(excel_file, sheet_name=onglet_choisi)

                df_importe = normaliser_dataframe_import(df_lu)
                if df_importe.empty:
                    st.warning("Aucune ligne valide trouvée dans le fichier.")
                else:
                    if mode_import == "Remplacer les données actuelles":
                        sauvegarder_donnees(df_importe)
                    else:
                        sauvegarder_donnees(pd.concat([st.session_state.crm_data, df_importe], ignore_index=True))
                    st.success(f"{len(df_importe)} ligne(s) importée(s) et synchronisée(s).")
                    st.rerun()
            except Exception as e:
                st.error(f"Erreur lors de l'import : {e}")

    st.markdown("**Sauvegarde externe manuelle :**")
    df_sauvegarde = st.session_state.crm_data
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


# --- EN-TÊTE & COMPTEUR CLIENTS / PROSPECTS ---
st.title("📊 CRM Commercial & Session Phoning")

df_total = st.session_state.crm_data
nb_total = len(df_total)
nb_rdv_fixes = int((df_total["Statut"] == "🤝 OK - RDV Fixé").sum()) if nb_total > 0 else 0
nb_relances_tel = int((df_total["Statut"] == "📞 Relance Tél").sum()) if nb_total > 0 else 0
nb_relances_auj = int((df_total["Date Relance"] <= date.today()).sum()) if nb_total > 0 else 0

m1, m2, m3, m4 = st.columns(4)
m1.metric("👥 Clients / Prospects enregistrés", nb_total)
m2.metric("🤝 RDV Fixés (Vert)", nb_rdv_fixes)
m3.metric("📞 Relances Tél (Jaune)", nb_relances_tel)
m4.metric("⏰ Relances aujourd'hui / retard", nb_relances_auj)


# --- COCKPIT SESSION PHONING ---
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
        default=STATUTS_VALIDES,
    )
with col_f2:
    filtre_auj = st.checkbox("Relances d'aujourd'hui ou en retard uniquement")

df_affiche = df_total.copy()
if filtre_statut and nb_total > 0:
    df_affiche = df_affiche[df_affiche["Statut"].isin(filtre_statut)]
if filtre_auj and nb_total > 0:
    df_affiche = df_affiche[df_affiche["Date Relance"] <= date.today()]


# --- TABLEAU INTERACTIF PRINCIPAL ---
st.subheader(f"📋 Portefeuille ({len(df_affiche)} affiché(s) / {nb_total} enregistré(s))")
st.caption("Modifiez directement les cases à cocher, les statuts, les dates ou les commentaires.")

df_edite = st.data_editor(
    df_affiche,
    use_container_width=True,
    hide_index=True,
    num_rows="dynamic",
    key="editeur_crm",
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
        "Résultat net": st.column_config.TextColumn("Résultat net"),
        "Effectif": st.column_config.TextColumn("Effectif"),
    },
)

if st.button("💾 Enregistrer et synchroniser avec Google Sheets", type="primary"):
    if not filtre_statut and not filtre_auj:
        sauvegarder_donnees(df_edite)
    else:
        df_mis_a_jour = st.session_state.crm_data.copy()
        for idx, row in df_edite.iterrows():
            if idx in df_mis_a_jour.index:
                for col in COLONNES_CRM:
                    df_mis_a_jour.at[idx, col] = row[col]
        sauvegarder_donnees(df_mis_a_jour)
    st.success(f"Sauvegarde Google Sheets réussie ({len(st.session_state.crm_data)} fiche(s) enregistrée(s)).")
    st.rerun()
