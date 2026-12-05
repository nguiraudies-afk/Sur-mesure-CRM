import io
import json
import os
from datetime import date, timedelta
import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
import pandas as pd
import streamlit as st

from design_crm import (
    afficher_barre_navigation_design,
    afficher_cartes_clientlink,
    afficher_cockpit_phoning_page,
    afficher_en_tete_design,
    appliquer_theme_design,
)
from donnees_crm import (
    COLONNES_CRM,
    STATUTS_VALIDES,
    appliquer_mapping_colonnes,
    construire_ligne_contact,
    formater_dataframe,
    generer_excel_bytes,
    normaliser_dataframe_import,
)

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="ClientLink • CRM Commercial & Phoning",
    layout="wide",
    page_icon="📞",
)

FICHIER_SECOURS = "crm_sauvegarde_secours.csv"
SPREADSHEET_ID_DEFAUT = "1WpeZOaw5UvUfEwJaZ_RpNoIYNYryhtGI_9zjSsFOlWg"
STATUT_RDV = "🤝 OK - RDV Fixé ou à Fixer"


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
            user_saisi == st.secrets["auth"].get("username", "")
            and mdp_saisi == st.secrets["auth"].get("password", "")
        ):
            st.session_state.authentifie = True
            st.rerun()
        else:
            st.error("Identifiant ou mot de passe incorrect.")

    st.stop()


verifier_connexion()
appliquer_theme_design(st.session_state.get("masquer_sidebar", False))


# --- CONNEXION GOOGLE SHEETS & GOOGLE DRIVE ---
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


def sauvegarder_excel_sur_drive(df: pd.DataFrame) -> tuple[bool, str]:
    if "gcp_service_account" not in st.secrets:
        return False, "Section [gcp_service_account] manquante."
    if "gdrive" not in st.secrets or not str(st.secrets["gdrive"].get("folder_id", "")).strip():
        return False, "Section [gdrive] / folder_id non configurée dans les Secrets."

    try:
        scopes = ["https://www.googleapis.com/auth/drive"]
        creds = Credentials.from_service_account_info(
            dict(st.secrets["gcp_service_account"]), scopes=scopes
        )
        service = build("drive", "v3", credentials=creds)
        contenu = generer_excel_bytes(df)
        media = MediaIoBaseUpload(
            io.BytesIO(contenu),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            resumable=False,
        )
        metadata = {
            "name": f"CRM_Sauvegarde_{date.today().isoformat()}.xlsx",
            "parents": [str(st.secrets["gdrive"]["folder_id"]).strip()],
        }
        service.files().create(body=metadata, media_body=media, fields="id").execute()
        return True, "Sauvegarde envoyée sur Google Drive."
    except Exception as e:
        return False, str(e)


def detecter_statut_par_couleur(color_dict: dict | None, texte_statut: str = "") -> str:
    txt = str(texte_statut or "").strip().lower()
    if any(k in txt for k in ["rdv", "chaud", "vert"]):
        return STATUT_RDV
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

    if r > 0.92 and g > 0.92 and b > 0.92:
        return "📞 Relance Tél"
    if r > 0.65 and g < 0.45 and b < 0.45:
        return "🔴 Perdu (Relance 2-3 ans)"
    if g > 0.55 and g > r * 1.15 and g > b * 1.15:
        return STATUT_RDV
    if b > 0.55 and b > r * 1.15:
        return "📧 À mailer"
    if r > 0.65 and g > 0.65 and b < 0.55:
        return "📞 Relance Tél"

    return "📞 Relance Tél"


