"""GitHub language colors — subset of commonly used languages."""

import re

LANGUAGE_COLORS: dict[str, str] = {
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Go": "#00ADD8",
    "Rust": "#dea584",
    "Java": "#b07219",
    "C": "#555555",
    "C++": "#f34b7d",
    "C#": "#178600",
    "Ruby": "#701516",
    "PHP": "#4F5D95",
    "Swift": "#F05138",
    "Kotlin": "#A97BFF",
    "Scala": "#c22d40",
    "Shell": "#89e051",
    "Lua": "#000080",
    "Perl": "#0298c3",
    "R": "#198CE7",
    "Dart": "#00B4AB",
    "Elixir": "#6e4a7e",
    "Clojure": "#db5855",
    "Haskell": "#5e5086",
    "OCaml": "#3be133",
    "Zig": "#ec915c",
    "Nim": "#ffc200",
    "Julia": "#a270ba",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "SCSS": "#c6538c",
    "Vue": "#41b883",
    "Svelte": "#ff3e00",
    "Objective-C": "#438eff",
    "PowerShell": "#012456",
    "Dockerfile": "#384d54",
    "Makefile": "#427819",
    "Nix": "#7e7eff",
    "HCL": "#844FBA",
    "Terraform": "#5c4ee5",
}

DEFAULT_COLOR = "#8b8b8b"


def get_language_color(language: str) -> str:
    return LANGUAGE_COLORS.get(language, DEFAULT_COLOR)


def get_accent_from_languages(languages: dict[str, float]) -> str:
    if not languages:
        return DEFAULT_COLOR
    top_lang = max(languages, key=languages.get)
    return get_language_color(top_lang)


# ---------------------------------------------------------------------------
# Editorial palette for the README cards (mirrors the tokens in style.css.j2)
# ---------------------------------------------------------------------------

EDITORIAL_PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#17130c", "bg2": "#20190f", "fg": "#f1e9db", "fg_mid": "#cabfac",
        "fg_dim": "#998e7c", "border": "#342a1b", "border_strong": "#453923",
        "accent": "#ff6a3c", "accent_ink": "#ff8a63",
    },
    "light": {
        "bg": "#f7f3ea", "bg2": "#efe7d7", "fg": "#1c1813", "fg_mid": "#4c4539",
        "fg_dim": "#847b6b", "border": "#e4dccb", "border_strong": "#d2c7b0",
        "accent": "#dd4d27", "accent_ink": "#b93c1c",
    },
}

# System stacks only: GitHub serves README images without external fonts, so the
# site's Instrument Serif / DM Sans / JetBrains Mono are named first and fall back.
SVG_SERIF = "'Instrument Serif', Georgia, 'Times New Roman', serif"
SVG_SANS = "'DM Sans', system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
SVG_MONO = "'JetBrains Mono', ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace"

_COLOR_RE = re.compile(r"^(#[0-9a-fA-F]{3,8}|[a-zA-Z]{3,20})$")


def safe_color(value: str | None) -> str | None:
    """A hex or named colour, or None. Keeps stray characters out of SVG/CSS."""
    value = (value or "").strip()
    return value if _COLOR_RE.match(value) else None


def _rgb(color: str) -> tuple[float, float, float] | None:
    h = color.lstrip("#")
    if not color.startswith("#") or len(h) not in (3, 6, 8):
        return None
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def _luminance(color: str) -> float | None:
    rgb = _rgb(color)
    if rgb is None:
        return None
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(a: str, b: str) -> float | None:
    la, lb = _luminance(a), _luminance(b)
    if la is None or lb is None:
        return None
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def editorial_palette(theme: str, accent_override: str | None = None) -> dict[str, str]:
    """Palette for one card variant. ``theme`` is "light" or anything else (dark).

    Beyond the site's tokens it adds the choices a README image needs:
    ``solid`` (fill of the button and monogram), ``on_accent`` (text on it),
    ``accent_text`` (accent used as small text) and ``label`` (small secondary text).
    """
    light = theme == "light"
    base = EDITORIAL_PALETTES["light" if light else "dark"]
    palette = dict(base)
    accent = safe_color(accent_override)
    if accent:
        palette["accent"] = accent
        palette["accent_ink"] = accent

    # Fill: the site's resting accent, except on light where white text on it is
    # under 4.5:1, so the cards use the site's deeper hover shade instead.
    palette["solid"] = accent or (base["accent_ink"] if light else base["accent"])
    ink, white = base["bg"] if not light else base["fg"], "#ffffff"
    best = white
    c_white, c_ink = contrast_ratio(white, palette["solid"]), contrast_ratio(ink, palette["solid"])
    if c_white is not None and c_ink is not None:
        best = white if c_white >= c_ink else ink
    palette["on_accent"] = best

    # Accent as small text: fall back to the theme's own accent when a custom one
    # would not read against the card.
    c_text = contrast_ratio(palette["accent_ink"], base["bg"])
    palette["accent_text"] = (
        palette["accent_ink"] if (c_text is None or c_text >= 3.0) else base["accent_ink"]
    )
    # Small secondary text: the site's dim token on dark; the mid token on light,
    # where the dim token is only 3.8:1.
    palette["label"] = base["fg_mid"] if light else base["fg_dim"]
    return palette
