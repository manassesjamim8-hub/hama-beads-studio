from collections import Counter
from PIL import Image, ImageDraw, ImageFont

def count_beads(grid):
    flat = [cell for row in grid for cell in row if cell is not None]
    return dict(Counter(flat))

def _get_contrast_color(r, g, b):
    luminance = (0.299 * r + 0.587 * g + 0.114 * b)
    return (20, 20, 20) if luminance > 140 else (245, 245, 245)

def render_grid_image(grid, palette_map, mode="beads", cell_size=24, show_guides=True, show_codes=False):
    height = len(grid)
    width = len(grid[0]) if height > 0 else 0

    img_w = width * cell_size + 1
    img_h = height * cell_size + 1

    bg_color = (242, 244, 247)
    canvas = Image.new("RGB", (img_w, img_h), bg_color)
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()

    for y in range(height):
        for x in range(width):
            x0 = x * cell_size
            y0 = y * cell_size
            x1 = x0 + cell_size
            y1 = y0 + cell_size

            code = grid[y][x]
            if code and code in palette_map:
                c = palette_map[code]
                rgb = (c["r"], c["g"], c["b"])

                if mode == "squares":
                    draw.rectangle([x0, y0, x1, y1], fill=rgb, outline=(190, 195, 200))
                else:
                    pad = max(1, cell_size // 14)
                    draw.ellipse([x0 + pad, y0 + pad, x1 - pad, y1 - pad], fill=rgb, outline=(70, 70, 70))
                    if not show_codes:
                        hole_r = max(2, cell_size // 6)
                        cx, cy = x0 + cell_size // 2, y0 + cell_size // 2
                        draw.ellipse([cx - hole_r, cy - hole_r, cx + hole_r, cy + hole_r], fill=bg_color)

                if show_codes and cell_size >= 22:
                    txt_color = _get_contrast_color(*rgb)
                    draw.text((x0 + 3, y0 + (cell_size // 2) - 5), code, fill=txt_color, font=font)
            else:
                draw.rectangle([x0, y0, x1, y1], outline=(222, 225, 230))
                cx, cy = x0 + cell_size // 2, y0 + cell_size // 2
                draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(195, 200, 208))

    if show_guides:
        for x in range(0, width + 1, 5):
            px = x * cell_size
            draw.line([(px, 0), (px, img_h)], fill=(110, 120, 135), width=2)
        for y in range(0, height + 1, 5):
            py = y * cell_size
            draw.line([(0, py), (img_w, py)], fill=(110, 120, 135), width=2)

    return canvas

def render_printable_sheet(grid, palette_map):
    counts = count_beads(grid)
    grid_img = render_grid_image(grid, palette_map, mode="squares", cell_size=28, show_guides=True, show_codes=True)

    legend_width = 280
    min_height = max(grid_img.height + 40, (len(counts) * 32) + 80)
    sheet = Image.new("RGB", (grid_img.width + legend_width + 40, min_height), (255, 255, 255))
    sheet.paste(grid_img, (20, 20))

    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    lx = grid_img.width + 40
    ly = 20

    draw.text((lx, ly), f"LISTA DE MATERIAIS (Total: {sum(counts.values())})", fill=(20, 20, 20), font=font)
    ly += 28

    for code, qty in sorted(counts.items()):
        c = palette_map.get(code, {"name": code, "r": 200, "g": 200, "b": 200})
        draw.rectangle([lx, ly, lx + 20, ly + 20], fill=(c["r"], c["g"], c["b"]), outline=(50, 50, 50))
        draw.text((lx + 28, ly + 4), f"{code} - {c['name']}: {qty} un.", fill=(30, 30, 30), font=font)
        ly += 28

    return sheet