@st.cache_data(ttl=120, show_spinner="Synchronisation avec Google Sheets...")
def _charger_gsheet_cache(spreadsheet_id: str, service_account_json: str) -> pd.DataFrame:
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_info(
        json.loads(service_account_json), scopes=scopes
    )
    client = gspread.authorize(creds)
    spreadsheet = client.open_by_key(spreadsheet_id)
    sheet = spreadsheet.sheet1

    meta = spreadsheet.fetch_sheet_metadata({"includeGridData": True})
    sheets_data = meta.get("sheets", [])
    grid_sheet = next(
        (s for s in sheets_data if s.get("properties", {}).get("sheetId") == sheet.id),
        sheets_data[0] if sheets_data else None,
    )
    if not grid_sheet:
        return pd.DataFrame(columns=COLONNES_CRM)

    row_data = grid_sheet.get("data", [{}])[0].get("rowData", [])
    if not row_data or len(row_data) < 2:
        return pd.DataFrame(columns=COLONNES_CRM)

    headers = [
        str(c.get("formattedValue", "") or "").strip()
        for c in row_data[0].get("values", [])
    ]
    idx_situation = next(
        (
            i
            for i, h in enumerate(headers)
            if h.strip().lower() in ["situation", "statut", "qualification"]
        ),
        None,
    )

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
                couleur_situation = eff_fmt.get("backgroundColor") or eff_fmt.get(
                    "backgroundColorStyle", {}
                ).get("rgbColor")

        if any(str(v).strip() for v in row_dict.values()):
            if texte_situation:
                row_dict["_statut_resolve"] = detecter_statut_par_couleur(
                    couleur_situation, texte_situation
                )
            elif couleur_situation:
                row_dict["_statut_resolve"] = detecter_statut_par_couleur(
                    couleur_situation, ""
                )
            lignes.append(row_dict)

    if not lignes:
        return pd.DataFrame(columns=COLONNES_CRM)

    df_mapped = appliquer_mapping_colonnes(pd.DataFrame(lignes))
    if "_statut_resolve" in df_mapped.columns:
        df_mapped["Statut"] = df_mapped["_statut_resolve"].fillna(
            df_mapped.get("Statut", "📞 Relance Tél")
        )

    df_clean = formater_dataframe(df_mapped)
    return df_clean[df_clean["Entreprise"] != ""].reset_index(drop=True)


# --- PERSISTANCE & ÉTAT ---
def sauvegarder_donnees(df: pd.DataFrame, sync_drive: bool = False) -> None:
    df_propre = formater_dataframe(df)
    st.session_state.crm_data = df_propre
    df_propre.to_csv(FICHIER_SECOURS, index=False, encoding="utf-8-sig")
    _charger_gsheet_cache.clear()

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

    if sync_drive:
        ok_drive, msg_drive = sauvegarder_excel_sur_drive(df_propre)
        if ok_drive:
            st.toast(f"☁️ {msg_drive}", icon="✅")
        else:
            st.toast(f"☁️ Drive : {msg_drive}", icon="⚠️")


def charger_donnees_depuis_gsheet() -> tuple[pd.DataFrame, str | None]:
    if "gcp_service_account" not in st.secrets:
        return pd.DataFrame(columns=COLONNES_CRM), "Section [gcp_service_account] manquante."
    try:
        sa_json = json.dumps(dict(st.secrets["gcp_service_account"]))
        df_gs = _charger_gsheet_cache(get_spreadsheet_id(), sa_json)
        if not df_gs.empty:
            df_gs.to_csv(FICHIER_SECOURS, index=False, encoding="utf-8-sig")
        return df_gs, None
    except Exception as e:
        return pd.DataFrame(columns=COLONNES_CRM), str(e)


def charger_donnees_locales_rapides() -> pd.DataFrame:
    if os.path.exists(FICHIER_SECOURS):
        try:
            return formater_dataframe(pd.read_csv(FICHIER_SECOURS))
        except Exception:
            pass
    return formater_dataframe(pd.DataFrame(columns=COLONNES_CRM))


def initialiser_etat() -> None:
    if "page_active" not in st.session_state:
        st.session_state.page_active = "crm"
    if "gsheet_etat" not in st.session_state:
        st.session_state.gsheet_etat = "Non synchronisé au démarrage (cliquez sur Actualiser)"
    if "crm_data" not in st.session_state or not isinstance(
        st.session_state.crm_data, pd.DataFrame
    ):
        st.session_state.crm_data = charger_donnees_locales_rapides()
    else:
        st.session_state.crm_data = formater_dataframe(st.session_state.crm_data)


