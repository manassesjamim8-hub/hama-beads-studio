import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates
import pandas as pd
import copy
import io
import json

import database as db
import image_processor as img_proc
import grid_logic as gl
import pricing

st.set_page_config(page_title="Hama Beads Studio", layout="wide")
db.init_db()

st.markdown("""
    <style>
    img {
        max-width: 100% !important;
        height: auto !important;
    }
    </style>
""", unsafe_allow_html=True)

# --- TELA DE LOGIN / CADASTRO ---
if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    col_l, col_m, col_r = st.columns([1, 1.4, 1])
    with col_m:
        st.title("Hama Beads Studio")
        st.caption("Plataforma de criação de moldes, controle de estoque e precificação.")
        tab_login, tab_register = st.tabs(["Entrar", "Criar Conta Gratuita"])

        with tab_login:
            with st.form("login_form"):
                l_email = st.text_input("E-mail")
                l_pass = st.text_input("Senha", type="password")
                if st.form_submit_button("Entrar no Ateliê", type="primary", use_container_width=True):
                    user = db.authenticate_user(l_email, l_pass)
                    if user:
                        st.session_state.user = user
                        st.rerun()
                    else:
                        st.error("E-mail ou senha incorretos.")

        with tab_register:
            with st.form("register_form"):
                r_name = st.text_input("Seu Nome ou Nome do Ateliê")
                r_email = st.text_input("E-mail")
                r_pass = st.text_input("Crie uma Senha (mín. 6 caracteres)", type="password")
                if st.form_submit_button("Criar Minha Conta", type="primary", use_container_width=True):
                    if not r_name.strip() or not r_email.strip() or len(r_pass) < 6:
                        st.error("Preencha todos os campos e use uma senha com pelo menos 6 caracteres.")
                    else:
                        ok, res = db.register_user(r_name, r_email, r_pass)
                        if ok:
                            st.session_state.user = res
                            st.rerun()
                        else:
                            st.error(res)
    st.stop()

# --- ÁREA LOGADA DO USUÁRIO ---
current_user = st.session_state.user
uid = current_user["id"]

if "grid" not in st.session_state:
    st.session_state.grid = [[None for _ in range(29)] for _ in range(29)]
if "history" not in st.session_state:
    st.session_state.history = []
if "last_click" not in st.session_state:
    st.session_state.last_click = None
if "active_color_idx" not in st.session_state:
    st.session_state.active_color_idx = 0

def push_history():
    st.session_state.history.append(copy.deepcopy(st.session_state.grid))
    if len(st.session_state.history) > 25:
        st.session_state.history.pop(0)

def hex_to_rgb(hex_str):
    hex_str = hex_str.lstrip("#")
    return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))

palette_list = db.get_palette(uid)
palette_map = {c["code"]: c for c in palette_list}

top_c1, top_c2 = st.columns([4, 1])
top_c1.title(f"Hama Beads Studio — {current_user['name']}")
if top_c2.button("Sair da Conta", use_container_width=True):
    for key in ["user", "grid", "history", "last_click", "active_color_idx"]:
        st.session_state.pop(key, None)
    st.rerun()

tab_studio, tab_bom, tab_stock, tab_orders = st.tabs([
    "1. Conversor & Editor Interativo",
    "2. Materiais & Folha de Molde",
    "3. Paleta & Estoque",
    "4. Precificação & Encomendas"
])

