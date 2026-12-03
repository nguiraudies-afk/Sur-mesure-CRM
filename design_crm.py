from datetime import date
import pandas as pd
import streamlit as st

COULEURS_STATUT = {
    "🤝 OK - RDV Fixé": {"bg": "#16a34a", "border": "#22c55e"},
    "📞 Relance Tél": {"bg": "#eab308", "border": "#facc15"},
    "📧 À mailer": {"bg": "#2563eb", "border": "#3b82f6"},
    "🔴 Perdu (Relance 2-3 ans)": {"bg": "#dc2626", "border": "#ef4444"},
    "📅 OK - Mail + Relance RDV": {"bg": "#0891b2", "border": "#06b6d4"},
}


def appliquer_theme_design(masquer_sidebar: bool = False) -> None:
    css_sidebar = (
        """
        [data-testid="stSidebar"] {
            display: none !important;
        }
        [data-testid="collapsedControl"] {
            display: none !important;
        }
        """
        if masquer_sidebar
        else ""
    )

    st.markdown(
        f"""
        <style>
        .block-container {{
            padding-top: 3.2rem !important;
            padding-bottom: 2.2rem !important;
        }}
        .stButton > button {{
            margin-top: 0.25rem;
            margin-bottom: 0.35rem;
            min-height: 2.5rem;
            line-height: 1.25;
        }}
        .crm-hero {{
            background: linear-gradient(135deg, rgba(30, 41, 59, 0.92), rgba(15, 23, 42, 0.96));
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 14px;
            padding: 1rem 1.3rem;
            margin-bottom: 0.85rem;
        }}
        .crm-hero h1 {{
            margin: 0;
            font-size: 1.5rem;
            font-weight: 700;
        }}
        .crm-hero p {{
            margin: 0.25rem 0 0 0;
            color: #94a3b8;
            font-size: 0.88rem;
        }}
        .fiche-banniere {{
            background: rgba(15, 23, 42, 0.72);
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-left-width: 5px;
            border-radius: 12px;
            padding: 0.85rem 1.1rem;
            margin-bottom: 0.85rem;
        }}
        .badge-statut {{
            display: inline-block;
            padding: 0.2rem 0.65rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            color: #ffffff;
            margin-top: 0.35rem;
        }}
        {css_sidebar}
        </style>
        """,
        unsafe_allow_html=True,
    )


def afficher_barre_navigation_design(page_active: str) -> str:
    """Barre d'actions en haut : redirection Cockpit Phoning + masquage barre latérale."""
    if "masquer_sidebar" not in st.session_state:
        st.session_state.masquer_sidebar = False

    col_nav, col_espace, col_side = st.columns([2.2, 0.8, 1.8])

    with col_nav:
        if page_active == "cockpit":
            if st.button("⬅️ Retour au CRM", use_container_width=True):
                st.session_state.page_active = "crm"
                st.rerun()
        else:
            if st.button("🎧 Cockpit Phoning", use_container_width=True):
                st.session_state.page_active = "cockpit"
                st.rerun()

    with col_side:
        label_side = (
            "👁️ Afficher sidebar"
            if st.session_state.masquer_sidebar
            else "🙈 Masquer sidebar"
        )
        if st.button(label_side, use_container_width=True):
            st.session_state.masquer_sidebar = not st.session_state.masquer_sidebar
            st.rerun()

    return st.session_state.get("page_active", page_active)


