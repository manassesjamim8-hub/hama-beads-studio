from PIL import Image, ImageDraw, ImageFilter
from collections import Counter

def count_beads(grid):
    counts = Counter()
    for row in grid:
        for cell in row:
            if cell is not None:
                counts[cell] += 1
    return dict(counts)

def flood_fill(grid, start_x, start_y, target_code):
    h = len(grid)
    w = len(grid[0]) if h > 0 else 0
    if not (0 <= start_y < h and 0 <= start_x < w):
        return False

    original_code = grid[start_y][start_x]
    if original_code == target_code:
        return False

    stack = [(start_x, start_y)]
    visited = set()
    while stack:
        x, y = stack.pop()
        if (x, y) in visited:
            continue
        visited.add((x, y))
        if grid[y][x] == original_code:
            grid[y][x] = target_code
            if x > 0: stack.append((x - 1, y))
            if x < w - 1: stack.append((x + 1, y))
            if y > 0: stack.append((x, y - 1))
            if y < h - 1: stack.append((x, y + 1))
    return True

def calculate_art_difficulty(grid, palette_map):
    counts = count_beads(grid)
    total_beads = sum(counts.values())
    unique_colors = len(counts)
    score = total_beads + (unique_colors * 35)

    if total_beads >= 1500 or score >= 2100:
        return "Rank S", "👑", 250
    elif total_beads >= 700 or score >= 1000:
        return "Rank A", "💎", 180
    elif total_beads >= 250 or score >= 400:
        return "Rank B", "🔥", 130
    else:
        return "Rank C", "⭐", 90

def render_grid_image(grid, palette_map, mode="beads", cell_size=22, show_guides=True, show_codes=False):
    h = len(grid)
    w = len(grid[0]) if h > 0 else 0
    img_w = w * cell_size
    img_h = h * cell_size

    bg_color = (245, 247, 250)
    img = Image.new("RGB", (img_w, img_h), bg_color)
    draw = ImageDraw.Draw(img)

    for y in range(h):
        for x in range(w):
            code = grid[y][x]
            x0 = x * cell_size
            y0 = y * cell_size
            x1 = x0 + cell_size
            y1 = y0 + cell_size

            if code is None:
                cx = x0 + cell_size // 2
                cy = y0 + cell_size // 2
                r_peg = max(1, cell_size // 12)
                draw.ellipse([cx - r_peg, cy - r_peg, cx + r_peg, cy + r_peg], fill=(208, 213, 221))
            else:
                c_info = palette_map.get(code, {"r": 120, "g": 120, "b": 120})
                rgb = (c_info["r"], c_info["g"], c_info["b"])

                if mode == "squares":
                    draw.rectangle([x0, y0, x1 - 1, y1 - 1], fill=rgb)
                else:
                    # Bead redonda nítida preenchendo bem a célula, com contorno sutil e furo discreto
                    pad = 1
                    outline_col = (max(0, rgb[0] - 55), max(0, rgb[1] - 55), max(0, rgb[2] - 55))
                    draw.ellipse([x0 + pad, y0 + pad, x1 - pad - 1, y1 - pad - 1], fill=rgb, outline=outline_col)

                    # Furo central bem pequeno e sutil (não apaga a cor da bead)
                    if cell_size >= 14:
                        hole_r = max(1, cell_size // 11)
                        cx = x0 + cell_size // 2
                        cy = y0 + cell_size // 2
                        hole_col = (max(0, rgb[0] - 75), max(0, rgb[1] - 75), max(0, rgb[2] - 75))
                        draw.ellipse([cx - hole_r, cy - hole_r, cx + hole_r, cy + hole_r], fill=hole_col)

                if show_codes and cell_size >= 18:
                    brightness = (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) / 1000
                    txt_col = (255, 255, 255) if brightness < 140 else (15, 15, 15)
                    draw.text((x0 + 3, y0 + 3), code, fill=txt_col)

    if show_guides:
        for x in range(w + 1):
            col_line = (115, 120, 132) if x % 5 == 0 else (224, 227, 232)
            width_line = 2 if x % 5 == 0 else 1
            draw.line([(x * cell_size, 0), (x * cell_size, img_h)], fill=col_line, width=width_line)
        for y in range(h + 1):
            col_line = (115, 120, 132) if y % 5 == 0 else (224, 227, 232)
            width_line = 2 if y % 5 == 0 else 1
            draw.line([(0, y * cell_size), (img_w, y * cell_size)], fill=col_line, width=width_line)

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
    """Folha de molde quadriculada de alta nitidez para impressão e montagem."""
    counts = count_beads(grid)
    grid_img = render_grid_image(grid, palette_map, mode="squares", cell_size=26, show_guides=True, show_codes=show_codes)
    gw, gh = grid_img.size

    legend_w = 340
    total_w = gw + legend_w + 40
    total_h = max(gh + 60, len(counts) * 34 + 120)

    sheet = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    sheet.paste(grid_img, (20, 40))

    draw = ImageDraw.Draw(sheet)
    lx = gw + 40
    draw.text((lx, 20), "LISTA DE CORES E QUANTIDADES", fill=(20, 20, 20))
    draw.line([(lx, 42), (total_w - 20, 42)], fill=(180, 180, 180), width=2)

    y_cursor = 56
    total_beads = 0
    for code, qty in sorted(counts.items()):
        c_info = palette_map.get(code, {"name": "Desconhecida", "r": 120, "g": 120, "b": 120})
        rgb = (c_info["r"], c_info["g"], c_info["b"])
        draw.rectangle([lx, y_cursor, lx + 22, y_cursor + 22], fill=rgb, outline=(50, 50, 50))
        draw.text((lx + 32, y_cursor + 4), f"{code} - {c_info['name']}: {qty} un.", fill=(30, 30, 30))
        y_cursor += 32
        total_beads += qty

    draw.line([(lx, y_cursor + 6), (total_w - 20, y_cursor + 6)], fill=(180, 180, 180), width=2)
    draw.text((lx, y_cursor + 16), f"TOTAL DE BEADS: {total_beads} pecas", fill=(0, 0, 0))
    return sheet