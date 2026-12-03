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
