from collections import deque
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def count_beads(grid):
    counts = {}
    for row in grid:
        for cell in row:
            if cell is not None:
                counts[cell] = counts.get(cell, 0) + 1
    return counts


def flood_fill(grid, start_x, start_y, new_code):
    h = len(grid)
    w = len(grid[0]) if h > 0 else 0
    if not (0 <= start_y < h and 0 <= start_x < w):
        return False

    target = grid[start_y][start_x]
    if target == new_code:
        return False

    queue = deque([(start_x, start_y)])
    visited = {(start_x, start_y)}

    while queue:
        cx, cy = queue.popleft()
        grid[cy][cx] = new_code
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in visited:
                if grid[ny][nx] == target:
                    visited.add((nx, ny))
                    queue.append((nx, ny))
    return True


def flip_grid_horizontal(grid):
    return [row[::-1] for row in grid]


def flip_grid_vertical(grid):
    return [row[:] for row in reversed(grid)]


def rotate_grid_90(grid):
    h = len(grid)
    w = len(grid[0]) if h > 0 else 0
    if h == 0 or w == 0:
        return grid
    return [[grid[h - 1 - r][c] for r in range(h)] for c in range(w)]


def calculate_art_difficulty(grid, palette_map):
    counts = count_beads(grid)
    total = sum(counts.values())
    num_colors = len(counts)
    score = total + (num_colors * 35)

    if total == 0:
        return "Sem Peças", "⚪", 0
    if score < 250:
        return "Rank C", "🟢", 40
    if score < 700:
        return "Rank B", "🔵", 75
    if score < 1800:
        return "Rank A", "🟣", 120
    return "Rank S", "🏆", 200


def _contrast_text_color(rgb):
    r, g, b = rgb
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return (15, 23, 42) if lum > 155 else (255, 255, 255)


def _blend_color(rgb, bg_rgb, alpha):
    return tuple(int(c * alpha + bg * (1.0 - alpha)) for c, bg in zip(rgb, bg_rgb))


def _load_font(size):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except Exception:
        return ImageFont.load_default()


