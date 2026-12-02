import base64
import copy
from datetime import datetime, timedelta
import io
import json
import extra_streamlit_components as stx
import pandas as pd
from PIL import Image
import streamlit as st
import streamlit.components.v1 as components
from streamlit_image_coordinates import streamlit_image_coordinates

import database as db
import grid_logic as gl
import image_processor as img_proc
import pricing

st.set_page_config(page_title="Hama Beads Studio", page_icon="🎨", layout="wide")


@st.cache_resource
def setup_database():
    db.init_db()


setup_database()

# --- ESTILIZAÇÃO VISUAL DARK & RESPONSIVA PARA CELULAR ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');

    :root {
        --bg-main: #0B0F19;
        --bg-surface: #131A2A;
        --bg-elevated: #1B2438;
        --border-subtle: rgba(148, 163, 184, 0.18);
        --accent-purple: #8B5CF6;
        --accent-pink: #EC4899;
        --accent-gold: #F59E0B;
        --text-primary: #F1F5F9;
        --text-muted: #94A3B8;
    }

    html, body, [class*="css"], .stApp {
        font-family: 'Inter', sans-serif;
        background-color: var(--bg-main);
        color: var(--text-primary);
    }

    h1, h2, h3 {
        font-family: 'Fredoka', sans-serif !important;
        color: var(--text-primary) !important;
    }

    img {
        max-width: 100% !important;
        height: auto !important;
    }

    iframe[title*="cookie_manager"] {
        height: 0px !important;
        min-height: 0px !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }

    .block-container {
        padding-top: 1.4rem !important;
        padding-bottom: 2.5rem !important;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: var(--bg-surface);
        padding: 6px;
        border-radius: 14px;
        border: 1px solid var(--border-subtle);
        overflow-x: auto;
        flex-wrap: nowrap !important;
        -webkit-overflow-scrolling: touch;
        scrollbar-width: none;
    }
    .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {
        display: none;
    }
    .stTabs [data-baseweb="tab"] {
        white-space: nowrap !important;
        border-radius: 10px !important;
        padding: 8px 14px !important;
        color: var(--text-muted) !important;
        font-weight: 600 !important;
        border: none !important;
        background-color: transparent !important;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(90deg, rgba(139, 92, 246, 0.28), rgba(236, 72, 153, 0.24)) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(139, 92, 246, 0.45) !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none !important;
    }

    [data-testid="stMetric"] {
        background-color: var(--bg-surface);
        border: 1px solid var(--border-subtle);
        border-radius: 14px;
        padding: 12px 16px;
    }
    [data-testid="stMetricLabel"] {
        color: var(--text-muted) !important;
    }

    [data-testid="stExpander"] {
        background-color: var(--bg-surface);
        border: 1px solid var(--border-subtle);
        border-radius: 12px;
    }

    .stButton > button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        transition: transform 0.12s ease, border-color 0.15s ease;
    }
    .stButton > button:active {
        transform: scale(0.98);
    }

    .studio-banner {
        background: linear-gradient(125deg, #1E1B4B 0%, #312E81 55%, #131A2A 100%);
        border: 1px solid rgba(139, 92, 246, 0.45);
        border-radius: 16px;
        padding: 18px 22px;
        color: #FFFFFF;
        margin-bottom: 14px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    .rank-pill {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.80rem;
        background: linear-gradient(90deg, #EC4899, #8B5CF6);
        color: #FFFFFF;
        margin-top: 3px;
    }
    .art-rank-tag {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 8px;
        font-weight: 700;
        font-size: 0.78rem;
        background-color: #F59E0B;
        color: #0B0F19;
    }
    .guest-bar {
        background: linear-gradient(90deg, #1D4ED8, #7C3AED);
        border: 1px solid rgba(196, 181, 253, 0.25);
        color: #FFFFFF;
        padding: 12px 16px;
        border-radius: 12px;
        margin-bottom: 10px;
        font-weight: 500;
        font-size: 0.92rem;
        line-height: 1.4;
    }
    .profile-header {
        background: linear-gradient(135deg, #131A2A 0%, #1E293B 100%);
        border: 1px solid rgba(139, 92, 246, 0.3);
        border-radius: 16px;
        padding: 20px;
        color: #FFFFFF;
        margin-bottom: 18px;
    }
    .assembly-card {
        background-color: var(--bg-surface);
        border: 1px solid var(--border-subtle);
        border-radius: 14px;
        padding: 16px;
    }
    .swatch-bar {
        height: 14px;
        border-radius: 6px;
        border: 1px solid rgba(148, 163, 184, 0.45);
        margin-bottom: 4px;
    }
    .swatch-active {
        height: 16px;
        border-radius: 6px;
        border: 2px solid #F59E0B;
        box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.35);
        margin-bottom: 4px;
    }

    @media (max-width: 768px) {
        .block-container {
            padding: 0.75rem 0.65rem 3rem 0.65rem !important;
        }
        h1 { font-size: 1.55rem !important; }
        h2 { font-size: 1.30rem !important; }
        h3 { font-size: 1.12rem !important; }

        .stButton > button {
            min-height: 42px !important;
            padding: 0.4rem 0.6rem !important;
            font-size: 0.88rem !important;
        }
        .stTabs [data-baseweb="tab"] {
            padding: 8px 12px !important;
            font-size: 0.86rem !important;
        }
        [data-testid="stMetric"] {
            padding: 10px 12px !important;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.25rem !important;
        }
        .studio-banner {
            padding: 14px 16px !important;
        }
        .guest-bar {
            font-size: 0.84rem !important;
            padding: 10px 12px !important;
        }
        .rank-pill {
            font-size: 0.74rem !important;
            padding: 3px 9px !important;
        }
        iframe[title*="streamlit_image_coordinates"] {
            max-width: 100% !important;
        }
    }
    </style>
""", unsafe_allow_html=True)

# --- INICIALIZAÇÃO DE ESTADO ---
if "user" not in st.session_state:
    st.session_state.user = None
if "auth_token" not in st.session_state:
    st.session_state.auth_token = None
if "pending_cookie_action" not in st.session_state:
    st.session_state.pending_cookie_action = None
if "logged_out_this_run" not in st.session_state:
    st.session_state.logged_out_this_run = False
if "show_auth_panel" not in st.session_state:
    st.session_state.show_auth_panel = False
if "grid" not in st.session_state:
    st.session_state.grid = [[None for _ in range(29)] for _ in range(29)]
if "history" not in st.session_state:
    st.session_state.history = []
if "redo_stack" not in st.session_state:
    st.session_state.redo_stack = []
if "last_click" not in st.session_state:
    st.session_state.last_click = None
if "pending_color_code" not in st.session_state:
    st.session_state.pending_color_code = None
if "viewing_profile_id" not in st.session_state:
    st.session_state.viewing_profile_id = None
if "viewed_posts_session" not in st.session_state:
    st.session_state.viewed_posts_session = set()
if "mission_grid_marked" not in st.session_state:
    st.session_state.mission_grid_marked = False
if "assembly_completed_codes" not in st.session_state:
    st.session_state.assembly_completed_codes = set()
if "assembly_color_idx" not in st.session_state:
    st.session_state.assembly_color_idx = 0
if "assembly_source_key" not in st.session_state:
    st.session_state.assembly_source_key = "studio_live"
if "assembly_dim_other_colors" not in st.session_state:
    st.session_state.assembly_dim_other_colors = True
if "quick_profile_user_id" not in st.session_state:
    st.session_state.quick_profile_user_id = None

# --- LOGIN PERSISTENTE VIA COOKIE + TOKEN NO BANCO ---
COOKIE_NAME = "hama_session_token"
cookie_manager = stx.CookieManager(key="hama_cookie_mgr")
all_cookies = cookie_manager.get_all() or {}
saved_cookie_token = all_cookies.get(COOKIE_NAME)

if st.session_state.pending_cookie_action is not None:
    action, token_val = st.session_state.pending_cookie_action
    st.session_state.pending_cookie_action = None
    if action == "set" and token_val:
        cookie_manager.set(
            COOKIE_NAME,
            token_val,
            expires_at=datetime.now() + timedelta(days=30),
            key="set_hama_cookie",
        )
    elif action == "delete" and COOKIE_NAME in all_cookies:
        try:
            cookie_manager.delete(COOKIE_NAME, key="del_hama_cookie")
        except Exception:
            pass

if (
    st.session_state.user is None
    and not st.session_state.logged_out_this_run
    and saved_cookie_token
):
    restored_user = db.get_user_by_session_token(saved_cookie_token)
    if restored_user:
        st.session_state.user = restored_user
        st.session_state.auth_token = saved_cookie_token
        st.rerun()
    else:
        st.session_state.pending_cookie_action = ("delete", None)
        st.session_state.logged_out_this_run = True
        st.rerun()

qp = st.query_params
if "perfil" in qp and st.session_state.viewing_profile_id is None:
    try:
        st.session_state.viewing_profile_id = int(qp["perfil"])
    except ValueError:
        pass


def render_ad_slot(slot_name="header_slot", height=95):
    """
    Renderiza espaços de anúncio/afiliados/parceiros configurados via st.secrets["ADS_CONFIG"].
    """
    try:
        ads_cfg = st.secrets.get("ADS_CONFIG", {})
    except Exception:
        ads_cfg = {}

    if not ads_cfg or not ads_cfg.get("enabled", False):
        return

    slot_cfg = ads_cfg.get(slot_name, {})
    if not slot_cfg or not slot_cfg.get("active", False):
        return

    raw_html = str(slot_cfg.get("html", "") or "").strip()
    if raw_html:
        components.html(raw_html, height=height, scrolling=False)
        return

    badge = str(slot_cfg.get("badge", "Patrocinado") or "Patrocinado")
    title = str(slot_cfg.get("title", "Oferta de Materiais Hama Beads") or "Oferta de Materiais Hama Beads")
    text = str(slot_cfg.get("text", "Kits de beads, placas, pinças e argolas com condições especiais.") or "")
    cta_label = str(slot_cfg.get("cta_label", "Ver oferta") or "Ver oferta")
    cta_url = str(slot_cfg.get("cta_url", "") or "").strip()

    cta_html = ""
    if cta_url.startswith(("http://", "https://")):
        cta_html = (
            f"<a href='{cta_url}' target='_blank' rel='noopener noreferrer nofollow' "
            f"style='background:#F59E0B; color:#0B0F19; padding:8px 14px; border-radius:9px; "
            f"text-decoration:none; font-weight:700; font-size:0.85rem; white-space:nowrap;'>{cta_label}</a>"
        )

    st.markdown(
        f"""
        <div style="
            background: linear-gradient(90deg, rgba(19,26,42,0.96), rgba(49,46,129,0.68));
            border: 1px dashed rgba(245, 158, 11, 0.55);
            border-radius: 12px;
            padding: 11px 16px;
            margin: 8px 0 14px 0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            flex-wrap: wrap;
        ">
            <div style="min-width: 220px; flex: 1;">
                <span style="
                    background: rgba(245, 158, 11, 0.18);
                    color: #FCD34D;
                    border: 1px solid rgba(245, 158, 11, 0.4);
                    font-size: 0.70rem;
                    font-weight: 700;
                    padding: 2px 7px;
                    border-radius: 999px;
                    text-transform: uppercase;
                ">{badge}</span>
                <strong style="color:#F8FAFC; margin-left:8px; font-size:0.95rem;">{title}</strong>
                <div style="color:#CBD5E1; font-size:0.84rem; margin-top:3px;">{text}</div>
            </div>
            <div>{cta_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def get_grid_dims(grid):
    h = len(grid) if grid else 0
    w = len(grid[0]) if h > 0 and grid[0] else 0
    return w, h


def push_history(clear_redo=True):
    st.session_state.history.append(copy.deepcopy(st.session_state.grid))
    if len(st.session_state.history) > 25:
        st.session_state.history.pop(0)
    if clear_redo:
        st.session_state.redo_stack.clear()


def reset_assembly_progress():
    st.session_state.assembly_completed_codes = set()
    st.session_state.assembly_color_idx = 0


def _get_assembly_candidates(user_id):
    """
    Retorna fontes de grade disponíveis para montagem cor por cor sem exigir
    substituir o rascunho ativo no Estúdio.
    """
    candidates = []
    live_grid = st.session_state.get("grid") or []
    if gl.count_beads(live_grid):
        candidates.append({
            "key": "studio_live",
            "label": "🎨 Rascunho Atual do Estúdio",
            "grid": live_grid,
            "meta": "Grade aberta no editor",
        })

    if user_id is not None:
        try:
            for p in db.get_projects(user_id):
                p_grid = p.get("grid") or []
                if gl.count_beads(p_grid):
                    candidates.append({
                        "key": f"proj_{p['id']}",
                        "label": f"📁 Projeto Salvo: {p['name']} ({p['width']}×{p['height']})",
                        "grid": p_grid,
                        "meta": f"Preço ref.: R$ {float(p.get('estimated_price') or 0.0):.2f}",
                    })
        except Exception:
            pass

        try:
            for o in db.get_orders(user_id):
                raw_gj = o.get("grid_json")
                if raw_gj:
                    try:
                        o_grid = json.loads(raw_gj)
                    except Exception:
                        o_grid = []
                    if gl.count_beads(o_grid):
                        proj_title = o.get("project_name") or "Molde do pedido"
                        candidates.append({
                            "key": f"order_{o['id']}",
                            "label": f"📦 Pedido #{o['id']} — {o['client_name']} ({proj_title})",
                            "grid": o_grid,
                            "meta": f"Status: {o.get('status', 'Pendente')}",
                        })
        except Exception:
            pass

    return candidates


def _get_avatar_art_sources(user_id):
    """
    Retorna opções de arte já existentes (rascunho, projetos salvos e postagens do usuário)
    para usar como foto de perfil sem depender de subir arquivo externo.
    """
    options = []
    live_grid = st.session_state.get("grid") or []
    if gl.count_beads(live_grid):
        options.append({
            "id": "live_studio",
            "label": "🎨 Arte atual no Estúdio",
            "grid": live_grid,
        })

    if user_id is not None:
        try:
            for p in db.get_projects(user_id):
                p_grid = p.get("grid") or []
                if gl.count_beads(p_grid):
                    options.append({
                        "id": f"proj_{p['id']}",
                        "label": f"📁 Projeto salvo: {p['name']}",
                        "grid": p_grid,
                    })
        except Exception:
            pass

        try:
            for post in db.get_community_posts(user_id, author_id=user_id):
                post_grid = post.get("grid") or []
                if gl.count_beads(post_grid):
                    options.append({
                        "id": f"post_{post['id']}",
                        "label": f"🌟 Publicação: {post['title']}",
                        "grid": post_grid,
                    })
        except Exception:
            pass

    return options


def _render_quick_profile_card(target_user_id):
    target = db.get_user_profile(target_user_id)
    if not target:
        st.info("Perfil não encontrado.")
        return

    t_rank = db.get_rank_info(target["xp"])
    av_html = render_avatar_html(target, size=64)
    st.markdown(
        f"<div style='display:flex; align-items:center; gap:14px; margin-bottom:10px;'>"
        f"{av_html}"
        f"<div><h3 style='margin:0;'>{target['name']}</h3>"
        f"<span class='rank-pill'>{t_rank['icon']} {t_rank['title']} • Nível {t_rank['level']} • {target['xp']} XP</span>"
        f"<p style='margin:6px 0 0 0; color:#CBD5E1; font-size:0.9rem;'>{target.get('bio') or 'Sem bio cadastrada.'}</p>"
        f"</div></div>",
        unsafe_allow_html=True,
    )

    t_posts = db.get_community_posts(uid, author_id=target["id"])
    st.caption(f"🖼️ Trabalhos publicados: **{len(t_posts)}**")
    if t_posts:
        prev_cols = st.columns(min(2, len(t_posts)))
        for idx, up in enumerate(t_posts[:2]):
            with prev_cols[idx]:
                st.image(gl.render_showcase_image(up["grid"], global_palette_map, max_dim=260), use_container_width=True)
                st.caption(f"**{up['title']}** • ❤️ {up['likes_count']}")
                if st.button("📥 Usar Molde", key=f"qp_imp_{target['id']}_{up['id']}", use_container_width=True):
                    push_history()
                    st.session_state.grid = up["grid"]
                    st.session_state.last_click = None
                    reset_assembly_progress()
                    st.toast(f"Molde '{up['title']}' carregado no Estúdio!")


if hasattr(st, "dialog"):
    @st.dialog("👤 Perfil do Artesão")
    def show_profile_dialog(target_user_id):
        _render_quick_profile_card(target_user_id)
        if st.button("Fechar", key=f"close_dlg_{target_user_id}", use_container_width=True):
            st.session_state.quick_profile_user_id = None
            st.rerun()


def hex_to_rgb(hex_str):
    hex_str = (hex_str or "#000000").lstrip("#")
    if len(hex_str) != 6:
        return (128, 128, 128)
    return tuple(int(hex_str[i:i + 2], 16) for i in (0, 2, 4))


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
            f"style='width:{size}px; height:{size}px; border-radius:50%; object-fit:cover; border:2px solid #8B5CF6; flex-shrink:0;' />"
        )
    letter = user_obj["name"][0].upper() if user_obj.get("name") else "A"
    bg = user_obj.get("avatar_color") or "#8B5CF6"
    return (
        f"<div style='width:{size}px; height:{size}px; border-radius:50%; background:{bg}; "
        f"display:flex; align-items:center; justify-content:center; font-size:{size // 2}px; "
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
    if current_user is None:
        st.session_state.user = None
        is_logged_in = False
        uid = None
        rank_info = None
    else:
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


def get_color_info(code, prefer_local=True):
    if prefer_local and code in palette_map:
        return palette_map[code]
    if code in global_palette_map:
        return global_palette_map[code]
    return {"code": code, "name": "Cor externa", "r": 148, "g": 163, "b": 184, "stock": 0, "min_stock": 0}


# --- CABEÇALHO SUPERIOR ---
if is_logged_in:
    h_c1, h_c2, h_c3 = st.columns([3.2, 2, 1])
    with h_c1:
        av_html = render_avatar_html(current_user, size=48)
        st.markdown(
            f"<div style='display:flex; align-items:center; gap:12px; flex-wrap:wrap;'>"
            f"{av_html}"
            f"<div><h3 style='margin:0;'>{current_user['name']}</h3>"
            f"<span class='rank-pill'>{rank_info['icon']} {rank_info['title']} • Nível {rank_info['level']} ({current_user['xp']} XP)</span></div>"
            f"</div>",
            unsafe_allow_html=True,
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
            if st.session_state.get("auth_token"):
                db.delete_session_token(st.session_state.auth_token)
            if saved_cookie_token:
                db.delete_session_token(saved_cookie_token)

            for key in [
                "user", "auth_token", "grid", "history", "redo_stack", "last_click",
                "pending_color_code", "selected_color_label", "viewing_profile_id",
                "assembly_completed_codes", "assembly_color_idx", "mission_grid_marked",
            ]:
                st.session_state.pop(key, None)

            st.session_state.pending_cookie_action = ("delete", None)
            st.session_state.logged_out_this_run = True
            st.rerun()
else:
    g_c1, g_c2 = st.columns([3.5, 1.5])
    with g_c1:
        st.markdown(
            "<div class='guest-bar'>🎨 <strong>Hama Beads Studio (Modo Visitante)</strong> — Crie moldes e explore a galeria livremente. Entre ou crie uma conta para salvar, publicar e subir de patente!</div>",
            unsafe_allow_html=True,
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
                l_remember = st.checkbox("Manter conectado por 30 dias", value=True)
                if st.form_submit_button("Entrar no Ateliê", type="primary", use_container_width=True):
                    user = db.authenticate_user(l_email, l_pass)
                    if user:
                        st.session_state.user = user
                        st.session_state.show_auth_panel = False
                        st.session_state.logged_out_this_run = False
                        if l_remember:
                            token = db.create_session_token(user["id"], days=30)
                            st.session_state.auth_token = token
                            st.session_state.pending_cookie_action = ("set", token)
                        st.rerun()
                    else:
                        st.error("E-mail ou senha incorretos.")

        with t_up:
            with st.form("register_form"):
                r_name = st.text_input("Nome de Artesão ou Ateliê", placeholder="Ex: Pixel da Bia")
                r_email = st.text_input("E-mail")
                r_color = st.color_picker("Cor inicial do Avatar", "#8B5CF6")
                r_pass = st.text_input("Crie uma Senha (mín. 6 caracteres)", type="password")
                r_remember = st.checkbox("Manter conectado por 30 dias", value=True)
                if st.form_submit_button("Criar Conta (+50 XP Bônus)", type="primary", use_container_width=True):
                    if not r_name.strip() or not r_email.strip() or len(r_pass) < 6:
                        st.error("Preencha todos os campos e use uma senha com pelo menos 6 caracteres.")
                    else:
                        ok, res = db.register_user(r_name, r_email, r_pass, r_color)
                        if ok:
                            st.session_state.user = res
                            st.session_state.show_auth_panel = False
                            st.session_state.logged_out_this_run = False
                            if r_remember:
                                token = db.create_session_token(res["id"], days=30)
                                st.session_state.auth_token = token
                                st.session_state.pending_cookie_action = ("set", token)
                            st.rerun()
                        else:
                            st.error(res)
    st.divider()

render_ad_slot("header_slot", height=95)

# --- NAVEGAÇÃO PRINCIPAL ---
tab_studio, tab_community, tab_profile, tab_bom, tab_stock, tab_orders = st.tabs([
    "🎨 Estúdio & Editor",
    "🌐 Comunidade & Vitrine",
    "👤 Perfis & Missões",
    "📋 Lista de Materiais",
    "📦 Estoque & Paleta",
    "💰 Preços & Pedidos",
])


@st.fragment
def render_studio_workspace():
    if not palette_list:
        st.error("Nenhuma cor disponível na paleta.")
        return

    color_labels = [f"{c['code']} - {c['name']}" for c in palette_list]
    code_to_label = {c["code"]: f"{c['code']} - {c['name']}" for c in palette_list}

    if st.session_state.pending_color_code in code_to_label:
        st.session_state.selected_color_label = code_to_label[st.session_state.pending_color_code]
        st.session_state.pending_color_code = None

    if "selected_color_label" not in st.session_state or st.session_state.selected_color_label not in color_labels:
        st.session_state.selected_color_label = color_labels[0]

    col_tools, col_canvas = st.columns([1.05, 2.15])

    with col_tools:
        st.subheader("Converter Imagem")
        uploaded = st.file_uploader("Imagem (PNG, JPG)", type=["png", "jpg", "jpeg"])

        board_presets = {
            "1 Placa (até 29 pinos — chaveiro/imã)": 29,
            "2 Placas (até 58 pinos — peça média)": 58,
            "3 Placas (até 87 pinos — quadro grande)": 87,
            "4 Placas (até 116 pinos — painel máximo)": 116,
            "Personalizado (digitar pinos)": 0,
        }
        selected_preset = st.selectbox("Tamanho da Placa (lado maior)", list(board_presets.keys()))

        if board_presets[selected_preset] == 0:
            max_pins = st.number_input("Limite do lado maior (pinos)", min_value=5, max_value=116, value=40)
        else:
            max_pins = board_presets[selected_preset]

        c_mode, c_bead = st.columns(2)
        img_type = c_mode.selectbox(
            "Estilo da Arte",
            ["pixel", "photo"],
            format_func=lambda x: "Pixel Art" if x == "pixel" else "Foto / Ilustração",
        )
        bead_size_mm = c_bead.selectbox(
            "Tipo de Bead",
            [5.0, 2.5],
            format_func=lambda x: "Midi (5 mm)" if x == 5.0 else "Mini (2,5 mm)",
        )

        max_colors = st.slider(
            "Reduzir número de cores (0 = sem limite)",
            min_value=0,
            max_value=24,
            value=0,
            help="Ideal para fotos e ilustrações: agrupa tons parecidos e economiza cores de beads.",
        )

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
                    white_threshold=white_thresh,
                    max_colors=max_colors,
                )
                st.session_state.grid = new_grid
                st.session_state.last_click = None
                reset_assembly_progress()
                if is_logged_in and not st.session_state.mission_grid_marked:
                    db.complete_daily_mission(uid, "create_grid")
                    st.session_state.mission_grid_marked = True
                used_n = len(gl.count_beads(new_grid))
                st.success(f"Grade gerada: {w}×{h} pinos com {used_n} cor(es)!")

        with st.expander("Nova Grade Vazia"):
            nw = st.number_input("Largura (pinos)", 5, 116, 29, key="nw")
            nh = st.number_input("Altura (pinos)", 5, 116, 29, key="nh")
            if st.button("Criar Grade Limpa", use_container_width=True):
                push_history()
                st.session_state.grid = [[None for _ in range(nw)] for _ in range(nh)]
                st.session_state.last_click = None
                reset_assembly_progress()
                st.rerun(scope="fragment")

        st.divider()
        st.subheader("Pincel & Transformações")
        tool_mode = st.radio(
            "Ferramenta:",
            ["Pintar", "Apagar", "Balde (Preencher)", "Conta-gotas"],
            horizontal=True,
        )

        selected_label = st.selectbox(
            "Cor ativa",
            color_labels,
            key="selected_color_label",
        )
        selected_code = selected_label.split(" - ", 1)[0]
        sel_info = get_color_info(selected_code, prefer_local=True)

        st.markdown(
            f"<div style='background-color:rgb({sel_info['r']},{sel_info['g']},{sel_info['b']}); "
            f"height:28px; border-radius:8px; border:1px solid rgba(255,255,255,0.28); margin-bottom:10px;'></div>",
            unsafe_allow_html=True,
        )

        counts_now = gl.count_beads(st.session_state.grid)
        if counts_now:
            st.caption("🎨 Paleta rápida — Cores desta arte (1 clique):")
            art_codes = [code for code, _ in sorted(counts_now.items(), key=lambda x: -x[1])][:12]
            cols_per_row = 4
            for row_start in range(0, len(art_codes), cols_per_row):
                row_slice = art_codes[row_start:row_start + cols_per_row]
                sw_cols = st.columns(cols_per_row)
                for idx, code in enumerate(row_slice):
                    c_info = get_color_info(code, prefer_local=True)
                    is_active = (code == selected_code)
                    bar_cls = "swatch-active" if is_active else "swatch-bar"
                    with sw_cols[idx]:
                        st.markdown(
                            f"<div class='{bar_cls}' style='background:rgb({c_info['r']},{c_info['g']},{c_info['b']});'></div>",
                            unsafe_allow_html=True,
                        )
                        btn_lbl = f"✓ {code}" if is_active else code
                        if st.button(btn_lbl, key=f"qart_{code}", use_container_width=True, help=c_info["name"]):
                            st.session_state.pending_color_code = code
                            st.rerun(scope="fragment")

        with st.expander("⚡ Acesso rápido — Primeiras cores da paleta", expanded=(not bool(counts_now))):
            quick_codes = [c["code"] for c in palette_list[:12]]
            for row_start in range(0, len(quick_codes), 4):
                row_slice = quick_codes[row_start:row_start + 4]
                sw_cols = st.columns(4)
                for idx, code in enumerate(row_slice):
                    c_info = get_color_info(code, prefer_local=True)
                    is_active = (code == selected_code)
                    bar_cls = "swatch-active" if is_active else "swatch-bar"
                    with sw_cols[idx]:
                        st.markdown(
                            f"<div class='{bar_cls}' style='background:rgb({c_info['r']},{c_info['g']},{c_info['b']});'></div>",
                            unsafe_allow_html=True,
                        )
                        btn_lbl = f"✓ {code}" if is_active else code
                        if st.button(btn_lbl, key=f"qbase_{code}", use_container_width=True, help=c_info["name"]):
                            st.session_state.pending_color_code = code
                            st.rerun(scope="fragment")

        t1, t2, t3, t4, t5 = st.columns(5)
        if t1.button("↩️", help="Desfazer", disabled=(len(st.session_state.history) == 0), use_container_width=True):
            st.session_state.redo_stack.append(copy.deepcopy(st.session_state.grid))
            st.session_state.grid = st.session_state.history.pop()
            st.session_state.last_click = None
            st.rerun(scope="fragment")

        if t2.button("↪️", help="Refazer", disabled=(len(st.session_state.redo_stack) == 0), use_container_width=True):
            push_history(clear_redo=False)
            st.session_state.grid = st.session_state.redo_stack.pop()
            st.session_state.last_click = None
            st.rerun(scope="fragment")

        if t3.button("↔️", help="Espelhar Horizontalmente", use_container_width=True):
            push_history()
            st.session_state.grid = gl.flip_grid_horizontal(st.session_state.grid)
            st.session_state.last_click = None
            st.rerun(scope="fragment")

        if t4.button("↕️", help="Espelhar Verticalmente", use_container_width=True):
            push_history()
            st.session_state.grid = gl.flip_grid_vertical(st.session_state.grid)
            st.session_state.last_click = None
            st.rerun(scope="fragment")

        if t5.button("🔄", help="Girar 90° no sentido horário", use_container_width=True):
            push_history()
            st.session_state.grid = gl.rotate_grid_90(st.session_state.grid)
            st.session_state.last_click = None
            st.rerun(scope="fragment")

        c_v1, c_v2 = st.columns([1.2, 1])
        view_style = c_v1.selectbox(
            "Visualização",
            ["beads", "squares"],
            format_func=lambda x: "Beads (Redondo)" if x == "beads" else "Quadrados",
            label_visibility="collapsed",
        )
        show_codes_canvas = c_v2.checkbox("Códigos", value=False)

    with col_canvas:
        counts = gl.count_beads(st.session_state.grid)
        total_pieces = sum(counts.values())
        w_curr, h_curr = get_grid_dims(st.session_state.grid)
        art_r, art_ic, art_xp = gl.calculate_art_difficulty(st.session_state.grid, palette_map)

        width_cm = (w_curr * bead_size_mm) / 10.0
        height_cm = (h_curr * bead_size_mm) / 10.0

        m1, m2, m3 = st.columns(3)
        m1.metric("Total de Peças", f"{total_pieces} beads", f"{len(counts)} cor(es) • {w_curr}×{h_curr}")
        m2.metric("Tamanho Real", f"{width_cm:.1f} × {height_cm:.1f} cm", f"Bead {'Midi' if bead_size_mm == 5.0 else 'Mini'}")
        m3.metric("Dificuldade", f"{art_ic} {art_r}", f"Vale +{art_xp} XP ao postar")

        zoom_mode = st.select_slider(
            "Zoom da Grade",
            options=["Celular", "Ajustar à Tela", "Médio", "Detalhe"],
            value="Ajustar à Tela",
            help="No celular, selecione 'Celular' para caber certinho na tela sem cortar.",
        )
        if zoom_mode == "Celular":
            cell_px = max(8, min(18, 330 // max(w_curr, h_curr, 1)))
        elif zoom_mode == "Ajustar à Tela":
            cell_px = max(9, min(22, 560 // max(w_curr, h_curr, 1)))
        elif zoom_mode == "Médio":
            cell_px = max(13, min(26, 760 // max(w_curr, h_curr, 1)))
        else:
            cell_px = 24

        preview_img = gl.render_grid_image(
            st.session_state.grid,
            global_palette_map,
            mode=view_style,
            cell_size=cell_px,
            show_guides=True,
            show_codes=show_codes_canvas,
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
                        if picked:
                            st.session_state.pending_color_code = picked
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
                                st.session_state.mission_grid_marked = True
                            st.rerun(scope="fragment")


@st.fragment
def render_assembly_mode():
    candidates = _get_assembly_candidates(uid if is_logged_in else None)
    if not candidates:
        st.info("Nenhuma arte disponível para montagem ainda. Crie uma grade no Estúdio ou abra um projeto salvo.")
        return

    cand_keys = [c["key"] for c in candidates]
    if st.session_state.assembly_source_key not in cand_keys:
        st.session_state.assembly_source_key = cand_keys[0]

    src_col1, src_col2 = st.columns([2.2, 1.3])
    with src_col1:
        current_cand_idx = cand_keys.index(st.session_state.assembly_source_key)
        chosen_cand_label = st.selectbox(
            "Fonte da arte para montagem cor por cor",
            [c["label"] for c in candidates],
            index=current_cand_idx,
            help="Monte direto um projeto salvo ou pedido sem precisar salvar ou perder seu rascunho atual.",
        )
        chosen_cand = candidates[[c["label"] for c in candidates].index(chosen_cand_label)]
        if chosen_cand["key"] != st.session_state.assembly_source_key:
            st.session_state.assembly_source_key = chosen_cand["key"]
            reset_assembly_progress()
            st.rerun(scope="fragment")
    with src_col2:
        st.caption(chosen_cand["meta"])
        if chosen_cand["key"] != "studio_live":
            if st.button("🎨 Copiar para o Estúdio", key="asm_copy_studio", use_container_width=True):
                push_history()
                st.session_state.grid = copy.deepcopy(chosen_cand["grid"])
                st.session_state.last_click = None
                st.toast("Arte copiada para o Estúdio!")

    target_grid = chosen_cand["grid"]
    counts = gl.count_beads(target_grid)
    if not counts:
        st.info("A grade selecionada não possui beads.")
        return

    ordered_colors = sorted(counts.items(), key=lambda x: (-x[1], x[0]))
    ordered_codes = [c for c, _ in ordered_colors]

    st.session_state.assembly_completed_codes &= set(ordered_codes)

    if st.session_state.assembly_color_idx >= len(ordered_codes):
        st.session_state.assembly_color_idx = 0

    total_beads = sum(counts.values())
    done_beads = sum(qty for code, qty in ordered_colors if code in st.session_state.assembly_completed_codes)
    remaining_beads = max(0, total_beads - done_beads)
    done_colors = len(st.session_state.assembly_completed_codes)
    pct_beads = done_beads / total_beads if total_beads > 0 else 0.0

    p1, p2, p3, p4 = st.columns([2.1, 1.1, 1.1, 0.9])
    with p1:
        st.caption(
            f"Progresso: **{done_beads}/{total_beads} beads** ({int(pct_beads * 100)}%) • "
            f"Restam **{remaining_beads}** • **{done_colors}/{len(ordered_codes)} cores**"
        )
        st.progress(pct_beads)
    with p2:
        mirror_for_ironing = st.checkbox(
            "Espelhar guia (ferro)",
            value=False,
            help="Útil ao montar na placa para passar com ferro e papel manteiga.",
        )
    with p3:
        dim_others = st.checkbox(
            "Escurecer outras cores",
            value=st.session_state.assembly_dim_other_colors,
            help="Reduz o destaque visual das cores que não são a cor ativa.",
        )
        st.session_state.assembly_dim_other_colors = dim_others
    with p4:
        if st.button("🔄 Reiniciar", use_container_width=True):
            reset_assembly_progress()
            st.rerun(scope="fragment")

    st.divider()

    nav_left, nav_mid, nav_right = st.columns([1, 2.4, 1])
    with nav_left:
        if st.button("⬅️ Cor Anterior", use_container_width=True, disabled=(st.session_state.assembly_color_idx == 0)):
            st.session_state.assembly_color_idx -= 1
            st.rerun(scope="fragment")
    with nav_right:
        if st.button("Próxima Cor ➡️", use_container_width=True, disabled=(st.session_state.assembly_color_idx >= len(ordered_codes) - 1)):
            st.session_state.assembly_color_idx += 1
            st.rerun(scope="fragment")

    with nav_mid:
        step_labels = []
        for idx, (code, qty) in enumerate(ordered_colors):
            info = get_color_info(code, prefer_local=True)
            mark = "✅ " if code in st.session_state.assembly_completed_codes else ""
            step_labels.append(f"{mark}Passo {idx + 1}/{len(ordered_colors)} — {code} ({info['name']}) • {qty} beads")

        chosen_step = st.selectbox(
            "Selecionar cor da montagem",
            step_labels,
            index=st.session_state.assembly_color_idx,
            label_visibility="collapsed",
        )
        new_idx = step_labels.index(chosen_step)
        if new_idx != st.session_state.assembly_color_idx:
            st.session_state.assembly_color_idx = new_idx
            st.rerun(scope="fragment")

    active_code, active_qty = ordered_colors[st.session_state.assembly_color_idx]
    active_info = get_color_info(active_code, prefer_local=True)
    is_done = active_code in st.session_state.assembly_completed_codes
    stock_note = ""
    if is_logged_in:
        avail = int(active_info.get("stock", 0))
        stock_note = f"<br><span style='font-size:0.86rem; color:#94A3B8;'>Estoque: <strong>{avail}</strong> beads</span>"

    c_info_col, c_board_col = st.columns([1, 2.2])
    with c_info_col:
        st.markdown(
            f"<div class='assembly-card'>"
            f"<div style='background:rgb({active_info['r']},{active_info['g']},{active_info['b']}); "
            f"height:64px; border-radius:10px; border:2px solid rgba(255,255,255,0.28); margin-bottom:12px;'></div>"
            f"<h3 style='margin:0;'>{active_code} — {active_info['name']}</h3>"
            f"<p style='font-size:1.08rem; margin:6px 0 0 0; color:#E2E8F0;'>Coloque <strong>{active_qty} beads</strong> nas posições destacadas em amarelo.</p>"
            f"{stock_note}"
            f"</div>",
            unsafe_allow_html=True,
        )
        st.write("")
        toggle_label = "✅ Cor concluída! (Clique para desmarcar)" if is_done else "☑️ Marcar cor como concluída e avançar"
        if st.button(toggle_label, type=("secondary" if is_done else "primary"), use_container_width=True):
            if is_done:
                st.session_state.assembly_completed_codes.discard(active_code)
            else:
                st.session_state.assembly_completed_codes.add(active_code)
                if st.session_state.assembly_color_idx < len(ordered_codes) - 1:
                    st.session_state.assembly_color_idx += 1
            st.rerun(scope="fragment")

        st.divider()
        st.caption("Resumo das cores:")
        for idx, (code, qty) in enumerate(ordered_colors):
            info = get_color_info(code, prefer_local=True)
            icon = "✅" if code in st.session_state.assembly_completed_codes else ("👉" if idx == st.session_state.assembly_color_idx else "⬜")
            st.markdown(f"{icon} **{code}** ({info['name']}) — `{qty}x`")

    with c_board_col:
        display_grid = gl.flip_grid_horizontal(target_grid) if mirror_for_ironing else target_grid
        w_g, h_g = get_grid_dims(display_grid)
        cell_px = max(12, min(24, 620 // max(w_g, h_g, 1)))

        guided_img = gl.render_grid_image(
            display_grid,
            global_palette_map,
            mode="beads",
            cell_size=cell_px,
            show_guides=True,
            show_codes=False,
            highlight_code=active_code,
            completed_codes=(st.session_state.assembly_completed_codes if st.session_state.assembly_dim_other_colors else set()),
        )
        st.image(guided_img, use_container_width=True)


with tab_studio:
    render_studio_workspace()

with tab_community:
    f_col1, f_col2, f_col3 = st.columns([2, 1.2, 1.3])
    with f_col1:
        st.subheader("🌟 Vitrine da Comunidade")
    with f_col2:
        sort_choice = st.selectbox(
            "Ordenar por",
            ["recent", "likes", "views"],
            format_func=lambda x: {"recent": "🕒 Mais Recentes", "likes": "❤️ Mais Curtidos", "views": "👁️ Mais Vistos"}[x],
            label_visibility="collapsed",
        )
    with f_col3:
        with st.popover("📤 Publicar Arte ou Projeto", use_container_width=True):
            if not is_logged_in:
                require_login_prompt("publicar suas artes na Comunidade")
            else:
                user_saved_projects = db.get_projects(uid)
                pub_sources = {"🎨 Grade atual do Estúdio": st.session_state.grid}
                for sp in user_saved_projects:
                    if gl.count_beads(sp.get("grid") or []):
                        pub_sources[f"📁 Projeto salvo: {sp['name']}"] = sp["grid"]

                chosen_pub_src = st.selectbox("Origem da arte", list(pub_sources.keys()), key="pub_src_sel")
                pub_grid = pub_sources[chosen_pub_src]
                art_rank, rank_icon, xp_rew = gl.calculate_art_difficulty(pub_grid, palette_map)
                st.markdown(f"**Dificuldade detectada:** `{rank_icon} {art_rank}` (**+{xp_rew} XP**)")
                with st.form("publish_post_form"):
                    default_title = chosen_pub_src.split(": ", 1)[1] if ": " in chosen_pub_src else ""
                    post_title = st.text_input("Título da Arte", value=default_title, placeholder="Ex: Scooby-Doo Pixel Art")
                    post_desc = st.text_area("Descrição / Dicas", placeholder="Feito com 2 placas Midi, passado com papel manteiga...")
                    if st.form_submit_button(f"Publicar Agora (+{xp_rew} XP)", type="primary", use_container_width=True):
                        total_b = sum(gl.count_beads(pub_grid).values())
                        if not post_title.strip():
                            st.error("Dê um título para a sua publicação.")
                        elif total_b == 0:
                            st.error("A origem escolhida está vazia! Crie ou selecione um projeto com beads.")
                        else:
                            w_g, h_g = get_grid_dims(pub_grid)
                            db.publish_community_post(uid, post_title, post_desc, w_g, h_g, pub_grid, art_rank, xp_rew)
                            st.success(f"Publicado! Você ganhou +{xp_rew} XP!")
                            st.rerun()

    posts = db.get_community_posts(uid, order_by=sort_choice)

    unseen_ids = [p["id"] for p in posts if p["id"] not in st.session_state.viewed_posts_session]
    if unseen_ids:
        db.increment_post_views(unseen_ids)
        st.session_state.viewed_posts_session.update(unseen_ids)
        for p in posts:
            if p["id"] in unseen_ids:
                p["views"] = (p.get("views") or 0) + 1

    if not posts:
        st.info("Ainda não há artes publicadas. Crie uma no Estúdio e clique em 'Publicar Minha Arte'!")
    else:
        cols = st.columns(2)
        for idx, post in enumerate(posts):
            with cols[idx % 2]:
                author_rank = db.get_rank_info(post["author_xp"])
                with st.container(border=True):
                    av_html = render_avatar_html({
                        "name": post["author_name"],
                        "avatar_color": post["author_color"],
                        "avatar_base64": post.get("author_avatar"),
                    }, size=40)

                    hc1, hc2 = st.columns([3, 1.3])
                    with hc1:
                        st.markdown(
                            f"<div style='display:flex; align-items:center; gap:10px;'>"
                            f"{av_html}"
                            f"<div><strong>{post['author_name']}</strong><br>"
                            f"<span style='font-size:0.78rem; opacity:0.85;'>{author_rank['icon']} {author_rank['title']}</span></div>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                    with hc2:
                        if st.button("👤 Perfil", key=f"vis_{post['id']}", use_container_width=True):
                            st.session_state.viewing_profile_id = post["user_id"]
                            st.session_state.quick_profile_user_id = post["user_id"]
                            st.query_params["perfil"] = str(post["user_id"])
                            if hasattr(st, "dialog"):
                                show_profile_dialog(post["user_id"])
                            else:
                                st.rerun()

                    if not hasattr(st, "dialog") and st.session_state.quick_profile_user_id == post["user_id"]:
                        with st.expander("👤 Resumo do Perfil do Artesão", expanded=True):
                            _render_quick_profile_card(post["user_id"])
                            if st.button("Ocultar", key=f"hide_qp_{post['id']}"):
                                st.session_state.quick_profile_user_id = None
                                st.rerun()

                    st.markdown(
                        f"<div style='margin-top:8px;'>"
                        f"<span style='font-size:1.15rem; font-weight:700;'>{post['title']}</span> "
                        f"<span class='art-rank-tag'>{post.get('art_rank', 'Rank B')}</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    if post["description"]:
                        st.caption(post["description"])

                    showcase_img = gl.render_showcase_image(post["grid"], global_palette_map, max_dim=400)
                    st.image(showcase_img, use_container_width=True)

                    st.caption(f"👁️ {post.get('views', 1)} visualizações • 📐 {post['width']}×{post['height']} pinos • {post['created_at']}")

                    b1, b2, b3 = st.columns([1.2, 1.5, 0.8])
                    like_label = f"❤️ {post['likes_count']}" if post["user_liked"] else f"🤍 {post['likes_count']}"
                    if b1.button(like_label, key=f"like_{post['id']}", use_container_width=True):
                        if not is_logged_in:
                            st.toast("Faça login para curtir publicações!")
                        else:
                            db.toggle_post_like(post["id"], uid, post["user_id"])
                            st.rerun()

                    if b2.button("📥 Usar Molde", key=f"imp_{post['id']}", use_container_width=True):
                        push_history()
                        st.session_state.grid = post["grid"]
                        st.session_state.last_click = None
                        reset_assembly_progress()
                        st.toast(f"Molde '{post['title']}' aberto na aba Estúdio!")

                    if is_logged_in and post["user_id"] == uid:
                        if b3.button("🗑️", key=f"del_post_{post['id']}", use_container_width=True):
                            db.delete_community_post(post["id"], uid)
                            st.rerun()

                    with st.expander(f"💬 Comentários ({len(post['comments'])})"):
                        for comm in post["comments"]:
                            c_rank = db.get_rank_info(comm["author_xp"])
                            st.markdown(f"**{comm['author_name']}** ({c_rank['icon']}): {comm['content']}")

                        if not is_logged_in:
                            st.caption("Entre na sua conta para comentar.")
                        else:
                            with st.form(f"comm_form_{post['id']}", clear_on_submit=True):
                                c_col1, c_col2 = st.columns([3.5, 1])
                                new_comm = c_col1.text_input("Comentar...", label_visibility="collapsed", placeholder="Escreva um elogio...")
                                if c_col2.form_submit_button("Enviar", use_container_width=True):
                                    if new_comm.strip():
                                        db.add_post_comment(post["id"], uid, new_comm)
                                        st.rerun()

with tab_profile:
    all_users = db.get_all_users()
    if not all_users:
        st.info("Nenhum artesão cadastrado ainda. Crie a primeira conta!")
    else:
        user_options = {
            f"{u['name']} ({db.get_rank_info(u['xp'])['icon']} {db.get_rank_info(u['xp'])['title']})": u["id"]
            for u in all_users
        }
        ids_list = list(user_options.values())

        default_idx = 0
        if st.session_state.viewing_profile_id in ids_list:
            default_idx = ids_list.index(st.session_state.viewing_profile_id)

        sel_col1, sel_col2, sel_col3 = st.columns([2.5, 1, 1.2])
        chosen_label = sel_col1.selectbox("Explorar Perfil de Artesão:", list(user_options.keys()), index=default_idx)
        st.session_state.viewing_profile_id = user_options[chosen_label]

        if is_logged_in and sel_col2.button("Meu Perfil", use_container_width=True):
            st.session_state.viewing_profile_id = uid
            st.query_params["perfil"] = str(uid)
            st.rerun()

        sel_col3.caption(f"Link do perfil: `?perfil={st.session_state.viewing_profile_id}`")

        viewed_user = db.get_user_profile(st.session_state.viewing_profile_id)
        if viewed_user:
            v_rank = db.get_rank_info(viewed_user["xp"])
            is_own_profile = is_logged_in and (viewed_user["id"] == uid)

            av_big = render_avatar_html(viewed_user, size=76)
            st.markdown(f"""
                <div class="profile-header">
                    <div style="display:flex; align-items:center; gap:18px;">
                        {av_big}
                        <div>
                            <h2 style="margin:0; color:white;">{viewed_user['name']}</h2>
                            <span class="rank-pill">{v_rank['icon']} {v_rank['title']} • Nível {v_rank['level']} • {viewed_user['xp']} XP</span>
                            <p style="margin:8px 0 0 0; color:#CBD5E1;">{viewed_user['bio']}</p>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)

            col_p_left, col_p_right = st.columns([1.2, 2])

            with col_p_left:
                if is_own_profile:
                    st.subheader("🎯 Missões Diárias")
                    missions = db.get_daily_missions_status(uid)
                    for m in missions:
                        status_icon = "✅" if m["completed"] else "⬜"
                        st.markdown(f"{status_icon} **{m['title']}** — `+{m['xp']} XP`")

                    st.divider()
                    st.subheader("📸 Foto & Dados do Perfil")
                    avatar_art_sources = _get_avatar_art_sources(uid)
                    if avatar_art_sources:
                        av_labels = [opt["label"] for opt in avatar_art_sources]
                        chosen_av_label = st.selectbox(
                            "Escolher pixel art já criada para avatar",
                            av_labels,
                            key="avatar_art_picker",
                        )
                        chosen_av_opt = avatar_art_sources[av_labels.index(chosen_av_label)]
                        if st.button("🖼️ Aplicar Pixel Art Selecionada no Avatar", use_container_width=True):
                            art_av = gl.render_showcase_image(chosen_av_opt["grid"], global_palette_map, max_dim=180)
                            b64_str = image_to_base64_avatar(art_av)
                            db.update_user_profile(uid, current_user["name"], current_user["bio"], current_user["avatar_color"], avatar_base64=b64_str)
                            st.success("Foto de perfil atualizada!")
                            st.rerun()
                    else:
                        st.caption("Crie uma arte no Estúdio, salve um projeto ou publique na Comunidade para usar como avatar.")

                    with st.form("edit_profile_form"):
                        new_name = st.text_input("Nome de Exibição", value=current_user["name"])
                        new_bio = st.text_area("Bio / Sobre meu Ateliê", value=current_user["bio"])
                        new_color = st.color_picker("Cor de Destaque", value=current_user["avatar_color"])
                        avatar_file = st.file_uploader("Enviar Nova Foto de Perfil (PNG/JPG)", type=["png", "jpg", "jpeg"])

                        if st.form_submit_button("Salvar Alterações", type="primary", use_container_width=True):
                            if new_name.strip():
                                b64_upload = None
                                if avatar_file is not None:
                                    pil_up = Image.open(avatar_file)
                                    b64_upload = image_to_base64_avatar(pil_up)
                                db.update_user_profile(uid, new_name, new_bio, new_color, avatar_base64=b64_upload)
                                st.success("Perfil atualizado!")
                                st.rerun()

                st.subheader("🏅 Tabela de Patentes")
                for req_xp, r_title, r_icon in db.RANKS:
                    unlocked = "✅" if viewed_user["xp"] >= req_xp else "🔒"
                    st.write(f"{unlocked} {r_icon} **{r_title}** — `{req_xp} XP`")

            with col_p_right:
                st.subheader(f"🖼️ Galeria de {viewed_user['name']}")
                user_posts = db.get_community_posts(uid, author_id=viewed_user["id"])
                if not user_posts:
                    st.info("Este artesão ainda não publicou nenhum trabalho.")
                else:
                    g_cols = st.columns(2)
                    for idx, up in enumerate(user_posts):
                        with g_cols[idx % 2]:
                            with st.container(border=True):
                                st.markdown(f"**{up['title']}** <span class='art-rank-tag'>{up.get('art_rank', 'Rank B')}</span>", unsafe_allow_html=True)
                                st.caption(f"👁️ {up.get('views', 1)} • ❤️ {up['likes_count']}")
                                st.image(gl.render_showcase_image(up["grid"], global_palette_map, max_dim=320), use_container_width=True)
                                if st.button("📥 Abrir no Estúdio", key=f"prof_imp_{up['id']}", use_container_width=True):
                                    push_history()
                                    st.session_state.grid = up["grid"]
                                    st.session_state.last_click = None
                                    reset_assembly_progress()
                                    st.toast("Molde carregado no Estúdio!")

with tab_bom:
    sub_assembly, sub_sheet = st.tabs(["🧩 Modo de Montagem Cor por Cor", "📋 Tabela & Folha para Impressão"])

    with sub_assembly:
        render_assembly_mode()

    with sub_sheet:
        render_ad_slot("materials_slot", height=95)
        st.subheader("Lista de Materiais do Molde Atual")
        counts = gl.count_beads(st.session_state.grid)

        if not counts:
            st.info("A grade está vazia. Crie ou importe uma arte no Estúdio.")
        else:
            bom_data = []
            missing_any = False
            for code, needed in sorted(counts.items()):
                info = get_color_info(code, prefer_local=True)
                in_stock = int(info.get("stock", 0))
                diff = in_stock - needed
                status = "OK" if diff >= 0 else f"Faltam {abs(diff)}"
                if diff < 0:
                    missing_any = True

                row_dict = {
                    "Código": code,
                    "Cor": info["name"],
                    "Necessário": needed,
                }
                if is_logged_in:
                    row_dict["Em Estoque"] = in_stock
                    row_dict["Situação"] = status
                bom_data.append(row_dict)

            st.dataframe(pd.DataFrame(bom_data), use_container_width=True, hide_index=True)

            show_codes_sheet = st.checkbox("Exibir códigos das cores dentro dos quadrados do molde", value=True)
            sheet_img = gl.render_printable_sheet(st.session_state.grid, global_palette_map, show_codes=show_codes_sheet)

            if not is_logged_in:
                require_login_prompt("baixar a Folha de Molde para impressão e controlar seu estoque")
            else:
                if missing_any:
                    st.warning("Estoque insuficiente para algumas cores deste molde.")
                else:
                    st.success("Você possui peças suficientes em estoque!")

                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    if st.button("Descontar Peças do Estoque", use_container_width=True):
                        shortages = db.deduct_stock_batch(uid, counts, allow_floor_zero=True)
                        if shortages:
                            st.warning("Estoque descontado até zero; algumas cores ficaram em falta: " + ", ".join(shortages.keys()))
                        else:
                            st.success("Estoque atualizado!")
                        st.rerun()

                with col_b2:
                    buf = io.BytesIO()
                    sheet_img.save(buf, format="PNG")
                    st.download_button(
                        label="Baixar Folha de Molde Completa (PNG)",
                        data=buf.getvalue(),
                        file_name="molde_hama_completo.png",
                        mime="image/png",
                        type="primary",
                        use_container_width=True,
                    )

            st.divider()
            st.image(sheet_img, use_container_width=True)

with tab_stock:
    if not is_logged_in:
        require_login_prompt("controlar seu estoque de beads e cadastrar cores personalizadas")
    else:
        low_stock = [c for c in palette_list if int(c["stock"]) <= int(c["min_stock"])]
        if low_stock:
            st.error(f"Reposição necessária: {len(low_stock)} cor(es) abaixo do mínimo ({', '.join([c['code'] for c in low_stock])}).")

        col_s1, col_s2 = st.columns([1, 2])
        with col_s1:
            st.subheader("Ajustar Saldo")
            stock_labels = [f"{c['code']} - {c['name']}" for c in palette_list]
            s_code = st.selectbox("Cor", stock_labels, key="stock_sel").split(" - ", 1)[0]
            current_qty = int(get_color_info(s_code, prefer_local=True).get("stock", 0))
            st.write(f"Saldo atual: **{current_qty} beads**")

            op = st.radio("Tipo de Ajuste", ["Adicionar (Compra)", "Definir Saldo Exato"])
            qty_val = st.number_input("Quantidade", min_value=0, value=500, step=50)

            if st.button("Salvar Saldo", use_container_width=True):
                new_val = (current_qty + qty_val) if op == "Adicionar (Compra)" else qty_val
                db.update_stock(uid, s_code, new_val)
                st.success("Saldo atualizado!")
                st.rerun()

            st.divider()
            st.subheader("Cadastrar Nova Cor")
            with st.form("new_color_form"):
                nc_code = st.text_input("Código (ex: H49, P01)")
                nc_name = st.text_input("Nome da Cor (ex: Azul Neon)")
                nc_hex = st.color_picker("Escolha a cor visual", "#00A8E8")
                nc_stock = st.number_input("Estoque inicial", min_value=0, value=500, step=50)
                nc_min = st.number_input("Estoque mínimo (alerta)", min_value=0, value=100, step=50)

                if st.form_submit_button("Adicionar à Paleta", use_container_width=True):
                    if nc_code.strip() and nc_name.strip():
                        r, g, b = hex_to_rgb(nc_hex)
                        ok, msg = db.add_palette_color(uid, nc_code, nc_name, r, g, b, nc_stock, nc_min)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    else:
                        st.error("Preencha código e nome.")

        with col_s2:
            st.subheader("Inventário Completo")
            df_stock = pd.DataFrame([
                {
                    "Código": c["code"],
                    "Nome": c["name"],
                    "RGB": f"({c['r']}, {c['g']}, {c['b']})",
                    "Saldo": c["stock"],
                    "Mínimo": c["min_stock"],
                    "Status": "Repor" if int(c["stock"]) <= int(c["min_stock"]) else "OK",
                }
                for c in palette_list
            ])
            st.dataframe(df_stock, use_container_width=True, hide_index=True)

with tab_orders:
    render_ad_slot("orders_slot", height=95)
    col_o1, col_o2 = st.columns([1, 1.4])

    with col_o1:
        st.subheader("Calculadora de Preço")
        total_beads = sum(gl.count_beads(st.session_state.grid).values())
        st.write(f"Peças no molde atual: **{total_beads}**")

        cost_1k = st.number_input("Custo de 1.000 beads (R$)", min_value=0.0, value=18.0, step=1.0)
        extras = st.number_input("Acabamentos (chaveiro, imã, argola) (R$)", min_value=0.0, value=2.50, step=0.5)
        mins = st.number_input("Tempo de produção (minutos)", min_value=0, value=30, step=5)
        hourly = st.number_input("Valor hora de trabalho (R$)", min_value=0.0, value=25.0, step=5.0)
        margin = st.slider("Margem de lucro (%)", min_value=0, max_value=200, value=50)

        res = pricing.calculate_price(total_beads, cost_1k, extras, mins, hourly, margin)
        st.info(
            f"Material: R$ {res['beads_cost']:.2f} | Acabamentos: R$ {res['extras_cost']:.2f} | Mão de obra: R$ {res['labor_cost']:.2f}\n\n"
            f"**Preço Sugerido: R$ {res['final_price']:.2f}** (Lucro estimado: R$ {res['estimated_profit']:.2f})"
        )

        st.divider()
        st.subheader("Salvar Molde Privado")
        if not is_logged_in:
            require_login_prompt("salvar moldes privados na nuvem")
        else:
            proj_name = st.text_input("Nome do Projeto", placeholder="Ex: Chaveiro Pokébola")
            if st.button("Salvar Projeto Privado (+30 XP)", type="primary", use_container_width=True):
                if not proj_name.strip():
                    st.error("Digite um nome para o projeto.")
                elif total_beads == 0:
                    st.error("Crie ou carregue uma arte antes de salvar o projeto.")
                else:
                    w, h = get_grid_dims(st.session_state.grid)
                    db.save_project(uid, proj_name.strip(), w, h, st.session_state.grid, res["final_price"])
                    st.success("Projeto salvo! +30 XP ganhos!")
                    st.rerun()

    with col_o2:
        if not is_logged_in:
            require_login_prompt("gerenciar seu catálogo de projetos e encomendas de clientes")
        else:
            st.subheader("Meus Projetos Privados")
            projects = db.get_projects(uid)
            if projects:
                proj_dict = {f"#{p['id']} - {p['name']} ({p['width']}x{p['height']} | R$ {p['estimated_price']:.2f})": p for p in projects}
                sel_p_label = st.selectbox("Moldes Salvos", list(proj_dict.keys()))
                sel_p = proj_dict[sel_p_label]

                cp1, cp2 = st.columns(2)
                if cp1.button("Abrir no Editor", use_container_width=True):
                    push_history()
                    st.session_state.grid = sel_p["grid"]
                    st.session_state.last_click = None
                    reset_assembly_progress()
                    st.success(f"'{sel_p['name']}' carregado no Estúdio!")
                if cp2.button("Excluir Projeto", use_container_width=True):
                    db.delete_project(uid, sel_p["id"])
                    st.rerun()
            else:
                st.caption("Nenhum projeto salvo ainda.")

            st.divider()
            st.subheader("Registrar Encomenda")
            with st.form("order_form"):
                client = st.text_input("Nome do Cliente")
                proj_id = None
                default_price = 25.0
                if projects:
                    p_map = {f"#{p['id']} - {p['name']}": p for p in projects}
                    p_choice = st.selectbox("Projeto", list(p_map.keys()))
                    proj_id = p_map[p_choice]["id"]
                    default_price = float(p_map[p_choice]["estimated_price"] or 25.0)

                price_charged = st.number_input("Valor Cobrado (R$)", min_value=0.0, value=default_price)
                notes = st.text_input("Observações (prazo, tipo de argola, embalagem)")

                if st.form_submit_button("Criar Pedido", use_container_width=True):
                    if client.strip():
                        db.create_order(uid, client.strip(), proj_id, notes, price_charged)
                        st.success("Encomenda registrada!")
                        st.rerun()
                    else:
                        st.error("Informe o nome do cliente.")

            st.subheader("Pedidos")
            orders = db.get_orders(uid)
            for o in orders:
                badge = " (Estoque baixado)" if o["stock_deducted"] else ""
                with st.expander(f"#{o['id']} — {o['client_name']} | {o['status']} | R$ {o['price']:.2f}{badge}"):
                    st.write(f"**Projeto:** {o['project_name'] or 'Avulso'} | **Criado em:** {o['created_at']}")
                    if o["notes"]:
                        st.write(f"**Obs:** {o['notes']}")

                    statuses = ["Pendente", "Em produção", "Pronto", "Entregue"]
                    current_st = o["status"] if o["status"] in statuses else "Pendente"
                    new_st = st.selectbox("Status", statuses, index=statuses.index(current_st), key=f"st_{o['id']}")

                    if st.button("Atualizar Pedido", key=f"upd_{o['id']}"):
                        if new_st == "Em produção" and o["stock_deducted"] == 0 and o["grid_json"]:
                            try:
                                grid_data = json.loads(o["grid_json"])
                            except Exception:
                                grid_data = []
                            shortages = db.deduct_stock_batch(uid, gl.count_beads(grid_data), allow_floor_zero=True)
                            db.update_order_status(uid, o["id"], new_st, mark_deducted=True)
                            if shortages:
                                st.warning("Pedido em produção — estoque descontado; atenção às cores em falta: " + ", ".join(shortages.keys()))
                            else:
                                st.warning("Pedido em produção — peças descontadas automaticamente do estoque!")
                        else:
                            db.update_order_status(uid, o["id"], new_st)
                            st.success("Status atualizado!")
                        st.rerun()
