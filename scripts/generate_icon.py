from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ICON_PATH = ROOT / "assets" / "doxweld.ico"


def _scale(pt: tuple[float, float], factor: float) -> tuple[float, float]:
    return (pt[0] * factor, pt[1] * factor)


def generate_icon() -> Path:
    size = 1024
    s = size / 64.0
    base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(base)

    draw.rounded_rectangle(
        (2 * s, 2 * s, 62 * s, 62 * s),
        radius=15 * s,
        fill=(22, 24, 32, 255),
    )

    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for step in range(18, 0, -1):
        r = step * 1.45 * s
        alpha = int((18 - step) * 2.2)
        gd.ellipse(
            (32 * s - r, 29 * s - r, 32 * s + r, 29 * s + r),
            fill=(240, 83, 54, alpha),
        )
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (2 * s, 2 * s, 62 * s, 62 * s),
        radius=15 * s,
        fill=255,
    )
    glow_clipped = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glow_clipped.paste(glow, (0, 0), mask)
    base = Image.alpha_composite(base, glow_clipped)
    draw = ImageDraw.Draw(base)

    draw.rounded_rectangle(
        (2.75 * s, 2.75 * s, 61.25 * s, 61.25 * s),
        radius=14.25 * s,
        outline=(255, 255, 255, 42),
        width=max(2, int(1.4 * s)),
    )

    upper_plate = [
        _scale((18, 16), s),
        _scale((29, 16), s),
        _scale((34.5, 16.9), s),
        _scale((39.2, 19.6), s),
        _scale((18, 42.4), s),
    ]
    draw.polygon(upper_plate, fill=(247, 248, 252, 255))

    lower_plate = [
        _scale((42.6, 25.0), s),
        _scale((44.6, 29.0), s),
        _scale((44.8, 33.4), s),
        _scale((43.4, 38.6), s),
        _scale((40.2, 43.2), s),
        _scale((35.6, 46.4), s),
        _scale((29.2, 47.8), s),
        _scale((19.2, 47.8), s),
    ]
    draw.polygon(lower_plate, fill=(226, 230, 240, 242))

    draw.line(
        [_scale((14.2, 47.8), s), _scale((46.4, 15.6), s)],
        fill=(224, 68, 40, 255),
        width=int(6.2 * s),
    )
    cap_r = 3.1 * s
    for cx, cy, col in (
        (14.2, 47.8, (212, 59, 31, 255)),
        (46.4, 15.6, (255, 132, 82, 255)),
    ):
        draw.ellipse(
            (cx * s - cap_r, cy * s - cap_r, cx * s + cap_r, cy * s + cap_r),
            fill=col,
        )

    draw.line(
        [_scale((17.8, 44.2), s), _scale((42.8, 19.2), s)],
        fill=(255, 214, 194, 215),
        width=max(2, int(1.4 * s)),
    )

    draw.rounded_rectangle(
        (22.2 * s, 21.8 * s, 30.2 * s, 24.4 * s),
        radius=1.3 * s,
        fill=(22, 24, 32, 255),
    )
    draw.rounded_rectangle(
        (22.2 * s, 26.8 * s, 26.4 * s, 29.4 * s),
        radius=1.3 * s,
        fill=(224, 68, 40, 255),
    )

    final_img = base.resize((512, 512), Image.Resampling.LANCZOS)
    ICON_PATH.parent.mkdir(parents=True, exist_ok=True)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    final_img.save(ICON_PATH, format="ICO", sizes=sizes)
    return ICON_PATH


if __name__ == "__main__":
    out = generate_icon()
    print(f"Icon saved: {out}")
