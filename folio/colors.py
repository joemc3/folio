"""GitHub language colors — subset of commonly used languages."""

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
        "accent": "#ff6a3c",
    },
    "light": {
        "bg": "#f7f3ea", "bg2": "#efe7d7", "fg": "#1c1813", "fg_mid": "#4c4539",
        "fg_dim": "#847b6b", "border": "#e4dccb", "border_strong": "#d2c7b0",
        "accent": "#dd4d27",
    },
}

# System stacks only: GitHub serves README images without external fonts, so the
# site's Instrument Serif / DM Sans / JetBrains Mono are named first and fall back.
SVG_SERIF = "'Instrument Serif', Georgia, 'Times New Roman', serif"
SVG_SANS = "'DM Sans', system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
SVG_MONO = "'JetBrains Mono', ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace"


def editorial_palette(theme: str, accent_override: str | None = None) -> dict[str, str]:
    """Palette for one card variant. ``theme`` is "light" or anything else (dark)."""
    palette = dict(EDITORIAL_PALETTES["light" if theme == "light" else "dark"])
    if accent_override:
        palette["accent"] = accent_override
    # Text on an accent fill: white on the light accent, ink on the lighter dark
    # accent (white on #ff6a3c is under 3:1). A custom accent keeps white, as the site does.
    palette["on_accent"] = (
        palette["bg"] if (theme != "light" and not accent_override) else "#ffffff"
    )
    return palette