initialiser_etat()


def envoyer_vers_google_agenda(entreprise: str, statut: str, date_relance: date) -> None:
    st.toast(
        f"📅 Relance prête pour Google Agenda : {entreprise} ({statut}) le {date_relance.strftime('%d/%m/%Y')}",
        icon="✅",
    )


def _lire_fichier_upload(fichier) -> pd.DataFrame:
    if fichier.name.lower().endswith(".csv"):
        return pd.read_csv(fichier)
    excel_file = pd.ExcelFile(fichier)
    onglet = "Nathan" if "Nathan" in excel_file.sheet_names else excel_file.sheet_names[0]
    return pd.read_excel(excel_file, sheet_name=onglet)


# --- BARRE LATÉRALE ---
with st.sidebar:
    nom_utilisateur = st.secrets.get("auth", {}).get("username", "Utilisateur")
    st.markdown(f"**Connecté :** `{nom_utilisateur}`")
    st.caption(f"Google Sheets : {st.session_state.gsheet_etat}")

    if st.button("🔄 Actualiser depuis Google Sheets", use_container_width=True):
        _charger_gsheet_cache.clear()
        connecter_gsheet.clear()
        df_charge, err_gs = charger_donnees_depuis_gsheet()
        if err_gs is None:
            st.session_state.crm_data = df_charge
            st.session_state.gsheet_etat = f"🟢 Synchronisé ({len(df_charge)} ligne(s))"
            st.rerun()
        else:
            st.session_state.gsheet_etat = f"🔴 Erreur : {err_gs}"
            st.error(f"Échec lecture Google Sheets : {err_gs}")

    if st.button("☁️ Envoyer sauvegarde sur Drive", use_container_width=True):
        ok_d, msg_d = sauvegarder_excel_sur_drive(st.session_state.crm_data)
        if ok_d:
            st.success(msg_d)
        else:
            st.warning(msg_d)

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
        eff_ctc = st.text_input("Effectif")
        action_init = st.text_input("Action réalisée")

        statut_init = st.selectbox("Qualification", STATUTS_VALIDES)

        st.markdown("**Solutions (cases à cocher) :**")
        c1, c2 = st.columns(2)
        sol_fibre = c1.checkbox("Fibre / Backup")
        sol_tel = c2.checkbox("Tél Fixe/Mob")
        sol_copieur = c1.checkbox("Copieurs A3/A4")
        sol_alarme = c2.checkbox("Alarme / Vidéo")

        if "Perdu" in statut_init:
            delai_perdu = st.radio(
                "Relance fin de contrat dans :", ["2 ans", "3 ans"], horizontal=True
            )
            jours = 730 if delai_perdu == "2 ans" else 1095
            date_rel = st.date_input(
                "Date de relance", value=date.today() + timedelta(days=jours)
            )
        else:
            date_rel = st.date_input(
                "Date de relance / RDV", value=date.today() + timedelta(days=1)
            )

        comm = st.text_area("Commentaires")
        sync_agenda = st.checkbox("Préparer relance Google Agenda", value=True)

        if st.form_submit_button("Enregistrer le contact", use_container_width=True):
            if nom_ent.strip():
                nouvelle_ligne = construire_ligne_contact(
                    entreprise=nom_ent,
                    contact=nom_ctc,
                    telephone=tel_ctc,
                    ville=ville_ctc,
                    adresse=adr_ctc,
                    activite=act_ctc,
                    statut=statut_init,
                    fibre=sol_fibre,
                    tel_fixe_mob=sol_tel,
                    copieurs=sol_copieur,
                    alarme_video=sol_alarme,
                    date_relance=date_rel,
                    commentaires=comm,
                    effectif=eff_ctc,
                    premier_contact=date.today().isoformat(),
                    action_realisee=action_init,
                )
                sauvegarder_donnees(
                    pd.concat([st.session_state.crm_data, nouvelle_ligne], ignore_index=True)
                )
                if sync_agenda:
                    envoyer_vers_google_agenda(nom_ent.strip(), statut_init, date_rel)
                st.rerun()
            else:
                st.error("Le nom de l'entreprise est obligatoire.")

    st.divider()
    st.header("📂 Import & Export")

    fichier_import = st.file_uploader(
        "Importer un fichier (.xlsx / .csv)", type=["xlsx", "csv"]
    )
    mode_import = st.radio(
        "Mode d'import :",
        ["Ajouter aux données actuelles", "Remplacer les données actuelles"],
    )

    if fichier_import is not None and st.button("📥 Lancer l'import", use_container_width=True):
        try:
            df_importe = normaliser_dataframe_import(_lire_fichier_upload(fichier_import))
            if df_importe.empty:
                st.warning("Aucune ligne valide trouvée dans le fichier.")
            else:
                df_final = (
                    df_importe
                    if mode_import == "Remplacer les données actuelles"
                    else pd.concat([st.session_state.crm_data, df_importe], ignore_index=True)
                )
                sauvegarder_donnees(df_final)
                st.success(f"{len(df_importe)} ligne(s) importée(s) et synchronisée(s).")
                st.rerun()
        except Exception as e:
            st.error(f"Erreur lors de l'import : {e}")

    with st.expander("📤 Export manuel (.xlsx / .csv)"):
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


