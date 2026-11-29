from PIL import Image


def _perceptual_distance(rgb1, rgb2):
    r1, g1, b1 = rgb1
    r2, g2, b2 = rgb2
    rmean = (r1 + r2) / 2.0
    dr = r1 - r2
    dg = g1 - g2
    db = b1 - b2
    return (
        (2.0 + rmean / 256.0) * dr * dr
        + 4.0 * dg * dg
        + (2.0 + (255.0 - rmean) / 256.0) * db * db
    )


def _find_nearest_code(rgb, palette_list, cache):
    if rgb in cache:
        return cache[rgb]

    best_code = palette_list[0]["code"]
    best_dist = float("inf")
    for c in palette_list:
        d = _perceptual_distance(rgb, (c["r"], c["g"], c["b"]))
        if d < best_dist:
            best_dist = d
            best_code = c["code"]

    cache[rgb] = best_code
    return best_code


def convert_image_to_grid(
    uploaded_file,
    max_pins,
    palette_list,
    img_type="pixel",
    remove_white_bg=True,
    white_threshold=240,
    max_colors=0,
):
    img = Image.open(uploaded_file).convert("RGBA")
    orig_w, orig_h = img.size

    scale = max_pins / float(max(orig_w, orig_h, 1))
    new_w = max(1, int(round(orig_w * scale)))
    new_h = max(1, int(round(orig_h * scale)))

    resample_mode = (
        Image.Resampling.NEAREST if img_type == "pixel" else Image.Resampling.LANCZOS
    )
    resized = img.resize((new_w, new_h), resample=resample_mode)
    pixels = list(resized.getdata())

    # Separa pixels válidos (opacos e fora do fundo branco) antes de quantizar
    valid_indices = []
    valid_rgbs = []
    for idx, (r, g, b, a) in enumerate(pixels):
        if a < 128:
            continue
        if remove_white_bg and r >= white_threshold and g >= white_threshold and b >= white_threshold:
            continue
        valid_indices.append(idx)
        valid_rgbs.append((r, g, b))

    grid = [[None for _ in range(new_w)] for _ in range(new_h)]
    if not valid_rgbs or not palette_list:
        return grid, new_w, new_h

    # Redução automática de cores (quantização apenas nos pixels da arte)
    if max_colors and max_colors > 0:
        strip = Image.new("RGB", (len(valid_rgbs), 1))
        strip.putdata(valid_rgbs)
        quantized = strip.quantize(
            colors=max(1, int(max_colors)),
            method=Image.Quantize.MEDIANCUT,
        ).convert("RGB")
        mapped_rgbs = list(quantized.getdata())
    else:
        mapped_rgbs = valid_rgbs

    nearest_cache = {}
    for flat_idx, rgb in zip(valid_indices, mapped_rgbs):
        y = flat_idx // new_w
        x = flat_idx % new_w
        grid[y][x] = _find_nearest_code(rgb, palette_list, nearest_cache)

    return grid, new_w, new_h