def afficher_en_tete_design(
    titre: str = "📊 CRM Commercial & Session Phoning",
    sous_titre: str = "Pilotage prospection, qualification couleur & fiches entreprises",
) -> None:
    st.markdown(
        f"""
        <div class="crm-hero">
            <h1>{titre}</h1>
            <p>{sous_titre}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def afficher_cockpit_phoning_page(df_total: pd.DataFrame) -> None:
    """Vue dédiée au Cockpit Session Phoning (accessible par redirection)."""
    afficher_en_tete_design(
        titre="🎧 Cockpit Session Phoning",
        sous_titre="Suivi d'appels en session et relances du jour",
    )

    if "appels_passes" not in st.session_state:
        st.session_state.appels_passes = 0

    nb_relances_auj = int((df_total["Date Relance"] <= date.today()).sum()) if not df_total.empty else 0
    nb_relances_tel = int((df_total["Statut"] == "📞 Relance Tél").sum()) if not df_total.empty else 0

    k1, k2 = st.columns(2)
    k1.metric("📞 Relances Tél (Jaune)", nb_relances_tel)
    k2.metric("⏰ Relances aujourd'hui / retard", nb_relances_auj)

    with st.container(border=True):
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
            restants = max(objectif - appels, 0)
            st.metric(
                label="Appels passés / Objectif",
                value=f"{appels} / {objectif}",
                delta=f"{restants} restants" if appels < objectif else "Objectif atteint !",
            )
            st.progress(min(appels / objectif, 1.0))

        with col_btn:
            st.write("")
            if st.button("📞 +1 Appel passé", type="primary", use_container_width=True):
                st.session_state.appels_passes += 1
                st.rerun()
            if st.button("🔄 Réinitialiser", use_container_width=True):
                st.session_state.appels_passes = 0
                st.rerun()


def _convertir_date_sure(valeur) -> date:
    if isinstance(valeur, date):
        return valeur
    convertie = pd.to_datetime(valeur, errors="coerce", dayfirst=True)
    return date.today() if pd.isna(convertie) else convertie.date()


def afficher_menu_fiche_entreprise(
    df_total: pd.DataFrame,
    statuts_valides: list[str],
    on_save_callback,
) -> None:
    """Menu déroulant compact ouvrant la fiche détaillée d'une entreprise à la demande."""
    if df_total.empty:
        return

    with st.expander("🔽 Menu déroulant : Fiche entreprise détaillée", expanded=False):
        options_indices = list(df_total.index)

        def _libelle(idx: int) -> str:
            row = df_total.loc[idx]
            ent = str(row.get("Entreprise", "")).strip() or "Sans nom"
            ville = str(row.get("Ville", "")).strip()
            statut = str(row.get("Statut", "")).strip()
            return f"{ent} ({ville}) — {statut}" if ville else f"{ent} — {statut}"

        idx_sel = st.selectbox(
            "Sélectionner une entreprise :",
            options=options_indices,
            format_func=_libelle,
            key="menu_deroulant_entreprise",
        )

        ligne = df_total.loc[idx_sel]
        statut_actuel = str(ligne.get("Statut", "📞 Relance Tél"))
        cfg = COULEURS_STATUT.get(statut_actuel, {"bg": "#475569", "border": "#64748b"})

        st.markdown(
            f"""
            <div class="fiche-banniere" style="border-left-color:{cfg['border']};">
                <strong>{ligne.get("Entreprise", "")}</strong> — {ligne.get("Activité", "")}<br/>
                <span style="color:#94a3b8;font-size:0.86rem;">
                    {ligne.get("Adresse", "")} {ligne.get("Ville", "")} • Tél : {ligne.get("Téléphone", "")}
                </span><br/>
                <span class="badge-statut" style="background:{cfg['bg']};">{statut_actuel}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form(f"form_deroulant_{idx_sel}"):
            c1, c2, c3 = st.columns(3)

            with c1:
                entreprise = st.text_input("Entreprise", value=str(ligne.get("Entreprise", "")))
                contact = st.text_input("Contact / Directeur", value=str(ligne.get("Contact", "")))
                telephone = st.text_input("Téléphone", value=str(ligne.get("Téléphone", "")))
                ville = st.text_input("Ville / CP", value=str(ligne.get("Ville", "")))
                adresse = st.text_input("Adresse", value=str(ligne.get("Adresse", "")))

            with c2:
                activite = st.text_input("Activité", value=str(ligne.get("Activité", "")))
                resultat_net = st.text_input("Résultat net", value=str(ligne.get("Résultat net", "")))
                effectif = st.text_input("Effectif", value=str(ligne.get("Effectif", "")))
                idx_statut = statuts_valides.index(statut_actuel) if statut_actuel in statuts_valides else 0
                statut = st.selectbox("Qualification", options=statuts_valides, index=idx_statut)
                date_rel = st.date_input("Date de relance", value=_convertir_date_sure(ligne.get("Date Relance")))

            with c3:
                st.markdown("**Solutions**")
                fibre = st.checkbox("🌐 Fibre / Backup", value=bool(ligne.get("Fibre / Backup", False)))
                tel_fixe_mob = st.checkbox("📱 Téléphonie Fixe/Mob", value=bool(ligne.get("Téléphonie Fixe/Mob", False)))
                copieurs = st.checkbox("🖨️ Copieurs A3/A4", value=bool(ligne.get("Copieurs A3/A4", False)))
                alarme_video = st.checkbox("📹 Alarme / Vidéo", value=bool(ligne.get("Alarme / Vidéo", False)))

            commentaires = st.text_area(
                "Commentaires",
                value=str(ligne.get("Commentaires", "")),
                height=110,
            )

            if st.form_submit_button("💾 Enregistrer la fiche", type="primary"):
                df_maj = df_total.copy()
                df_maj.loc[idx_sel, "Entreprise"] = entreprise.strip()
                df_maj.loc[idx_sel, "Contact"] = contact.strip()
                df_maj.loc[idx_sel, "Téléphone"] = telephone.strip()
                df_maj.loc[idx_sel, "Ville"] = ville.strip()
                df_maj.loc[idx_sel, "Adresse"] = adresse.strip()
                df_maj.loc[idx_sel, "Activité"] = activite.strip()
                df_maj.loc[idx_sel, "Résultat net"] = resultat_net.strip()
                df_maj.loc[idx_sel, "Effectif"] = effectif.strip()
                df_maj.loc[idx_sel, "Statut"] = statut
                df_maj.loc[idx_sel, "Date Relance"] = date_rel
                df_maj.loc[idx_sel, "Fibre / Backup"] = fibre
                df_maj.loc[idx_sel, "Téléphonie Fixe/Mob"] = tel_fixe_mob
                df_maj.loc[idx_sel, "Copieurs A3/A4"] = copieurs
                df_maj.loc[idx_sel, "Alarme / Vidéo"] = alarme_video
                df_maj.loc[idx_sel, "Commentaires"] = commentaires.strip()

                on_save_callback(df_maj)
                st.success(f"Fiche '{entreprise.strip()}' enregistrée.")
                st.rerun()
