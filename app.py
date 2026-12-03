import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, date

# Configuration de la page
st.set_page_config(page_title="CRM Télécom & Bureautique", layout="wide", page_icon="📞")

# --- INITIALISATION DES DONNÉES (Session State pour le prototype) ---
# À terme, remplacez ceci par une connexion Google Sheets ou Supabase
if "crm_data" not in st.session_state:
    st.session_state.crm_data = pd.DataFrame([
        {
            "Entreprise": "Garage Dupont",
            "Contact": "M. Dupont",
            "Téléphone": "06 12 34 56 78",
            "Statut": "📞 Relance Tél",
            "Fibre / Backup": True,
            "Téléphonie Fixe/Mob": True,
            "Copieurs A3/A4": False,
            "Alarme / Vidéo": False,
            "Date Relance": date.today(),
            "Commentaires": "Intéressé par fibre avec backup 4G. Rappeler mardi."
        },
        {
            "Entreprise": "Cabinet Maître Martin",
            "Contact": "Mme Martin",
            "Téléphone": "02 47 00 00 00",
            "Statut": "🤝 OK - RDV Fixé",
            "Fibre / Backup": False,
            "Téléphonie Fixe/Mob": False,
            "Copieurs A3/A4": True,
            "Alarme / Vidéo": True,
            "Date Relance": date.today() + timedelta(days=3),
            "Commentaires": "Audit parc copieur A3 + devis vidéosurveillance."
        },
        {
            "Entreprise": "Boulangerie Le Pain Doré",
            "Contact": "M. Bernard",
            "Téléphone": "06 98 76 54 32",
            "Statut": "🔴 Perdu (Relance 2-3 ans)",
            "Fibre / Backup": True,
            "Téléphonie Fixe/Mob": False,
            "Copieurs A3/A4": False,
            "Alarme / Vidéo": True,
            "Date Relance": date.today() + timedelta(days=730), # +2 ans
            "Commentaires": "Vient de signer chez un concurrent sur 36 mois."
        }
    ])

if "appels_passes" not in st.session_state:
    st.session_state.appels_passes = 0

# --- FONCTION GOOGLE AGENDA (Simulation / Structure API) ---
def envoyer_vers_google_agenda(entreprise, statut, date_relance, commentaire):
    """
    Ici viendra le code officiel google-api-python-client :
    service.events().insert(calendarId='primary', body=event).execute()
    """
    st.toast(f"📅 Événement ajouté à Google Agenda : {entreprise} ({statut}) le {date_relance.strftime('%d/%m/%Y')}", icon="✅")

# --- BARRE LATÉRALE : AJOUTER UN PROSPECT / CLIENT ---
with st.sidebar:
    st.header("➕ Nouveau Contact")
    with st.form("ajout_contact", clear_on_submit=True):
        nom_ent = st.text_input("Entreprise *")
        nom_ctc = st.text_input("Interlocuteur")
        tel_ctc = st.text_input("Téléphone")
        
        statut_init = st.selectbox("Qualification initiale", [
            "📞 Relance Tél",
            "📧 À mailer",
            "📅 OK - Mail + Relance RDV",
            "🤝 OK - RDV Fixé",
            "🔴 Perdu (Relance 2-3 ans)"
        ])
        
        st.markdown("**Solutions ciblées :**")
        c1, c2 = st.columns(2)
        sol_fibre = c1.checkbox("Fibre / Backup")
        sol_tel = c2.checkbox("Tél Fixe/Mob")
        sol_copieur = c1.checkbox("Copieurs A3/A4")
        sol_alarme = c2.checkbox("Alarme / Vidéo")
        
        # Gestion intelligente de la date par défaut selon le statut
        if "Perdu" in statut_init:
            delai_perdu = st.radio("Relance fin de contrat dans :", ["2 ans", "3 ans"], horizontal=True)
            jours = 730 if delai_perdu == "2 ans" else 1095
            date_rel = st.date_input("Date de relance", value=date.today() + timedelta(days=jours))
        else:
            date_rel = st.date_input("Date de relance / RDV", value=date.today() + timedelta(days=1))
            
        comm = st.text_area("Commentaires")
        sync_agenda = st.checkbox("Synchroniser avec Google Agenda", value=True)
        
        if st.form_submit_button("Enregistrer le contact", use_container_width=True):
            if nom_ent:
                nouvelle_ligne = pd.DataFrame([{
                    "Entreprise": nom_ent,
                    "Contact": nom_ctc,
                    "Téléphone": tel_ctc,
                    "Statut": statut_init,
                    "Fibre / Backup": sol_fibre,
                    "Téléphonie Fixe/Mob": sol_tel,
                    "Copieurs A3/A4": sol_copieur,
                    "Alarme / Vidéo": sol_alarme,
                    "Date Relance": date_rel,
                    "Commentaires": comm
                }])
                st.session_state.crm_data = pd.concat([st.session_state.crm_data, nouvelle_ligne], ignore_index=True)
                if sync_agenda:
                    envoyer_vers_google_agenda(nom_ent, statut_init, date_rel, comm)
                st.rerun()
            else:
                st.error("Le nom de l'entreprise est obligatoire.")

