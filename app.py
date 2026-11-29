import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates
from PIL import Image
import pandas as pd
import base64
import copy
import io
import json

import database as db
import image_processor as img_proc
import grid_logic as gl
import pricing

st.set_page_config(page_title="Hama Beads Studio", page_icon="🎨", layout="wide")
db.init_db()

# --- ESTILIZAÇÃO VISUAL MODERNA ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    h1, h2, h3 {
        font-family: 'Fredoka', sans-serif !important;
    }
    img {
        max-width: 100% !important;
        height: auto !important;
    }
    .studio-banner {
        background: linear-gradient(120deg, #1E1B4B 0%, #312E81 50%, #1E293B 100%);
        border: 1px solid rgba(139, 92, 246, 0.35);
        border-radius: 16px;
        padding: 16px 22px;
        color: #FFFFFF;
        margin-bottom: 14px;
    }
    .rank-pill {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.82rem;
        background: linear-gradient(90deg, #EC4899, #8B5CF6);
        color: #FFFFFF;
    }
    .art-rank-tag {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 8px;
        font-weight: 700;
        font-size: 0.78rem;
        background-color: #F59E0B;
        color: #111827;
    }
    .guest-bar {
        background: linear-gradient(90deg, #2563EB, #7C3AED);
        color: white;
        padding: 10px 18px;
        border-radius: 12px;
        margin-bottom: 12px;
        font-weight: 500;
    }
    .profile-header {
        background: linear-gradient(135deg, #111827 0%, #1F2937 100%);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 16px;
        padding: 20px;
        color: white;
        margin-bottom: 18px;
    }
    </style>
""", unsafe_allow_html=True)

# --- INICIALIZAÇÃO DE ESTADO ---
if "user" not in st.session_state:
    st.session_state.user = None
if "show_auth_panel" not in st.session_state:
    st.session_state.show_auth_panel = False
if "grid" not in st.session_state:
    st.session_state.grid = [[None for _ in range(29)] for _ in range(29)]
if "history" not in st.session_state:
    st.session_state.history = []
if "last_click" not in st.session_state:
    st.session_state.last_click = None
if "active_color_idx" not in st.session_state:
    st.session_state.active_color_idx = 0
if "viewing_profile_id" not in st.session_state:
    st.session_state.viewing_profile_id = None
if "viewed_posts_session" not in st.session_state:
    st.session_state.viewed_posts_session = set()
if "mission_grid_marked" not in st.session_state:
    st.session_state.mission_grid_marked = False

qp = st.query_params
if "perfil" in qp and st.session_state.viewing_profile_id is None:
    try:
        st.session_state.viewing_profile_id = int(qp["perfil"])
    except ValueError:
        pass

def push_history():
    st.session_state.history.append(copy.deepcopy(st.session_state.grid))
    if len(st.session_state.history) > 25:
        st.session_state.history.pop(0)

def hex_to_rgb(hex_str):
    hex_str = hex_str.lstrip("#")
    return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))

def image_to_base64_avatar(pil_img):
    resized = pil_img.convert("RGB").resize((160, 160), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    resized.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def render_avatar_html(user_obj, size=56):
    b64 = user_obj.get("avatar_base64")
    if b64:
        return (
            f"<img src='data:image/png;base64,{b64}' "
            f"style='width:{size}px; height:{size}px; border-radius:50%; object-fit:cover; border:2px solid #8B5CF6;' />"
        )
    letter = user_obj["name"][0].upper() if user_obj.get("name") else "A"
    bg = user_obj.get("avatar_color") or "#FF4B4B"
    return (
        f"<div style='width:{size}px; height:{size}px; border-radius:50%; background:{bg}; "
        f"display:flex; align-items:center; justify-content:center; font-size:{size//2}px; "
        f"color:white; font-weight:bold; flex-shrink:0;'>{letter}</div>"
    )

def require_login_prompt(feature_name):
    st.warning(f"🔒 **Modo Visitante:** Crie uma conta gratuita ou entre para **{feature_name}** e ganhar XP!")
    if st.button("✨ Entrar ou Criar Conta Gratuita Agora", key=f"auth_cta_{feature_name}", type="primary"):
        st.session_state.show_auth_panel = True
        st.rerun()

# --- DADOS DO USUÁRIO LOGADO OU VISITANTE ---
is_logged_in = st.session_state.user is not None
uid = st.session_state.user["id"] if is_logged_in else None

if is_logged_in:
    current_user = db.get_user_profile(uid)
    st.session_state.user = current_user
    if st.session_state.viewing_profile_id is None:
        st.session_state.viewing_profile_id = uid
    rank_info = db.get_rank_info(current_user["xp"])
else:
    current_user = None
    rank_info = None

palette_list = db.get_palette(uid)
palette_map = {c["code"]: c for c in palette_list}
global_palette_map = db.get_global_palette_map(uid)

# --- CABEÇALHO SUPERIOR ---
if is_logged_in:
    h_c1, h_c2, h_c3 = st.columns([3.2, 2, 1])
    with h_c1:
        av_html = render_avatar_html(current_user, size=48)
        st.markdown(
            f"<div style='display:flex; align-items:center; gap:12px;'>"
            f"{av_html}"
            f"<div><h3 style='margin:0;'>{current_user['name']}</h3>"
            f"<span class='rank-pill'>{rank_info['icon']} {rank_info['title']} • Nível {rank_info['level']} ({current_user['xp']} XP)</span></div>"
            f"</div>",
            unsafe_allow_html=True
        )
    with h_c2:
        if rank_info["next_rank_xp"]:
            prog = min(1.0, current_user["xp"] / rank_info["next_rank_xp"])
            st.caption(f"Evolução de Patente: {current_user['xp']} / {rank_info['next_rank_xp']} XP")
            st.progress(prog)
        else:
            st.caption("Patente Máxima Alcançada! 👑")
            st.progress(1.0)
    with h_c3:
        if st.button("Sair da Conta", use_container_width=True):
            for key in ["user", "grid", "history", "last_click", "active_color_idx", "viewing_profile_id"]:
                st.session_state.pop(key, None)
            st.rerun()
else:
    g_c1, g_c2 = st.columns([3.5, 1.5])
    with g_c1:
        st.markdown(
            "<div class='guest-bar'>🎨 <strong>Hama Beads Studio (Modo Visitante)</strong> — Crie moldes e explore a galeria livremente. Crie uma conta para salvar, publicar e subir de patente!</div>",
            unsafe_allow_html=True
        )
    with g_c2:
        btn_txt = "Fechar Login" if st.session_state.show_auth_panel else "🔑 Entrar / Criar Conta"
        if st.button(btn_txt, type="primary", use_container_width=True):
            st.session_state.show_auth_panel = not st.session_state.show_auth_panel
            st.rerun()

# --- PAINEL TEMÁTICO DE LOGIN / CADASTRO ---
if not is_logged_in and st.session_state.show_auth_panel:
    col_l, col_m, col_r = st.columns([1, 1.6, 1])
    with col_m:
        st.markdown("""
            <div class="studio-banner" style="text-align:center;">
                <h2 style="margin:0; color:#FDE047;">✨ Bem-vindo ao Hama Beads Studio</h2>
                <p style="margin:6px 0 0 0; color:#E2E8F0; font-size:0.9rem;">
                    Salve seus projetos na nuvem, ganhe XP por cada arte publicada e suba no ranking de artesãos!
                </p>
            </div>
        """, unsafe_allow_html=True)

        t_in, t_up = st.tabs(["🔑 Entrar", "🚀 Criar Conta Gratuita"])
        with t_in:
            with st.form("login_form"):
                l_email = st.text_input("E-mail")
                l_pass = st.text_input("Senha", type="password")
                if st.form_submit_button("Entrar no Ateliê", type="primary", use_container_width=True):
                    user = db.authenticate_user(l_email, l_pass)
                    if user:
                        st.session_state.user = user
                        st.session_state.show_auth_panel = False
                        st.rerun()
                    else:
                        st.error("E-mail ou senha incorretos.")

        with t_up:
            with st.form("register_form"):
                r_name = st.text_input("Nome de Artesão ou Ateliê", placeholder="Ex: Pixel da Bia")
                r_email = st.text_input("E-mail")
                r_color = st.color_picker("Cor inicial do Avatar", "#8B5CF6")
                r_pass = st.text_input("Crie uma Senha (mín. 6 caracteres)", type="password")
                if st.form_submit_button("Criar Conta (+50 XP Bônus)", type="primary", use_container_width=True):
                    if not r_name.strip() or not r_email.strip() or len(r_pass) < 6:
                        st.error("Preencha todos os campos e use uma senha com pelo menos 6 caracteres.")
                    else:
                        ok, res = db.register_user(r_name, r_email, r_pass, r_color)
                        if ok:
                            st.session_state.user = res
                            st.session_state.show_auth_panel = False
                            st.rerun()
                        else:
                            st.error(res)
    st.divider()

# --- NAVEGAÇÃO PRINCIPAL ---
tab_studio, tab_community, tab_profile, tab_bom, tab_stock, tab_orders = st.tabs([
    "🎨 Estúdio & Editor",
    "🌐 Comunidade & Vitrine",
    "👤 Perfis & Missões",
    "📋 Lista de Materiais",
    "📦 Estoque & Paleta",
    "💰 Preços & Pedidos"
])

# ==============================================================================
# FRAGMENTO ISOLADO DO EDITOR (PINTURA ULTRA-RÁPIDA SEM RECARREGAR A PÁGINA)
# ==============================================================================
@st.fragment
def render_studio_workspace():
    col_tools, col_canvas = st.columns([1, 2.2])

    with col_tools:
        st.subheader("Converter Imagem")
        uploaded = st.file_uploader("Imagem (PNG, JPG)", type=["png", "jpg", "jpeg"])

        board_presets = {
            "1 Placa (até 29 pinos — chaveiro/imã)": 29,
            "2 Placas (até 58 pinos — peça média)": 58,
            "3 Placas (até 87 pinos — quadro grande)": 87,
            "4 Placas (até 116 pinos — painel máximo)": 116,
            "Personalizado (digitar pinos)": 0
        }
        selected_preset = st.selectbox("Tamanho da Placa (lado maior)", list(board_presets.keys()))

        if board_presets[selected_preset] == 0:
            max_pins = st.number_input("Limite do lado maior (pinos)", min_value=5, max_value=116, value=40)
        else:
            max_pins = board_presets[selected_preset]

        c_mode, c_bead = st.columns(2)
        img_type = c_mode.selectbox("Estilo da Arte", ["pixel", "photo"], format_func=lambda x: "Pixel Art" if x == "pixel" else "Foto / Ilustração")
        bead_size_mm = c_bead.selectbox("Tipo de Bead", [5.0, 2.5], format_func=lambda x: "Midi (5 mm)" if x == 5.0 else "Mini (2,5 mm)")

        remove_bg = st.checkbox("Remover fundo branco automaticamente", value=True)
        white_thresh = 240
        if remove_bg:
            white_thresh = st.slider("Sensibilidade do branco", 200, 255, 240)

        only_stock = False
        if is_logged_in:
            only_stock = st.checkbox("Usar apenas cores com saldo em estoque", value=False)

        if st.button("Converter para Grade", type="primary", disabled=(uploaded is None), use_container_width=True):
            active_palette = db.get_palette(uid, only_in_stock=only_stock)
            if not active_palette:
                st.error("Nenhuma cor disponível em estoque!")
            else:
                push_history()
                new_grid, w, h = img_proc.convert_image_to_grid(
                    uploaded,
                    max_pins,
                    active_palette,
                    img_type,
                    remove_white_bg=remove_bg,
                    white_threshold=white_thresh
                )
                st.session_state.grid = new_grid
                st.session_state.last_click = None
                if is_logged_in and not st.session_state.mission_grid_marked:
                    db.complete_daily_mission(uid, "create_grid")
                    st.session_state.mission_grid_marked = True
                st.success(f"Grade gerada: {w}×{h} pinos!")

        with st.expander("Nova Grade Vazia"):
            nw = st.number_input("Largura (pinos)", 5, 116, 29, key="nw")
            nh = st.number_input("Altura (pinos)", 5, 116, 29, key="nh")
            if st.button("Criar Grade Limpa", use_container_width=True):
                push_history()
                st.session_state.grid = [[None for _ in range(nw)] for _ in range(nh)]
                st.session_state.last_click = None

        st.divider()
        st.subheader("Pincel & Ferramentas")
        tool_mode = st.radio(
            "Ferramenta:",
            ["Pintar", "Apagar", "Balde (Preencher)", "Conta-gotas"],
            horizontal=True
        )

        color_labels = [f"{c['code']} - {c['name']}" for c in palette_list]
        selected_label = st.selectbox(
            "Cor selecionada",
            color_labels,
            index=min(st.session_state.active_color_idx, len(color_labels) - 1)
        )
        st.session_state.active_color_idx = color_labels.index(selected_label)
        selected_code = selected_label.split(" - ")[0]
        sel_info = palette_map[selected_code]

        st.markdown(
            f"<div style='background-color:rgb({sel_info['r']},{sel_info['g']},{sel_info['b']}); "
            f"height:28px; border-radius:6px; border:1px solid #888; margin-bottom:10px;'></div>",
            unsafe_allow_html=True
        )

        c_u1, c_u2 = st.columns(2)
        if c_u1.button("↩️ Desfazer", disabled=(len(st.session_state.history) == 0), use_container_width=True):
            st.session_state.grid = st.session_state.history.pop()
            st.session_state.last_click = None
            st.rerun(scope="fragment")

        view_style = c_u2.selectbox(
            "Visualização",
            ["beads", "squares"],
            format_func=lambda x: "Beads (Redondo)" if x == "beads" else "Quadrados",
            label_visibility="collapsed"
        )
        show_codes_canvas = st.checkbox("Mostrar códigos nas peças", value=False)

    with col_canvas:
        counts = gl.count_beads(st.session_state.grid)
        total_pieces = sum(counts.values())
        h_curr = len(st.session_state.grid)
        w_curr = len(st.session_state.grid[0])
        art_r, art_ic, art_xp = gl.calculate_art_difficulty(st.session_state.grid, palette_map)

        width_cm = (w_curr * bead_size_mm) / 10.0
        height_cm = (h_curr * bead_size_mm) / 10.0

        m1, m2, m3 = st.columns(3)
        m1.metric("Total de Peças", f"{total_pieces} beads", f"Grade: {w_curr} × {h_curr} pinos")
        m2.metric("Tamanho Real", f"{width_cm:.1f} × {height_cm:.1f} cm", f"Bead {'Midi' if bead_size_mm == 5.0 else 'Mini'}")
        m3.metric("Dificuldade", f"{art_ic} {art_r}", f"Vale +{art_xp} XP ao postar")

        zoom_mode = st.select_slider(
            "Zoom da Grade",
            options=["Ajustar à Tela", "Médio", "Detalhe"],
            value="Ajustar à Tela"
        )
        if zoom_mode == "Ajustar à Tela":
            cell_px = max(9, min(22, 560 // max(w_curr, h_curr, 1)))
        elif zoom_mode == "Médio":
            cell_px = max(13, min(26, 760 // max(w_curr, h_curr, 1)))
        else:
            cell_px = 24

        preview_img = gl.render_grid_image(
            st.session_state.grid,
            palette_map,
            mode=view_style,
            cell_size=cell_px,
            show_guides=True,
            show_codes=show_codes_canvas
        )

        coords = streamlit_image_coordinates(preview_img, key="interactive_board", use_column_width=False)

        if coords is not None:
            click_tuple = (coords["x"], coords["y"])
            if click_tuple != st.session_state.last_click:
                st.session_state.last_click = click_tuple
                gx = coords["x"] // cell_px
                gy = coords["y"] // cell_px

                if 0 <= gy < h_curr and 0 <= gx < w_curr:
                    if tool_mode == "Conta-gotas":
                        picked = st.session_state.grid[gy][gx]
                        if picked and picked in palette_map:
                            for idx, c in enumerate(palette_list):
                                if c["code"] == picked:
                                    st.session_state.active_color_idx = idx
                                    break
                            st.rerun(scope="fragment")
                    elif tool_mode == "Balde (Preencher)":
                        push_history()
                        if gl.flood_fill(st.session_state.grid, gx, gy, selected_code):
                            if is_logged_in and not st.session_state.mission_grid_marked:
                                db.complete_daily_mission(uid, "create_grid")
                                st.session_state.mission_grid_marked = True
                            st.rerun(scope="fragment")
                        else:
                            st.session_state.history.pop()
                    else:
                        new_val = selected_code if tool_mode == "Pintar" else None
                        if st.session_state.grid[gy][gx] != new_val:
                            push_history()
                            st.session_state.grid[gy][gx] = new_val
                            if is_logged_in and not st.session_state.mission_grid_marked:
                                db.complete_daily_mission(uid, "create_grid")