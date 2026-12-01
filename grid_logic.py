import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def render_showcase_post(
    board_image: Image.Image,
    title: str = "",
    subtitle: str = "",
    canvas_size: tuple[int, int] = (1080, 1080),
    bg_color: tuple[int, int, int] = (8, 10, 15),
    shadow_offset: tuple[int, int] = (0, 24),
    shadow_blur: int = 38,
    shadow_opacity: int = 215,
    padding: int = 120,
) -> Image.Image:
    """Renderiza um post da vitrine/galeria sobre fundo preto profundo com sombra realista."""
    width, height = canvas_size
    canvas = Image.new("RGBA", (width, height), (*bg_color, 255))

    # Luz ambiente suave ao centro para destacar o recorte da peca sobre o fundo escuro
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    cx, cy = width // 2, int(height * 0.48)
    radius = int(min(width, height) * 0.42)
    for r in range(radius, 0, -16):
        alpha = int(18 * (1 - r / radius) ** 2)
        glow_draw.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            fill=(30, 41, 59, alpha),
        )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=45))
    canvas = Image.alpha_composite(canvas, glow)

    src = board_image.convert("RGBA")
    top_reserve = 70 if title else 24
    bottom_reserve = 90 if subtitle else 24
    avail_w = max(120, width - 2 * padding)
    avail_h = max(120, height - padding - top_reserve - bottom_reserve)

    scale = min(avail_w / max(1, src.width), avail_h / max(1, src.height))
    new_w = max(1, int(round(src.width * scale)))
    new_h = max(1, int(round(src.height * scale)))
    resized = src.resize((new_w, new_h), Image.Resampling.LANCZOS)

    paste_x = (width - new_w) // 2
    paste_y = top_reserve + (avail_h - new_h) // 2

    # Sombra realista multi-camada (contato + difusa)
    shadow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    alpha_mask = resized.split()[3] if resized.mode == "RGBA" else Image.new("L", (new_w, new_h), 255)

    # Camada 1: sombra difusa ampla
    diffuse_mask = Image.new("L", (width, height), 0)
    diffuse_mask.paste(alpha_mask, (paste_x + shadow_offset[0], paste_y + shadow_offset[1]))
    diffuse_blur = diffuse_mask.filter(ImageFilter.GaussianBlur(radius=max(1, shadow_blur)))
    diffuse_arr = np.array(diffuse_blur, dtype=np.float32) * (shadow_opacity / 255.0)

    # Camada 2: sombra de contato mais concentrada logo abaixo da peca
    contact_mask = Image.new("L", (width, height), 0)
    contact_mask.paste(alpha_mask, (paste_x, paste_y + max(6, shadow_offset[1] // 2)))
    contact_blur = contact_mask.filter(ImageFilter.GaussianBlur(radius=max(1, shadow_blur // 3)))
    contact_arr = np.array(contact_blur, dtype=np.float32) * min(1.0, (shadow_opacity * 0.65) / 255.0)

    combined_alpha = np.clip(diffuse_arr + contact_arr, 0, 255).astype(np.uint8)
    shadow_rgba = np.zeros((height, width, 4), dtype=np.uint8)
    shadow_rgba[..., 0] = 0
    shadow_rgba[..., 1] = 0
    shadow_rgba[..., 2] = 0
    shadow_rgba[..., 3] = combined_alpha
    shadow_layer = Image.fromarray(shadow_rgba, mode="RGBA")

    canvas = Image.alpha_composite(canvas, shadow_layer)
    canvas.paste(resized, (paste_x, paste_y), resized)

    if title or subtitle:
        draw = ImageDraw.Draw(canvas)
        if title:
            draw.text((padding, 24), title, fill=(248, 250, 252, 255))
        if subtitle:
            draw.text((padding, height - 52), subtitle, fill=(148, 163, 184, 255))

    return canvas.convert("RGB")