# ABA 1: CONVERSOR E EDITOR
with tab_studio:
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
            white_thresh = st.slider("Sensibilidade do branco (menor = remove mais tons claros)", 200, 255, 240)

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
        tool_mode = st.radio("Ação ao clicar na grade:", ["Pintar", "Apagar", "Conta-gotas"], horizontal=True)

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
        if c_u1.button("Desfazer (Undo)", disabled=(len(st.session_state.history) == 0), use_container_width=True):
            st.session_state.grid = st.session_state.history.pop()
            st.session_state.last_click = None
            st.rerun()

        view_style = c_u2.selectbox(
            "Estilo",
            ["beads", "squares"],
            format_func=lambda x: "Beads" if x == "beads" else "Quadrados",
            label_visibility="collapsed"
        )
        show_codes_canvas = st.checkbox("Mostrar códigos nas peças", value=False)

    with col_canvas:
        counts = gl.count_beads(st.session_state.grid)
        total_pieces = sum(counts.values())
        h_curr = len(st.session_state.grid)
        w_curr = len(st.session_state.grid[0])

        width_cm = (w_curr * bead_size_mm) / 10.0
        height_cm = (h_curr * bead_size_mm) / 10.0

        m1, m2 = st.columns(2)
        m1.metric("Total de Peças", f"{total_pieces} beads", f"Grade: {w_curr} × {h_curr} pinos")
        m2.metric("Tamanho Real Estimado", f"{width_cm:.1f} × {height_cm:.1f} cm", f"Bead {'Midi' if bead_size_mm == 5.0 else 'Mini'}")

        st.caption("Toque ou clique sobre qualquer célula abaixo para pintar, apagar ou capturar a cor.")

        cell_px = max(14, min(26, 680 // max(w_curr, 1)))
        preview_img = gl.render_grid_image(
            st.session_state.grid,
            palette_map,
            mode=view_style,
            cell_size=cell_px,
            show_guides=True,
            show_codes=show_codes_canvas
        )

        coords = streamlit_image_coordinates(preview_img, key="interactive_board", use_column_width=True)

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
                            st.rerun()
                    else:
                        new_val = selected_code if tool_mode == "Pintar" else None
                        if st.session_state.grid[gy][gx] != new_val:
                            push_history()
                            st.session_state.grid[gy][gx] = new_val
                            st.rerun()

# ABA 2: MATERIAIS & FOLHA DE MOLDE
with tab_bom:
    st.subheader("Lista de Materiais e Conferência de Estoque")
    counts = gl.count_beads(st.session_state.grid)

    if not counts:
        st.info("A grade está vazia. Converta uma imagem ou pinte células na Aba 1.")
    else:
        bom_data = []
        missing_any = False
        for code, needed in sorted(counts.items()):
            info = palette_map.get(code, {"name": "Desconhecida", "stock": 0})
            in_stock = info["stock"]
            diff = in_stock - needed
            status = "OK" if diff >= 0 else f"Faltam {abs(diff)}"
            if diff < 0:
                missing_any = True

            bom_data.append({
                "Código": code,
                "Cor": info["name"],
                "Necessário": needed,
                "Em Estoque": in_stock,
                "Situação": status
            })

        st.dataframe(pd.DataFrame(bom_data), use_container_width=True, hide_index=True)

        if missing_any:
            st.warning("Estoque insuficiente para algumas cores deste molde.")
        else:
            st.success("Você possui peças suficientes em estoque para montar este projeto!")

        col_b1, col_b2 = st.columns(2)
        with col_b1:
            if st.button("Descontar Peças do Estoque (Produção Avulsa)", use_container_width=True):
                db.deduct_stock_batch(uid, counts)
                st.success("Estoque atualizado!")
                st.rerun()

        with col_b2:
            sheet_img = gl.render_printable_sheet(st.session_state.grid, palette_map)
            buf = io.BytesIO()
            sheet_img.save(buf, format="PNG")
            st.download_button(
                label="Baixar Folha de Molde Completa (PNG com Legenda)",
                data=buf.getvalue(),
                file_name="molde_hama_completo.png",
                mime="image/png",
                type="primary",
                use_container_width=True
            )

        st.divider()
        st.caption("Prévia da Folha de Montagem Exportável:")
        st.image(sheet_img, use_container_width=True)

# ABA 3: PALETA & CONTROLE DE ESTOQUE
with tab_stock:
    low_stock = [c for c in palette_list if c["stock"] <= c["min_stock"]]
    if low_stock:
        st.error(f"Reposição necessária: {len(low_stock)} cor(es) abaixo do mínimo ({', '.join([c['code'] for c in low_stock])}).")

    col_s1, col_s2 = st.columns([1, 2])
    with col_s1:
        st.subheader("Ajustar Saldo")
        s_code = st.selectbox(
            "Cor",
            [f"{c['code']} - {c['name']}" for c in palette_list],
            key="stock_sel"
        ).split(" - ")[0]
        current_qty = palette_map[s_code]["stock"]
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
                "Status": "Repor" if c["stock"] <= c["min_stock"] else "OK"
            }
            for c in palette_list
        ])
        st.dataframe(df_stock, use_container_width=True, hide_index=True)

# ABA 4: PRECIFICAÇÃO, PROJETOS & ENCOMENDAS
with tab_orders:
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
            f"Material: R$ {res['beads_cost']:.2f} | Mão de obra: R$ {res['labor_cost']:.2f}\n\n"
            f"**Preço Sugerido: R$ {res['final_price']:.2f}**"
        )

        st.divider()
        st.subheader("Salvar Molde no Catálogo")
        proj_name = st.text_input("Nome do Projeto", placeholder="Ex: Chaveiro Pokébola")
        if st.button("Salvar Projeto Atual", type="primary", use_container_width=True):
            if not proj_name.strip():
                st.error("Digite um nome para o projeto.")
            else:
                h = len(st.session_state.grid)
                w = len(st.session_state.grid[0])
                db.save_project(uid, proj_name.strip(), w, h, st.session_state.grid, res["final_price"])
                st.success("Projeto salvo!")
                st.rerun()

    with col_o2:
        st.subheader("Catálogo de Projetos")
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
                st.success(f"'{sel_p['name']}' carregado na Aba 1!")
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
                default_price = p_map[p_choice]["estimated_price"] or 25.0

            price_charged = st.number_input("Valor Cobrado (R$)", min_value=0.0, value=float(default_price))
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
                new_st = st.selectbox("Status", statuses, index=statuses.index(o["status"]), key=f"st_{o['id']}")

                if st.button("Atualizar Pedido", key=f"upd_{o['id']}"):
                    if new_st == "Em produção" and o["stock_deducted"] == 0 and o["grid_json"]:
                        grid_data = json.loads(o["grid_json"])
                        db.deduct_stock_batch(uid, gl.count_beads(grid_data))
                        db.update_order_status(uid, o["id"], new_st, mark_deducted=True)
                        st.warning("Pedido em produção — peças descontadas automaticamente do estoque!")
                    else:
                        db.update_order_status(uid, o["id"], new_st)
                        st.success("Status atualizado!")
                    st.rerun()