# --- EN-TÊTE : MODULE SESSION PHONING ---
st.title("📊 CRM Commercial & Session Phoning")

with st.container(border=True):
    st.subheader("🎧 Cockpit Session Phoning")
    col_sess, col_prog, col_btn = st.columns([2, 3, 1.5])
    
    with col_sess:
        type_session = st.radio(
            "Durée de la session :",
            ["Demi-journée (Objectif : 50)", "Journée complète (Objectif : 100)"],
            horizontal=True
        )
        objectif = 50 if "Demi-journée" in type_session else 100
        
    with col_prog:
        progression = min(st.session_state.appels_passes / objectif, 1.0)
        st.metric(
            label="Appels passés / Objectif",
            value=f"{st.session_state.appels_passes} / {objectif}",
            delta=f"{objectif - st.session_state.appels_passes} restants" if st.session_state.appels_passes < objectif else "Objectif atteint !"
        )
        st.progress(progression)
        
    with col_btn:
        st.write("") # Alignement vertical
        if st.button("📞 +1 Appel passé", type="primary", use_container_width=True):
            st.session_state.appels_passes += 1
            st.rerun()
        if st.button("🔄 Réinitialiser", use_container_width=True):
            st.session_state.appels_passes = 0
            st.rerun()

st.divider()

# --- FILTRES RAPIDES ---
col_f1, col_f2 = st.columns([2, 1])
with col_f1:
    filtre_statut = st.multiselect(
        "Filtrer par statut :",
        options=[
            "📞 Relance Tél",
            "📧 À mailer",
            "📅 OK - Mail + Relance RDV",
            "🤝 OK - RDV Fixé",
            "🔴 Perdu (Relance 2-3 ans)"
        ],
        default=[
            "📞 Relance Tél",
            "📧 À mailer",
            "📅 OK - Mail + Relance RDV",
            "🤝 OK - RDV Fixé"
        ] # Masque les "Perdus" par défaut pour garder une vue propre
    )
with col_f2:
    filtre_auj = st.checkbox("Afficher uniquement les relances d'aujourd'hui ou en retard")

# Application des filtres
df_affiche = st.session_state.crm_data.copy()
if filtre_statut:
    df_affiche = df_affiche[df_affiche["Statut"].isin(filtre_statut)]
if filtre_auj:
    df_affiche = df_affiche[pd.to_datetime(df_affiche["Date Relance"]).dt.date <= date.today()]

# --- TABLEAU INTERACTIF PRINCIPAL ---
st.subheader("📋 Portefeuille Clients & Prospects")
st.caption("Modifiez directement les cases à cocher, les statuts, les dates ou les commentaires dans le tableau.")

df_edite = st.data_editor(
    df_affiche,
    use_container_width=True,
    hide_index=True,
    num_rows="dynamic",
    column_config={
        "Statut": st.column_config.SelectboxColumn(
            "Qualification",
            width="medium",
            options=[
                "📞 Relance Tél",
                "📧 À mailer",
                "📅 OK - Mail + Relance RDV",
                "🤝 OK - RDV Fixé",
                "🔴 Perdu (Relance 2-3 ans)"
            ],
            required=True
        ),
        "Fibre / Backup": st.column_config.CheckboxColumn("🌐 Fibre/Backup", default=False),
        "Téléphonie Fixe/Mob": st.column_config.CheckboxColumn("📱 Tél Fixe/Mob", default=False),
        "Copieurs A3/A4": st.column_config.CheckboxColumn("🖨️ Copieurs A3/A4", default=False),
        "Alarme / Vidéo": st.column_config.CheckboxColumn("📹 Alarme/Vidéo", default=False),
        "Date Relance": st.column_config.DateColumn("📅 Date Relance / RDV", format="DD/MM/YYYY"),
        "Commentaires": st.column_config.TextColumn("📝 Commentaires", width="large")
    }
)

# Bouton de sauvegarde et synchronisation Agenda pour les modifications faites en direct
col_save1, col_save2 = st.columns([1, 4])
with col_save1:
    if st.button("💾 Sauvegarder & Sync Agenda", type="primary"):
        # Mise à jour du dataframe principal
        st.session_state.crm_data.update(df_edite)
        st.success("Modifications enregistrées !")
        # Exemple de déclenchement sur la dernière ligne modifiée
        st.toast("Synchronisation Google Agenda effectuée.", icon="📅")