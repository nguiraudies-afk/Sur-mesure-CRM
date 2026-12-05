import re
from datetime import date
import pandas as pd
import streamlit as st

COULEURS_STATUT = {
    "🤝 OK - RDV Fixé ou à Fixer": {"bg": "#16a34a", "border": "#22c55e"},
    "📞 Relance Tél": {"bg": "#ca8a04", "border": "#eab308"},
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
            padding-top: 3.1rem !important;
            padding-bottom: 2.2rem !important;
        }}
        .stButton > button {{
            margin-top: 0.2rem;
            margin-bottom: 0.3rem;
            min-height: 2.4rem;
            border-radius: 10px;
        }}
        .clientlink-header {{
            background: linear-gradient(135deg, rgba(30, 27, 75, 0.88), rgba(15, 23, 42, 0.96));
            border: 1px solid rgba(129, 140, 248, 0.25);
            border-radius: 16px;
            padding: 1.1rem 1.4rem;
            margin-bottom: 1rem;
        }}
        .clientlink-header h1 {{
            margin: 0;
            font-size: 1.55rem;
            font-weight: 700;
            color: #f8fafc;
        }}
        .clientlink-header p {{
            margin: 0.25rem 0 0 0;
            color: #94a3b8;
            font-size: 0.88rem;
        }}
        .carte-pro {{
            background: linear-gradient(180deg, rgba(24, 24, 37, 0.95), rgba(15, 17, 28, 0.98));
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-top-width: 4px;
            border-radius: 16px;
            padding: 1rem 1.15rem 0.6rem 1.15rem;
            margin-bottom: 0.35rem;
        }}
        .carte-top {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 0.6rem;
            margin-bottom: 0.55rem;
        }}
        .carte-titre {{
            font-size: 1.12rem;
            font-weight: 700;
            color: #f8fafc;
            line-height: 1.25;
        }}
        .carte-activite {{
            font-size: 0.84rem;
            color: #a5b4fc;
            margin-top: 0.15rem;
        }}
        .badge-qualif {{
            padding: 0.22rem 0.65rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 700;
            color: #ffffff;
            white-space: nowrap;
        }}
        .bloc-canva {{
            background: rgba(30, 41, 59, 0.55);
            border: 1px solid rgba(148, 163, 184, 0.14);
            border-radius: 10px;
            padding: 0.5rem 0.7rem;
            margin-bottom: 0.45rem;
            font-size: 0.84rem;
            color: #e2e8f0;
        }}
        .bloc-label {{
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #94a3b8;
            margin-bottom: 0.15rem;
            font-weight: 600;
        }}
        {css_sidebar}
        </style>
        """,
        unsafe_allow_html=True,
    )


def afficher_barre_navigation_design(page_active: str) -> str:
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
    titre: str = "ClientLink • CRM Commercial & Phoning",
    sous_titre: str = "Suivi prospects, qualification couleur, relances & matériel",
) -> None:
    st.markdown(
        f"""
        <div class="clientlink-header">
            <h1>{titre}</h1>
            <p>{sous_titre}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def afficher_cockpit_phoning_page(df_total: pd.DataFrame) -> None:
    afficher_en_tete_design(
        titre="🎧 Cockpit Session Phoning",
        sous_titre="Suivi d'appels en session et relances du jour",
    )

    if "appels_passes" not in st.session_state:
        st.session_state.appels_passes = 0

    nb_relances_auj = (
        int((df_total["Date Relance"] <= date.today()).sum())
        if not df_total.empty
        else 0
    )
    nb_relances_tel = (
        int((df_total["Statut"] == "📞 Relance Tél").sum())
        if not df_total.empty
        else 0
    )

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


def _extraire_emails(texte: str) -> list[str]:
    if not texte:
        return []
    matches = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", texte)
    return list(dict.fromkeys(matches))


def _extraire_telephones(tel_principal: str, commentaire: str) -> tuple[str, str]:
    tous_num = []
    for source in [tel_principal or "", commentaire or ""]:
        tous_num.extend(
            re.findall(r"(?:(?:\+33|0033|0)\s*[1-9](?:[\s.\-]*\d{2}){4})", source)
        )
    uniques = [n.strip() for n in dict.fromkeys(tous_num)]
    tel_fix = uniques[0] if len(uniques) > 0 else (tel_principal or "—")
    tel_pro = uniques[1] if len(uniques) > 1 else "—"
    return tel_fix, tel_pro


def _convertir_date_sure(valeur) -> date:
    if isinstance(valeur, date):
        return valeur
    convertie = pd.to_datetime(valeur, errors="coerce", dayfirst=True)
    return date.today() if pd.isna(convertie) else convertie.date()