# --- NAVIGATION PRINCIPALE ---
page_active = afficher_barre_navigation_design(st.session_state.page_active)
df_total = st.session_state.crm_data

if page_active == "cockpit":
    afficher_cockpit_phoning_page(df_total)
else:
    afficher_en_tete_design()

    nb_total = len(df_total)
    nb_rdv_fixes = int((df_total["Statut"] == STATUT_RDV).sum()) if nb_total > 0 else 0
    nb_relances_tel = (
        int((df_total["Statut"] == "📞 Relance Tél").sum()) if nb_total > 0 else 0
    )
    nb_relances_auj = (
        int((df_total["Date Relance"] <= date.today()).sum()) if nb_total > 0 else 0
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("👥 Clients / Prospects enregistrés", nb_total)
    m2.metric("🤝 RDV Fixés ou à Fixer (Vert)", nb_rdv_fixes)
    m3.metric("📞 Relances Tél (Jaune)", nb_relances_tel)
    m4.metric("⏰ Relances aujourd'hui / retard", nb_relances_auj)

    st.divider()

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

    type_affichage = st.radio(
        "Mode d'affichage :",
        ["🃏 Cartes ClientLink", "📋 Tableau"],
        horizontal=True,
    )

    if type_affichage == "🃏 Cartes ClientLink":
        afficher_cartes_clientlink(df_affiche, df_total, STATUTS_VALIDES, sauvegarder_donnees)
    else:
        st.subheader(
            f"📋 Portefeuille ({len(df_affiche)} affiché(s) / {nb_total} enregistré(s))"
        )
        st.caption(
            "Modifiez directement les cases à cocher, les statuts, les dates ou les commentaires."
        )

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
                "Fibre / Backup": st.column_config.CheckboxColumn(
                    "🌐 Fibre/Backup", default=False
                ),
                "Téléphonie Fixe/Mob": st.column_config.CheckboxColumn(
                    "📱 Tél Fixe/Mob", default=False
                ),
                "Copieurs A3/A4": st.column_config.CheckboxColumn(
                    "🖨️ Copieurs A3/A4", default=False
                ),
                "Alarme / Vidéo": st.column_config.CheckboxColumn(
                    "📹 Alarme/Vidéo", default=False
                ),
                "Date Relance": st.column_config.DateColumn(
                    "📅 Date Relance / RDV", format="DD/MM/YYYY"
                ),
                "Commentaires": st.column_config.TextColumn(
                    "📝 Commentaires", width="large"
                ),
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
                            if col in row.index:
                                df_mis_a_jour.at[idx, col] = row[col]
                sauvegarder_donnees(df_mis_a_jour)
            st.success(
                f"Sauvegarde Google Sheets réussie ({len(st.session_state.crm_data)} fiche(s) enregistrée(s))."
            )
            st.rerun()