def _draw_bead_cell(draw, x0, y0, cell_size, rgb, mode="beads", highlight=False, dimmed=False):
    x1 = x0 + cell_size
    y1 = y0 + cell_size

    if mode == "squares":
        pad = 1 if cell_size >= 10 else 0
        outline_col = (245, 158, 11) if highlight else (203, 213, 225)
        draw.rectangle(
            [x0 + pad, y0 + pad, x1 - pad, y1 - pad],
            fill=rgb,
            outline=outline_col if highlight else None,
            width=2 if highlight else 1,
        )
        return

    pad = max(1, cell_size // 12)
    bx0, by0, bx1, by1 = x0 + pad, y0 + pad, x1 - pad, y1 - pad

    if highlight:
        # Anel externo de destaque vibrante no Modo de Montagem
        draw.rectangle([x0, y0, x1, y1], fill=(254, 249, 195))
        draw.ellipse([bx0, by0, bx1, by1], fill=rgb, outline=(15, 23, 42), width=2)
    else:
        rim = _blend_color(rgb, (0, 0, 0), 0.78) if not dimmed else _blend_color(rgb, (203, 213, 225), 0.6)
        draw.ellipse([bx0, by0, bx1, by1], fill=rgb, outline=rim, width=1)

    # Furo central proporcional (discreto para preservar a cor)
    if cell_size >= 10:
        cx = (bx0 + bx1) / 2.0
        cy = (by0 + by1) / 2.0
        hole_r = max(1.3, (bx1 - bx0) * 0.14)
        hole_fill = (248, 250, 252) if not highlight else (254, 249, 195)
        draw.ellipse(
            [cx - hole_r, cy - hole_r, cx + hole_r, cy + hole_r],
            fill=hole_fill,
        )


def render_grid_image(
    grid,
    palette_map,
    mode="beads",
    cell_size=20,
    show_guides=True,
    show_codes=False,
    highlight_code=None,
    completed_codes=None,
):
    h = len(grid)
    w = len(grid[0]) if h > 0 else 0
    img_w = max(1, w * cell_size + 1)
    img_h = max(1, h * cell_size + 1)

    bg_color = (248, 250, 252)
    img = Image.new("RGB", (img_w, img_h), bg_color)
    draw = ImageDraw.Draw(img)
    completed_codes = completed_codes or set()

    font = _load_font(max(8, cell_size // 3)) if show_codes and cell_size >= 14 else None

    for y in range(h):
        for x in range(w):
            code = grid[y][x]
            if code is None:
                continue

            info = palette_map.get(code, {"r": 120, "g": 120, "b": 120})
            base_rgb = (info["r"], info["g"], info["b"])

            is_highlight = False
            is_dimmed = False
            draw_rgb = base_rgb

            if highlight_code is not None:
                if code == highlight_code:
                    is_highlight = True
                elif code in completed_codes:
                    is_dimmed = True
                    draw_rgb = _blend_color(base_rgb, bg_color, 0.42)
                else:
                    is_dimmed = True
                    draw_rgb = _blend_color(base_rgb, bg_color, 0.16)

            x0 = x * cell_size
            y0 = y * cell_size
            _draw_bead_cell(
                draw,
                x0,
                y0,
                cell_size,
                draw_rgb,
                mode=mode,
                highlight=is_highlight,
                dimmed=is_dimmed,
            )

            if font and (highlight_code is None or is_highlight):
                txt_col = _contrast_text_color(draw_rgb)
                bbox = draw.textbbox((0, 0), code, font=font)
                tw = bbox[2] - bbox[0]
                th = bbox[3] - bbox[1]
                draw.text(
                    (x0 + (cell_size - tw) / 2, y0 + (cell_size - th) / 2 - 1),
                    code,
                    fill=txt_col,
                    font=font,
                )

    if show_guides:
        for x in range(w + 1):
            px = x * cell_size
            if x > 0 and x % 29 == 0:
                col, width = (99, 102, 241), 2
            elif x > 0 and x % 5 == 0:
                col, width = (148, 163, 184), 1
            else:
                col, width = (226, 232, 240), 1
            draw.line([(px, 0), (px, img_h - 1)], fill=col, width=width)

        for y in range(h + 1):
            py = y * cell_size
            if y > 0 and y % 29 == 0:
                col, width = (99, 102, 241), 2
            elif y > 0 and y % 5 == 0:
                col, width = (148, 163, 184), 1
            else:
                col, width = (226, 232, 240), 1
            draw.line([(0, py), (img_w - 1, py)], fill=col, width=width)

    return img


def render_showcase_image(grid, palette_map, max_dim=420, bg_rgb=(24, 27, 38)):
    """Renderiza a arte pronta sem grade e sem pinos vazios, com recorte automático e sombra realista."""
    h = len(grid)
    w = len(grid[0]) if h > 0 else 0

    min_x, min_y = w, h
    max_x, max_y = -1, -1
    for y in range(h):
        for x in range(w):
            if grid[y][x] is not None:
                if x < min_x: min_x = x
                if x > max_x: max_x = x
                if y < min_y: min_y = y
                if y > max_y: max_y = y

    if max_x < min_x or max_y < min_y:
        return Image.new("RGB", (260, 260), bg_rgb)

    crop_w = (max_x - min_x) + 1
    crop_h = (max_y - min_y) + 1
    cell_size = max(8, min(22, max_dim // max(crop_w, crop_h, 1)))

    margin = cell_size * 2
    canvas_w = crop_w * cell_size + margin * 2
    canvas_h = crop_h * cell_size + margin * 2

    art_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    shadow_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    draw_art = ImageDraw.Draw(art_layer)
    draw_shd = ImageDraw.Draw(shadow_layer)

    corner_r = max(2, cell_size // 3)
    hole_r = max(1, cell_size // 9)

    for y in range(min_y, max_y + 1):
        for x in range(min_x, max_x + 1):
            code = grid[y][x]
            if code is None:
                continue

            c_info = palette_map.get(code, {"r": 130, "g": 130, "b": 130})
            rgb = (c_info["r"], c_info["g"], c_info["b"])

            px0 = margin + (x - min_x) * cell_size
            py0 = margin + (y - min_y) * cell_size
            px1 = px0 + cell_size
            py1 = py0 + cell_size

            draw_shd.rounded_rectangle(
                [px0 + 3, py0 + 5, px1 + 3, py1 + 5],
                radius=corner_r,
                fill=(0, 0, 0, 125)
            )
            draw_art.rounded_rectangle(
                [px0, py0, px1, py1],
                radius=corner_r,
                fill=(rgb[0], rgb[1], rgb[2], 255)
            )
            hl = (min(255, rgb[0] + 28), min(255, rgb[1] + 28), min(255, rgb[2] + 28), 160)
            draw_art.arc([px0 + 2, py0 + 2, px1 - 2, py1 - 2], start=190, end=290, fill=hl, width=max(1, cell_size // 10))

            cx = px0 + cell_size // 2
            cy = py0 + cell_size // 2
            hole_col = (max(0, rgb[0] - 45), max(0, rgb[1] - 45), max(0, rgb[2] - 45), 130)
            draw_art.ellipse([cx - hole_r, cy - hole_r, cx + hole_r, cy + hole_r], fill=hole_col)

    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=max(2, cell_size // 3)))
    base = Image.new("RGBA", (canvas_w, canvas_h), (bg_rgb[0], bg_rgb[1], bg_rgb[2], 255))
    combined = Image.alpha_composite(base, shadow_layer)
    combined = Image.alpha_composite(combined, art_layer)
    return combined.convert("RGB")


def render_printable_sheet(grid, palette_map, show_codes=True):
    h = len(grid)
    w = len(grid[0]) if h > 0 else 0
    counts = count_beads(grid)

    cell_size = max(18, min(30, 1100 // max(w, h, 1)))
    margin_left = 48
    margin_top = 60
    margin_right = 32

    legend_items = sorted(counts.items())
    cols_legend = 3
    legend_rows = (len(legend_items) + cols_legend - 1) // cols_legend if legend_items else 1
    legend_height = 60 + legend_rows * 30

    grid_w = w * cell_size
    grid_h = h * cell_size
    total_w = max(720, margin_left + grid_w + margin_right)
    total_h = margin_top + grid_h + legend_height + 30

    sheet = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)

    title_font = _load_font(18)
    label_font = _load_font(12)
    cell_font = _load_font(max(8, cell_size // 3))

    total_pieces = sum(counts.values())
    draw.text(
        (margin_left, 18),
        f"Molde Hama Beads Studio  |  Grade: {w} x {h} pinos  |  Total: {total_pieces} peças",
        fill=(15, 23, 42),
        font=title_font,
    )

    for y in range(h):
        for x in range(w):
            code = grid[y][x]
            x0 = margin_left + x * cell_size
            y0 = margin_top + y * cell_size
            if code is not None:
                info = palette_map.get(code, {"r": 120, "g": 120, "b": 120})
                rgb = (info["r"], info["g"], info["b"])
                draw.rectangle([x0, y0, x0 + cell_size, y0 + cell_size], fill=rgb)
                if show_codes:
                    txt_col = _contrast_text_color(rgb)
                    bbox = draw.textbbox((0, 0), code, font=cell_font)
                    tw = bbox[2] - bbox[0]
                    th = bbox[3] - bbox[1]
                    draw.text(
                        (x0 + (cell_size - tw) / 2, y0 + (cell_size - th) / 2 - 1),
                        code,
                        fill=txt_col,
                        font=cell_font,
                    )

    # Linhas da grade e numeração a cada 5 pinos
    for x in range(w + 1):
        px = margin_left + x * cell_size
        if x > 0 and x % 29 == 0:
            col, lw = (79, 70, 229), 3
        elif x > 0 and x % 5 == 0:
            col, lw = (71, 85, 105), 2
        else:
            col, lw = (203, 213, 225), 1
        draw.line([(px, margin_top), (px, margin_top + grid_h)], fill=col, width=lw)
        if x < w and ((x + 1) % 5 == 0 or x == 0):
            draw.text((px + 3, margin_top - 16), str(x + 1), fill=(71, 85, 105), font=label_font)

    for y in range(h + 1):
        py = margin_top + y * cell_size
        if y > 0 and y % 29 == 0:
            col, lw = (79, 70, 229), 3
        elif y > 0 and y % 5 == 0:
            col, lw = (71, 85, 105), 2
        else:
            col, lw = (203, 213, 225), 1
        draw.line([(margin_left, py), (margin_left + grid_w, py)], fill=col, width=lw)
        if y < h and ((y + 1) % 5 == 0 or y == 0):
            draw.text((12, py + 2), str(y + 2), fill=(71, 85, 105), font=label_font)

    # Legenda de cores no rodapé
    leg_y = margin_top + grid_h + 24
    draw.text((margin_left, leg_y), "Legenda de Cores:", fill=(15, 23, 42), font=title_font)

    col_width = (total_w - margin_left - margin_right) // cols_legend
    for idx, (code, qty) in enumerate(legend_items):
        r_idx = idx // cols_legend
        c_idx = idx % cols_legend
        lx = margin_left + c_idx * col_width
        ly = leg_y + 30 + r_idx * 28

        info = palette_map.get(code, {"name": "Desconhecida", "r": 120, "g": 120, "b": 120})
        rgb = (info["r"], info["g"], info["b"])
        draw.rectangle([lx, ly, lx + 18, ly + 18], fill=rgb, outline=(71, 85, 105), width=1)
        draw.text(
            (lx + 24, ly + 2),
            f"{code} - {info['name']} ({qty})",
            fill=(30, 41, 59),
            font=label_font,
        )

    return sheet 