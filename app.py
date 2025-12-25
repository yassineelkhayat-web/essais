import streamlit as st
import pandas as pd
from datetime import date, timedelta
from streamlit_gsheets import GSheetsConnection

# --- 1. CONFIGURATION ET CAMOUFLAGE ---
st.set_page_config(page_title="Bilan Coran PRO", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
    <style>
    [data-testid="stHeader"] {display: none !important;}
    #MainMenu {visibility: hidden !important;}
    footer {visibility: hidden !important;}
    .stAppDeployButton {display: none !important;}
    [data-testid="stToolbar"] {display: none !important;}
    .block-container {padding-top: 2rem !important;}
    </style>
""", unsafe_allow_html=True)

# --- 2. CONNEXION GOOGLE SHEETS ---
try:
    conn = st.connection("gsheets", type=GSheetsConnection)
    df = conn.read(worksheet=0, ttl=0)
    df.columns = df.columns.str.strip()
    df = df.dropna(how='all')
    if "Nom" in df.columns:
        df.set_index("Nom", inplace=True)
    else:
        st.error("Colonne 'Nom' manquante dans le Google Sheet.")
        st.stop()
except Exception as e:
    st.error(f"Erreur de synchronisation : {e}")
    st.stop()

# --- 3. SÉCURITÉ ---
CODE_SECRET = "Yassine05"
if "auth" not in st.session_state:
    st.session_state["auth"] = False

if not st.session_state["auth"]:
    st.markdown("<h2 style='text-align: center;'>🔐 Accès Sécurisé</h2>", unsafe_allow_html=True)
    cols = st.columns([1, 2, 1])
    with cols[1]:
        saisie = st.text_input("Entrez le code :", type="password")
        if st.button("Valider", use_container_width=True):
            if saisie == CODE_SECRET:
                st.session_state["auth"] = True
                st.rerun()
            else:
                st.error("Code incorrect.")
    st.stop()

# --- 4. TITRE ---
st.markdown("<h1 style='text-align: center; color: #15803d;'>📖 Suivi de Lecture Coran</h1>", unsafe_allow_html=True)

# --- 5. BARRE LATÉRALE ---
with st.sidebar:
    st.header("👤 Profils")
    nouveau_nom = st.text_input("Nouveau prénom :")
    if st.button("➕ Ajouter"):
        if nouveau_nom and nouveau_nom not in df.index:
            new_data = pd.DataFrame({"Page Actuelle": [1], "Rythme": [10], "Cycles Finis": [0]}, index=[nouveau_nom])
            df = pd.concat([df, new_data])
            # Sauvegarde simplifiée pour éviter l'erreur de parenthèse
            url_sheet = st.secrets["connections"]["gsheets"]["spreadsheet"]
            conn.update(spreadsheet=url_sheet, data=df.reset_index())
            st.success(f"{nouveau_nom} ajouté !")
            st.rerun()
    
    st.divider()
    if not df.empty:
        nom_suppr = st.selectbox("Supprimer un compte :", df.index)
        if st.button("🗑️ Supprimer définitivement"):
            df = df.drop(nom_suppr)
            url_sheet = st.secrets["connections"]["gsheets"]["spreadsheet"]
            conn.update(spreadsheet=url_sheet, data=df.reset_index())
            st.rerun()
    
    st.divider()
    if st.button("🔒 Déconnexion"):
        st.session_state["auth"] = False
        st.rerun()

# --- 6. FONCTIONNALITÉS ---
if not df.empty:
    st.subheader("📊 État de la progression")
    recap = df.copy()
    recap["Page Actuelle"] = pd.to_numeric(recap["Page Actuelle"])
    recap["Progression"] = (recap["Page Actuelle"] / 604 * 100).round(1).astype(str) + "%"
    st.table(recap[["Page Actuelle", "Rythme", "Cycles Finis", "Progression"]])

    st.divider()
    col1, col2, col3 = st.columns(3)

    with col1:
        with st.expander("📝 Mise à jour"):
            p_nom = st.selectbox("Qui ?", df.index, key="daily")
            p_val = st.number_input("Nouvelle Page :", 1, 604, int(df.loc[p_nom, "Page Actuelle"]))
            r_val = st.number_input("Nouveau Rythme :", 1, 100, int(df.loc[p_nom, "Rythme"]))
            
            if st.button("💾 Enregistrer"):
                if p_val < int(df.loc[p_nom, "Page Actuelle"]):
                    df.loc[p_nom, "Cycles Finis"] = int(df.loc[p_nom, "Cycles Finis"]) + 1
                df.loc[p_nom, "Page Actuelle"] = p_val
                df.loc[p_nom, "Rythme"] = r_val
                # Sauvegarde décomposée ici aussi
                url_sheet = st.secrets["connections"]["gsheets"]["spreadsheet"]
                conn.update(spreadsheet=url_sheet, data=df.reset_index())
                st.success("Synchronisé !")
                st.rerun()

    with col2:
        with st.expander("💬 Message"):
            nb_jours = st.slider("Jours :", 1, 7, 3)
            cible_date = date.today() + timedelta(days=nb_jours)
            nom_j = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"][cible_date.weekday()]
            resultat_msg = f"📌 *Objectif {nom_j}* :\n\n"
            for n, r in df.iterrows():
                p_future = int(r["Page Actuelle"]) + (int(r["Rythme"]) * nb_jours)
                while p_future > 604: p_future -= 604
                resultat_msg += f"🔹 {n.upper()} : p.{p_future}\n"
            st.text_area("Texte :", value=resultat_msg, height=150)

    with col3:
        with st.expander("🔄 Date précise"):
            u_calc = st.selectbox("Nom :", df.index, key="calc")
            d_prec = st.date_input("Date :")
            diff = (d_prec - date.today()).days
            p_prev = int(df.loc[u_calc, "Page Actuelle"]) + (int(df.loc[u_calc, "Rythme"]) * diff)
            while p_prev > 604: p_prev -= 604
            while p_prev < 1: p_prev += 604
            st.write(f"Prévision : **Page {p_prev}**")
            if st.button("Appliquer"):
                df.loc[u_calc, "Page Actuelle"] = p_prev
                url_sheet = st.secrets["connections"]["gsheets"]["spreadsheet"]
                conn.update(spreadsheet=url_sheet, data=df.reset_index())
                st.rerun()

    st.divider()
    st.subheader("📅 Planning 30 jours")
    list_dates = [(date.today() + timedelta(days=i)).strftime("%d/%m") for i in range(30)]
    df_plan = pd.DataFrame(index=list_dates)
    for nom, ligne in df.iterrows():
        prevs = []
        courante = int(ligne["Page Actuelle"])
        for i in range(30):
            if i > 0:
                courante += int(ligne["Rythme"])
                while courante > 604: courante -= 604
            prevs.append(courante)
        df_plan[nom] = prevs
    st.dataframe(df_plan, use_container_width=True)
else:
    st.info("Le tableau est vide.")