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
        d = _perceptual_distance(rgb, (int(c["r"]), int(c["g"]), int(c["b"])))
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
    max_pins = max(1, min(116, int(max_pins or 29)))
    white_threshold = max(0, min(255, int(white_threshold or 240)))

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

    unique_count = len(set(valid_rgbs))
    if max_colors and int(max_colors) > 0:
        target_colors = max(1, min(int(max_colors), unique_count))
        strip = Image.new("RGB", (len(valid_rgbs), 1))
        strip.putdata(valid_rgbs)
        quantized = strip.quantize(
            colors=target_colors,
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