def afficher_cartes_clientlink(
    df_affiche: pd.DataFrame,
    df_total: pd.DataFrame,
    statuts_valides: list[str],
    on_save_callback,
) -> None:
    """Affiche les fiches entreprises en grille design avec blocs structurés et pop-up commentaire."""
    if df_affiche.empty:
        st.info("Aucune entreprise ne correspond aux filtres sélectionnés.")
        return

    indices = list(df_affiche.index)
    for debut in range(0, len(indices), 2):
        cols = st.columns(2, gap="medium")
        for pos, idx in enumerate(indices[debut : debut + 2]):
            ligne = df_affiche.loc[idx]
            statut_actuel = str(ligne.get("Statut", "📞 Relance Tél"))
            cfg = COULEURS_STATUT.get(statut_actuel, {"bg": "#475569", "border": "#64748b"})

            entreprise = str(ligne.get("Entreprise", "")).strip() or "Sans nom"
            activite = str(ligne.get("Activité", "")).strip() or "Activité non renseignée"
            dirigeant = str(ligne.get("Contact", "")).strip() or "—"
            cp_ville = str(ligne.get("Ville", "")).strip() or "—"
            adresse = str(ligne.get("Adresse", "")).strip()
            commentaire = str(ligne.get("Commentaires", "")).strip()
            action_realisee = str(ligne.get("Action Réalisée", "")).strip()
            date_1er_contact = str(ligne.get("1er contact de contat", "")).strip() or "—"
            date_rel = _convertir_date_sure(ligne.get("Date Relance"))

            tel_fix, tel_pro = _extraire_telephones(
                str(ligne.get("Téléphone", "")), commentaire
            )
            emails = _extraire_emails(commentaire)
            mail_txt = ", ".join(emails) if emails else "Non renseigné dans les notes"

            with cols[pos]:
                st.markdown(
                    f"""
                    <div class="carte-pro" style="border-top-color:{cfg['border']};">
                        <div class="carte-top">
                            <div>
                                <div class="carte-titre">{entreprise}</div>
                                <div class="carte-activite">{activite}</div>
                            </div>
                            <span class="badge-qualif" style="background:{cfg['bg']};">{statut_actuel}</span>
                        </div>
                        <div class="bloc-canva">
                            <div class="bloc-label">Dirigeant &amp; Localisation</div>
                            <strong>Dirigeant :</strong> {dirigeant}<br/>
                            <strong>CP / Ville :</strong> {cp_ville} {f"• {adresse}" if adresse else ""}<br/>
                            <strong>1er contact :</strong> {date_1er_contact}
                        </div>
                        <div class="bloc-canva">
                            <div class="bloc-label">Coordonnées &amp; Action</div>
                            <strong>Tél Fixe :</strong> {tel_fix} &nbsp;|&nbsp; <strong>Tél Pro :</strong> {tel_pro}<br/>
                            <strong>Mail :</strong> {mail_txt}<br/>
                            <strong>Action réalisée :</strong> {action_realisee or "—"}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                b_pop, b_cal = st.columns([1.3, 1.2])
                with b_pop:
                    with st.popover("💬 Pop-up commentaire & action"):
                        nouvelle_action = st.text_input(
                            "Action réalisée",
                            value=action_realisee,
                            key=f"act_{idx}",
                        )
                        nouveau_comm = st.text_area(
                            "Commentaire",
                            value=commentaire,
                            height=150,
                            key=f"comm_{idx}",
                        )
                        if st.button(
                            "Valider commentaire",
                            key=f"save_comm_{idx}",
                            type="primary",
                        ):
                            df_maj = df_total.copy()
                            df_maj.loc[idx, "Action Réalisée"] = nouvelle_action.strip()
                            df_maj.loc[idx, "Commentaires"] = nouveau_comm.strip()
                            on_save_callback(df_maj)
                            st.rerun()

                with b_cal:
                    nouvelle_date = st.date_input(
                        "📅 Date de relance",
                        value=date_rel,
                        key=f"cal_{idx}",
                        label_visibility="collapsed",
                    )
                    if nouvelle_date != date_rel:
                        df_maj = df_total.copy()
                        df_maj.loc[idx, "Date Relance"] = nouvelle_date
                        on_save_callback(df_maj)
                        st.rerun()

                idx_statut = (
                    statuts_valides.index(statut_actuel)
                    if statut_actuel in statuts_valides
                    else 0
                )
                nouveau_statut = st.selectbox(
                    "Qualification",
                    options=statuts_valides,
                    index=idx_statut,
                    key=f"stat_{idx}",
                    label_visibility="collapsed",
                )
                if nouveau_statut != statut_actuel:
                    df_maj = df_total.copy()
                    df_maj.loc[idx, "Statut"] = nouveau_statut
                    on_save_callback(df_maj)
                    st.rerun()

                st.caption("Sélection du matériel :")
                m1, m2 = st.columns(2)
                f_val = m1.checkbox(
                    "🌐 Fibre / Backup",
                    value=bool(ligne.get("Fibre / Backup", False)),
                    key=f"fib_{idx}",
                )
                t_val = m2.checkbox(
                    "📱 Tél Fixe/Mob",
                    value=bool(ligne.get("Téléphonie Fixe/Mob", False)),
                    key=f"tel_{idx}",
                )
                c_val = m1.checkbox(
                    "🖨️ Copieurs A3/A4",
                    value=bool(ligne.get("Copieurs A3/A4", False)),
                    key=f"cop_{idx}",
                )
                a_val = m2.checkbox(
                    "📹 Alarme / Vidéo",
                    value=bool(ligne.get("Alarme / Vidéo", False)),
                    key=f"ala_{idx}",
                )

                changements_mat = (
                    f_val != bool(ligne.get("Fibre / Backup", False))
                    or t_val != bool(ligne.get("Téléphonie Fixe/Mob", False))
                    or c_val != bool(ligne.get("Copieurs A3/A4", False))
                    or a_val != bool(ligne.get("Alarme / Vidéo", False))
                )
                if changements_mat:
                    df_maj = df_total.copy()
                    df_maj.loc[idx, "Fibre / Backup"] = f_val
                    df_maj.loc[idx, "Téléphonie Fixe/Mob"] = t_val
                    df_maj.loc[idx, "Copieurs A3/A4"] = c_val
                    df_maj.loc[idx, "Alarme / Vidéo"] = a_val
                    on_save_callback(df_maj)
                    st.rerun()
