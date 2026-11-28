import numpy as np
from PIL import Image

def _rgb_to_lab(rgb_array):
    rgb = rgb_array.astype(np.float32) / 255.0
    mask = rgb > 0.04045
    rgb_linear = np.where(mask, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)

    r, g, b = rgb_linear[..., 0], rgb_linear[..., 1], rgb_linear[..., 2]
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041

    x /= 0.95047
    y /= 1.00000
    z /= 1.08883

    epsilon = 0.008856
    kappa = 903.3

    fx = np.where(x > epsilon, np.cbrt(x), (kappa * x + 16.0) / 116.0)
    fy = np.where(y > epsilon, np.cbrt(y), (kappa * y + 16.0) / 116.0)
    fz = np.where(z > epsilon, np.cbrt(z), (kappa * z + 16.0) / 116.0)

    L = 116.0 * fy - 16.0
    a = 500.0 * (fx - fy)
    b_lab = 200.0 * (fy - fz)

    return np.stack([L, a, b_lab], axis=-1)

def convert_image_to_grid(uploaded_file, max_pins, palette, resampling_mode="pixel", remove_white_bg=False, white_threshold=240):
    img = Image.open(uploaded_file).convert("RGBA")
    orig_w, orig_h = img.size

    # Ajusta proporcionalmente pelo lado maior para caber no limite de placas
    if orig_w >= orig_h:
        target_width = max_pins
        target_height = max(1, round(max_pins * (orig_h / orig_w)))
    else:
        target_height = max_pins
        target_width = max(1, round(max_pins * (orig_w / orig_h)))

    resample = Image.Resampling.NEAREST if resampling_mode == "pixel" else Image.Resampling.BILINEAR
    img_small = img.resize((target_width, target_height), resample)
    pixels = np.array(img_small)

    palette_codes = [c["code"] for c in palette]
    palette_rgb = np.array([[c["r"], c["g"], c["b"]] for c in palette], dtype=np.float32)
    palette_lab = _rgb_to_lab(palette_rgb)

    grid = []
    for y in range(target_height):
        row = []
        for x in range(target_width):
            r, g, b, a = pixels[y, x]
            is_transparent = a < 128
            is_white = remove_white_bg and (r >= white_threshold and g >= white_threshold and b >= white_threshold)

            if is_transparent or is_white:
                row.append(None)
            else:
                pixel_lab = _rgb_to_lab(np.array([r, g, b], dtype=np.float32))
                distances = np.sum((palette_lab - pixel_lab) ** 2, axis=1)
                closest_idx = int(np.argmin(distances))
                row.append(palette_codes[closest_idx])
        grid.append(row)

    return grid, target_width, target_height