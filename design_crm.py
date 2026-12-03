from datetime import date
import pandas as pd
import streamlit as st

COULEURS_STATUT = {
    "🤝 OK - RDV Fixé": {
        "bg": "#16a34a",
        "soft_bg": "rgba(22, 163, 74, 0.14)",
        "border": "#22c55e",
        "label": "Prospect chaud / RDV",
    },
    "📞 Relance Tél": {
        "bg": "#eab308",
        "soft_bg": "rgba(234, 179, 8, 0.15)",
        "border": "#facc15",
        "label": "Relance",
    },
    "📧 À mailer": {
        "bg": "#2563eb",
        "soft_bg": "rgba(37, 99, 235, 0.15)",
        "border": "#3b82f6",
        "label": "Mail",
    },
    "🔴 Perdu (Relance 2-3 ans)": {
        "bg": "#dc2626",
        "soft_bg": "rgba(220, 38, 38, 0.15)",
        "border": "#ef4444",
        "label": "Froid / Relance 2-3 ans",
    },
    "📅 OK - Mail + Relance RDV": {
        "bg": "#0891b2",
        "soft_bg": "rgba(8, 145, 178, 0.15)",
        "border": "#06b6d4",
        "label": "Mail + Relance RDV",
    },
}


def appliquer_theme_design() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 2.5rem;
        }
        .crm-hero {
            background: linear-gradient(135deg, rgba(30, 41, 59, 0.92), rgba(15, 23, 42, 0.96));
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 16px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
        }
        .crm-hero h1 {
            margin: 0;
            font-size: 1.65rem;
            font-weight: 700;
        }
        .crm-hero p {
            margin: 0.35rem 0 0 0;
            color: #94a3b8;
            font-size: 0.92rem;
        }
        .fiche-entreprise {
            background: rgba(15, 23, 42, 0.72);
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-left-width: 5px;
            border-radius: 14px;
            padding: 1.1rem 1.25rem;
            margin-bottom: 1rem;
        }
        .fiche-titre {
            font-size: 1.25rem;
            font-weight: 700;
            margin-bottom: 0.25rem;
        }
        .fiche-sous-titre {
            color: #94a3b8;
            font-size: 0.9rem;
            margin-bottom: 0.6rem;
        }
        .badge-statut {
            display: inline-block;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            color: #ffffff;
        }
        .commentaire-box {
            background: rgba(30, 41, 59, 0.65);
            border: 1px dashed rgba(148, 163, 184, 0.3);
            border-radius: 10px;
            padding: 0.8rem 1rem;
            white-space: pre-wrap;
            font-size: 0.92rem;
            line-height: 1.45;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def afficher_en_tete_design() -> None:
    st.markdown(
        """
        <div class="crm-hero">
            <h1>📊 CRM Commercial & Session Phoning</h1>
            <p>Pilotage prospection, qualification couleur & fiches entreprises détaillées</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def badge_html(statut: str) -> str:
    cfg = COULEURS_STATUT.get(
        statut,
        {"bg": "#475569", "label": statut},
    )
    return (
        f'<span class="badge-statut" style="background:{cfg["bg"]};">'
        f'{statut}</span>'
    )


def afficher_fiche_entreprise_stackee(
    df_total: pd.DataFrame,
    statuts_valides: list[str],
    on_save_callback,
) -> None:
    """Affiche une fiche complète et structurée pour une entreprise sélectionnée."""
    st.subheader("🏢 Fiche Entreprise Détaillée")

    if df_total.empty:
        st.info("Aucune entreprise disponible pour afficher une fiche détaillée.")
        return

    options_indices = list(df_total.index)

    def _libelle_entreprise(idx: int) -> str:
        row = df_total.loc[idx]
        ent = str(row.get("Entreprise", "")).strip() or "Sans nom"
        ville = str(row.get("Ville", "")).strip()
        statut = str(row.get("Statut", "")).strip()
        return f"{ent} — {ville} ({statut})" if ville else f"{ent} ({statut})"

    idx_selectionne = st.selectbox(
        "Choisir une entreprise :",
        options=options_indices,
        format_func=_libelle_entreprise,
        key="select_fiche_entreprise",
    )

    ligne = df_total.loc[idx_selectionne]
    statut_actuel = str(ligne.get("Statut", "📞 Relance Tél"))
    cfg = COULEURS_STATUT.get(statut_actuel, {"border": "#64748b"})

    st.markdown(
        f"""
        <div class="fiche-entreprise" style="border-left-color:{cfg['border']};">
            <div class="fiche-titre">{ligne.get("Entreprise", "")}</div>
            <div class="fiche-sous-titre">
                {ligne.get("Activité", "")} • {ligne.get("Adresse", "")} {ligne.get("Ville", "")}
            </div>
            {badge_html(statut_actuel)}
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form(f"form_fiche_{idx_selectionne}"):
        col_a, col_b, col_c = st.columns(3)

        with col_a:
            st.markdown("**Identité & Coordonnées**")
            entreprise = st.text_input("Entreprise", value=str(ligne.get("Entreprise", "")))
            contact = st.text_input("Contact / Directeur", value=str(ligne.get("Contact", "")))
            telephone = st.text_input("Téléphone", value=str(ligne.get("Téléphone", "")))
            ville = st.text_input("Ville / CP", value=str(ligne.get("Ville", "")))
            adresse = st.text_input("Adresse", value=str(ligne.get("Adresse", "")))

        with col_b:
            st.markdown("**Activité & Qualification**")
            activite = st.text_input("Activité", value=str(ligne.get("Activité", "")))
            resultat_net = st.text_input("Résultat net", value=str(ligne.get("Résultat net", "")))
            effectif = st.text_input("Effectif", value=str(ligne.get("Effectif", "")))

            index_statut = (
                statuts_valides.index(statut_actuel)
                if statut_actuel in statuts_valides
                else 0
            )
            statut = st.selectbox("Statut / Couleur", options=statuts_valides, index=index_statut)

            date_val = ligne.get("Date Relance", date.today())
            if not isinstance(date_val, date):
                date_val = pd.to_datetime(date_val, errors="coerce", dayfirst=True).date()
                if pd.isna(date_val):
                    date_val = date.today()
            date_relance = st.date_input("Date de relance / RDV", value=date_val)

        with col_c:
            st.markdown("**Solutions ciblées**")
            fibre = st.checkbox("🌐 Fibre / Backup", value=bool(ligne.get("Fibre / Backup", False)))
            tel_fixe_mob = st.checkbox("📱 Téléphonie Fixe/Mob", value=bool(ligne.get("Téléphonie Fixe/Mob", False)))
            copieurs = st.checkbox("🖨️ Copieurs A3/A4", value=bool(ligne.get("Copieurs A3/A4", False)))
            alarme_video = st.checkbox("📹 Alarme / Vidéo", value=bool(ligne.get("Alarme / Vidéo", False)))

        commentaires = st.text_area(
            "📝 Commentaires & compte-rendu d'appel",
            value=str(ligne.get("Commentaires", "")),
            height=130,
        )

        if st.form_submit_button("💾 Enregistrer cette fiche sur Google Sheets", type="primary"):
            df_maj = df_total.copy()
            df_maj.loc[idx_selectionne, "Entreprise"] = entreprise.strip()
            df_maj.loc[idx_selectionne, "Contact"] = contact.strip()
            df_maj.loc[idx_selectionne, "Téléphone"] = telephone.strip()
            df_maj.loc[idx_selectionne, "Ville"] = ville.strip()
            df_maj.loc[idx_selectionne, "Adresse"] = adresse.strip()
            df_maj.loc[idx_selectionne, "Activité"] = activite.strip()
            df_maj.loc[idx_selectionne, "Résultat net"] = resultat_net.strip()
            df_maj.loc[idx_selectionne, "Effectif"] = effectif.strip()
            df_maj.loc[idx_selectionne, "Statut"] = statut
            df_maj.loc[idx_selectionne, "Date Relance"] = date_relance
            df_maj.loc[idx_selectionne, "Fibre / Backup"] = fibre
            df_maj.loc[idx_selectionne, "Téléphonie Fixe/Mob"] = tel_fixe_mob
            df_maj.loc[idx_selectionne, "Copieurs A3/A4"] = copieurs
            df_maj.loc[idx_selectionne, "Alarme / Vidéo"] = alarme_video
            df_maj.loc[idx_selectionne, "Commentaires"] = commentaires.strip()

            on_save_callback(df_maj)
            st.success(f"Fiche '{entreprise.strip()}' mise à jour et synchronisée.")
            st.rerun()

    if str(ligne.get("Commentaires", "")).strip():
        st.caption("Aperçu du commentaire enregistré :")
        st.markdown(
            f'<div class="commentaire-box">{ligne.get("Commentaires", "")}</div>',
            unsafe_allow_html=True,
        )
