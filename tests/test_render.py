"""Tests for folio.render — Jinja2 rendering engine."""

from __future__ import annotations

import re
from datetime import datetime, timezone

import pytest

from folio.config import ProfileConfig, ProfileSection, ThemeSection, StatsSection
from folio.github import RepoData, SiteLink, StatsData, UserProfile
from folio.summarize import EnrichedData


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_user() -> UserProfile:
    return UserProfile(
        login="testdev",
        name="Test Developer",
        avatar_url="https://avatars.githubusercontent.com/u/12345",
        bio="Open source enthusiast",
        followers=42,
        following=10,
    )


def _make_public_repo() -> RepoData:
    return RepoData(
        name="public-project",
        full_name="testdev/public-project",
        description="A public open-source tool",
        language="Python",
        stars=10,
        last_updated=datetime(2024, 1, 1, tzinfo=timezone.utc),
        is_fork=False,
        is_private=False,
        fork_parent=None,
        private_reason=None,
        html_url="https://github.com/testdev/public-project",
        readme_text="# Public Project\nA nice tool.",
        recent_commits=["Initial commit", "Add feature X"],
        homepage="https://public-project.example",
        link=SiteLink(label="View site", url="https://public-project.example"),
    )


def _make_private_repo() -> RepoData:
    return RepoData(
        name="secret-tool",
        full_name="testdev/secret-tool",
        description="Confidential project",
        language="Go",
        stars=0,
        last_updated=datetime(2024, 2, 1, tzinfo=timezone.utc),
        is_fork=False,
        is_private=True,
        fork_parent=None,
        private_reason="Under NDA",
        html_url="https://github.com/testdev/secret-tool",
    )


def _make_fork_repo() -> RepoData:
    return RepoData(
        name="forked-lib",
        full_name="testdev/forked-lib",
        description="Fork of a popular library",
        language="TypeScript",
        stars=0,
        last_updated=datetime(2024, 3, 1, tzinfo=timezone.utc),
        is_fork=True,
        is_private=False,
        fork_parent="upstream/forked-lib",
        private_reason=None,
        html_url="https://github.com/testdev/forked-lib",
    )


def _make_stats() -> StatsData:
    from folio.github import ContribDay

    return StatsData(
        commits=150,
        pull_requests=25,
        issues=10,
        streak_days=7,
        languages={"Python": 0.6, "Go": 0.3, "TypeScript": 0.1},
        contribution_weeks=[[ContribDay(count=(i % 5), level=(i % 5)) for i in range(7)]],
        contribution_total=42,
    )


def _make_config() -> ProfileConfig:
    raw = {
        "profile": {
            "name": "Test Developer",
            "tagline": "Building cool things",
            "location": "Austin, TX",
            "avatar": None,
            "social": {},
        },
        "ai": {
            "provider": "anthropic",
            "model": "claude-sonnet-4-6",
        },
        "theme": {
            "name": "dark",
            "accent": None,
        },
        "stats": {
            "range": "3mo",
            "show": ["commits", "pull_requests"],
        },
    }
    return ProfileConfig.model_validate(raw)


def _make_enriched_data() -> EnrichedData:
    public_repo = _make_public_repo()
    private_repo = _make_private_repo()
    fork_repo = _make_fork_repo()
    user = _make_user()
    stats = _make_stats()

    return EnrichedData(
        user=user,
        repos=[public_repo, private_repo, fork_repo],
        stats=stats,
        summaries={
            "testdev/public-project": "A very useful tool for developers. It solves the hard problem of X.",
        },
        fork_diffs={
            "testdev/forked-lib": "I added async support and fixed a memory leak in the parser.",
        },
    )


# ---------------------------------------------------------------------------
# Tests: render_profile
# ---------------------------------------------------------------------------

class TestRenderProfile:
    """Tests for render_profile()."""

    def test_returns_valid_html_with_doctype(self):
        from folio.render import render_profile

        data = _make_enriched_data()
        config = _make_config()
        result = render_profile(data, config)

        assert result.strip().startswith("<!DOCTYPE html>")

    def test_contains_user_name_in_h1(self):
        from folio.render import render_profile

        data = _make_enriched_data()
        config = _make_config()
        result = render_profile(data, config)

        assert "<h1>" in result
        assert "Test Developer" in result

    def test_public_repo_has_link_to_html_url(self):
        from folio.render import render_profile

        data = _make_enriched_data()
        config = _make_config()
        result = render_profile(data, config)

        assert "https://github.com/testdev/public-project" in result
        assert 'href="https://github.com/testdev/public-project"' in result

    def test_private_repo_shows_private_reason(self):
        from folio.render import render_profile

        data = _make_enriched_data()
        config = _make_config()
        result = render_profile(data, config)

        assert "Under NDA" in result

    def test_private_repo_has_no_link(self):
        from folio.render import render_profile

        data = _make_enriched_data()
        config = _make_config()
        result = render_profile(data, config)

        # The private repo's html_url should NOT appear as a link
        assert 'href="https://github.com/testdev/secret-tool"' not in result

    def test_fork_shows_fork_diff_text(self):
        from folio.render import render_profile

        data = _make_enriched_data()
        config = _make_config()
        result = render_profile(data, config)

        assert "async support" in result or "memory leak" in result

    def test_tagline_in_output(self):
        from folio.render import render_profile

        data = _make_enriched_data()
        config = _make_config()
        result = render_profile(data, config)

        assert "Building cool things" in result


# ---------------------------------------------------------------------------
# Tests: render_readme
# ---------------------------------------------------------------------------

class TestRenderReadme:
    """Tests for render_readme()."""

    def test_returns_non_empty_markdown(self):
        from folio.render import render_readme

        data = _make_enriched_data()
        config = _make_config()
        result = render_readme(data, config)

        assert result.strip() != ""

    def test_contains_generated_by_folio_comment(self):
        from folio.render import render_readme

        data = _make_enriched_data()
        config = _make_config()
        result = render_readme(data, config)

        assert "Generated by Folio" in result

    def test_contains_user_name(self):
        from folio.render import render_readme

        data = _make_enriched_data()
        config = _make_config()
        result = render_readme(data, config)

        assert "Test Developer" in result

    def test_readme_is_minimal_teaser(self):
        """README should be a hero card + link, not a full repo listing."""
        from folio.render import render_readme

        data = _make_enriched_data()
        config = _make_config()
        result = render_readme(data, config)

        # Should have hero SVG link and CTA
        assert "hero.svg" in result
        assert "Full profile" in result
        # Should NOT list individual repos
        assert "public-project" not in result
        assert "secret-tool" not in result


# ---------------------------------------------------------------------------
# Tests: render_style
# ---------------------------------------------------------------------------

class TestRenderStyle:
    """Tests for render_style()."""

    def test_returns_css_with_font_family(self):
        from folio.render import render_style

        data = _make_enriched_data()
        config = _make_config()
        result = render_style(data, config)

        assert "font-family" in result

    def test_css_has_accent_var(self):
        from folio.render import render_style

        data = _make_enriched_data()
        config = _make_config()
        result = render_style(data, config)

        assert "--accent:" in result

    def test_accent_defaults_to_terracotta_when_auto(self):
        from folio.render import render_style

        data = _make_enriched_data()
        config = _make_config()
        # config has accent=None which now falls through to the designed
        # Editorial terracotta rather than a language-derived color.
        result = render_style(data, config)

        assert "#ff6a3c" in result  # dark Editorial accent

    def test_accent_explicit_override(self):
        from folio.render import render_style

        data = _make_enriched_data()
        # Create config with explicit accent
        raw = {
            "profile": {"name": "Test", "social": {}},
            "ai": {"provider": "anthropic", "model": "claude-sonnet-4-6"},
            "theme": {"name": "dark", "accent": "#ff5500"},
            "stats": {"range": "3mo", "show": []},
        }
        config = ProfileConfig.model_validate(raw)
        result = render_style(data, config)

        assert "#ff5500" in result


# ---------------------------------------------------------------------------
# Tests: Editorial redesign contract
# ---------------------------------------------------------------------------

class TestEditorialProfile:
    """Behavioral contract for the Editorial (1A) profile page."""

    def test_no_stars_anywhere(self):
        from folio.render import render_profile
        result = render_profile(_make_enriched_data(), _make_config())
        assert "★" not in result
        assert "stars" not in result.lower()

    def test_name_links_to_live_site_and_code_links_to_github(self):
        from folio.render import render_profile
        result = render_profile(_make_enriched_data(), _make_config())
        # name -> live site, "Code" -> GitHub: two different destinations
        assert re.search(r'<a class="work-name" href="https://public-project\.example">public-project</a>', result)
        assert re.search(r'<a class="work-code" href="https://github\.com/testdev/public-project">', result)
        # the site is not linked a second time as a pill
        assert result.count('href="https://public-project.example"') == 1
        assert "work-link" not in re.sub(r"<style.*?</style>", "", result, flags=re.S)

    def test_name_links_to_github_when_no_live_site(self):
        from folio.render import render_profile
        data = _make_enriched_data()
        data.repos[0].link = None
        data.repos[0].homepage = None
        result = render_profile(data, _make_config())
        assert re.search(r'<a class="work-name" href="https://github\.com/testdev/public-project">', result)
        assert re.search(r'<a class="work-code" href="https://github\.com/testdev/public-project">', result)

    def test_forked_public_repo_without_site_keeps_both_links_to_github(self):
        from folio.render import render_profile
        result = render_profile(_make_enriched_data(), _make_config())
        assert re.search(r'<a class="work-name" href="https://github\.com/testdev/forked-lib">', result)
        assert re.search(r'<a class="work-code" href="https://github\.com/testdev/forked-lib">', result)

    def test_private_repo_link_still_shown_as_pill(self):
        from folio.render import render_profile
        data = _make_enriched_data()
        data.repos[1].link = SiteLink(label="App Store", url="https://apps.example/secret")
        result = render_profile(data, _make_config())
        assert re.search(r'<a class="work-link" href="https://apps\.example/secret">App Store', result)
        assert 'href="https://github.com/testdev/secret-tool"' not in result

    def test_second_link_absent_for_private_repo(self):
        # secret-tool has no link -> its label must not appear as a second link
        from folio.render import render_profile
        result = render_profile(_make_enriched_data(), _make_config())
        assert "secret-tool" in result            # still listed
        assert 'href="https://github.com/testdev/secret-tool"' not in result

    def test_heatmap_cells_present(self):
        from folio.render import render_profile
        result = render_profile(_make_enriched_data(), _make_config())
        assert "heat-cell" in result              # css class used by each day cell

    def test_available_for_work_badge_conditional(self):
        from folio.render import render_profile
        # default config: available_for_work False -> no badge
        assert "Available for work" not in render_profile(_make_enriched_data(), _make_config())
        raw = {
            "profile": {"name": "T", "available_for_work": True, "social": {}},
            "ai": {"provider": "anthropic", "model": "claude-sonnet-4-6"},
            "theme": {"name": "dark", "accent": None},
            "stats": {"range": "3mo", "show": ["commits"]},
        }
        cfg = ProfileConfig.model_validate(raw)
        assert "Available for work" in render_profile(_make_enriched_data(), cfg)

    def test_activity_header_reads_months_not_weeks(self):
        """Activity section header should read 'last N months', derived from
        stats.activity_range (3mo -> 3), not a count of contribution_weeks."""
        from folio.render import render_profile

        data = _make_enriched_data()
        config = _make_config()  # activity_range defaults to "3mo"
        result = render_profile(data, config)

        match = re.search(r'<span class="label">(Activity.*?)</span>', result)
        assert match is not None
        assert match.group(1) == "Activity — last 3 months"

    def test_render_profile_does_not_raise_on_empty_name_and_login(self):
        """If both the resolved display name and the GitHub login are empty
        strings, the masthead h1 and avatar monogram must not raise
        IndexError — they should fall back to '?'."""
        from folio.render import render_profile

        empty_user = UserProfile(
            login="",
            name="",
            avatar_url="",
            bio=None,
            followers=0,
            following=0,
        )
        data = EnrichedData(
            user=empty_user,
            repos=[],
            stats=None,
            summaries={},
            fork_diffs={},
        )
        # profile.name is left unset (defaults to "") so full_name resolves
        # to (user.name or user.login), which is also "".
        raw = {
            "profile": {"social": {}},
            "ai": {"provider": "anthropic", "model": "claude-sonnet-4-6"},
            "theme": {"name": "dark", "accent": None},
            "stats": {"range": "3mo", "show": []},
        }
        config = ProfileConfig.model_validate(raw)

        result = render_profile(data, config)

        assert isinstance(result, str)
        assert "?" in result


# ---------------------------------------------------------------------------
# Tests: button hover with a custom accent
# ---------------------------------------------------------------------------

def _style_for(accent):
    from folio.render import render_style
    raw = {
        "profile": {"name": "Test", "social": {}},
        "ai": {"provider": "anthropic", "model": "claude-sonnet-4-6"},
        "theme": {"name": "dark", "accent": accent},
        "stats": {"range": "3mo", "show": []},
    }
    return render_style(_make_enriched_data(), ProfileConfig.model_validate(raw))


class TestAccentHover:
    def test_custom_accent_hover_is_darker_than_resting(self):
        css = _style_for("#ff5500")
        block = css[css.index("Explicit accent override"):]
        assert "--accent: #ff5500;" in block
        m = re.search(r"--accent-ink: color-mix\(in srgb, #ff5500 (\d+)%, #000\);", block)
        assert m, "hover ink must be a darkened mix of the accent, not the accent itself"
        assert 50 < int(m.group(1)) < 100
        assert "--accent-ink: #ff5500;" not in block
        # the solid button still switches to the ink on hover
        assert re.search(r"\.btn-solid:hover\s*{\s*background: var\(--accent-ink\);", css)

    def test_no_custom_accent_leaves_themed_hover_untouched(self):
        css = _style_for(None)
        assert "Explicit accent override" not in css
        assert "color-mix" not in css
        assert "--accent-ink: #ff8a63;" in css      # dark theme default
        assert "--accent-ink: #b93c1c;" in css      # light theme default

    def test_auto_accent_is_not_an_override(self):
        assert "color-mix" not in _style_for("auto")


class TestAllZeroActivity:
    def test_all_zero_calendar_renders_activity_with_empty_cells(self):
        from folio.github import ContribDay
        from folio.render import render_profile
        data = _make_enriched_data()
        data.stats.contribution_weeks = [[ContribDay(count=0, level=0) for _ in range(7)]]
        data.stats.contribution_total = 0
        html = render_profile(data, _make_config())
        assert "0 contributions" in html
        assert html.count('class="heat-cell" data-level="0"') >= 7


# ---------------------------------------------------------------------------
# Tests: README and SVG cards in the Editorial look
# ---------------------------------------------------------------------------

import xml.etree.ElementTree as ET

CARDS = ["hero", "stats_card", "language_chart"]


def _card_config(theme="auto", accent=None, name="Test Developer", show=None, available=False):
    return ProfileConfig.model_validate({
        "profile": {"name": name, "tagline": "Building cool things", "social": {},
                    "available_for_work": available},
        "ai": {"provider": "anthropic", "model": "claude-sonnet-4-6"},
        "theme": {"name": theme, "accent": accent},
        "stats": {"range": "3mo",
                  "show": ["commits", "pull_requests", "issues", "streak", "top_languages"]
                  if show is None else show},
    })


def _card_data(languages=None):
    data = _make_enriched_data()
    data.stats.languages = languages or {"Python": 60.0, "Go": 30.0, "TypeScript": 10.0}
    return data


def _svg(card, variant, config=None, data=None):
    from folio.render import render_svg
    return render_svg(f"{card}.svg.j2", data or _card_data(), config or _card_config(), variant=variant)


class TestReadmeCards:
    @pytest.mark.parametrize("variant", ["light", "dark"])
    @pytest.mark.parametrize("card", CARDS)
    def test_card_is_well_formed_svg(self, card, variant):
        root = ET.fromstring(_svg(card, variant))
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        assert root.get("viewBox")

    @pytest.mark.parametrize("card", CARDS)
    def test_card_uses_nothing_github_strips(self, card):
        # README images render as <img>: no scripts, no foreign content, no external
        # fonts/styles/images, no animation.
        svg = _svg(card, "dark").lower()
        for banned in ("<script", "<foreignobject", "@import", "@font-face", "<style",
                       "http://", "https://", "<image", "<animate", "onload=", "javascript:"):
            if banned == "http://":
                svg = svg.replace("http://www.w3.org/2000/svg", "")
            assert banned not in svg, banned

    def test_hostile_name_and_tagline_cannot_break_the_svg(self):
        config = _card_config(name='A&B <script>alert(1)</script> "q"')
        config.profile.tagline = "5 < 6 & 7 > 3 </text><script>"
        svg = _svg("hero", "light", config)
        root = ET.fromstring(svg)           # still well-formed
        assert "<script" not in svg
        assert "&amp;" in svg

    def test_variants_use_the_editorial_tokens_of_the_site(self):
        from folio.render import render_style
        css = render_style(_card_data(), _card_config())
        light, dark = _svg("hero", "light"), _svg("hero", "dark")
        for token in ("#f7f3ea", "#1c1813", "#b93c1c"):      # light: bg, ink, the site's deeper accent
            assert token in light and token in css
        for token in ("#17130c", "#f1e9db", "#ff6a3c"):
            assert token in dark and token in css
        assert "#ff6a3c" not in light and "#b93c1c" not in dark

    def test_every_palette_value_is_in_the_stylesheet(self):
        from folio.colors import EDITORIAL_PALETTES
        from folio.render import render_style
        css = render_style(_card_data(), _card_config()).lower()
        assert all("accent_ink" in p for p in EDITORIAL_PALETTES.values())
        for name, palette in EDITORIAL_PALETTES.items():
            for key, value in palette.items():
                assert value in css, f"{name}.{key} {value} drifted from style.css.j2"

    def test_small_text_meets_wcag_aa_in_both_variants(self):
        from folio.colors import contrast_ratio, editorial_palette
        for theme in ("light", "dark"):
            p = editorial_palette(theme)
            assert contrast_ratio(p["on_accent"], p["solid"]) >= 4.5, theme   # button, monogram
            assert contrast_ratio(p["fg"], p["bg"]) >= 7, theme
            assert contrast_ratio(p["fg_mid"], p["bg"]) >= 7, theme
            assert contrast_ratio(p["label"], p["bg"]) >= 4.5, theme          # mono labels
            assert contrast_ratio(p["accent_text"], p["bg"]) >= 4.5, theme    # "available" badge

    @pytest.mark.parametrize("accent", ["#ffee00", "#001a4d", "#ffffff", "#000000", "#f0c"])
    @pytest.mark.parametrize("theme", ["light", "dark"])
    def test_custom_hex_accent_always_leaves_readable_text(self, accent, theme):
        from folio.colors import contrast_ratio, editorial_palette
        p = editorial_palette(theme, accent)
        assert p["accent"] == accent
        assert contrast_ratio(p["on_accent"], p["solid"]) >= 4.5     # label on button / monogram
        assert contrast_ratio(p["accent_text"], p["bg"]) >= 3.0      # accent as text on the card

    def test_named_accent_is_accepted_with_white_text(self):
        from folio.colors import editorial_palette
        p = editorial_palette("dark", "tomato")
        assert p["accent"] == "tomato" and p["on_accent"] == "#ffffff"

    def test_light_default_button_uses_the_deeper_site_shade(self):
        from folio.colors import editorial_palette
        p = editorial_palette("light")
        assert p["solid"] == "#b93c1c" and p["on_accent"] == "#ffffff"
        d = editorial_palette("dark")
        assert d["solid"] == "#ff6a3c" and d["on_accent"] == d["bg"]

    def test_unsafe_accent_is_ignored(self):
        from folio.colors import editorial_palette
        bad = '#fff" onload="x'
        assert editorial_palette("dark", bad)["accent"] == "#ff6a3c"
        svg = _svg("hero", "dark", _card_config(accent=bad))
        ET.fromstring(svg)
        assert "onload" not in svg

    def test_long_tagline_is_cut_with_an_ellipsis_not_mid_sentence(self):
        config = _card_config()
        config.profile.tagline = "Full-stack engineer building offline-first mobile apps, self-hosted tools and small things"
        svg = _svg("hero", "light", config)
        texts = re.findall(r'font-style="italic"[^>]*>([^<]*)<', svg)
        assert len(texts) == 2 and texts[1].endswith("…")
        config.profile.tagline = "Short one that wraps onto a second line, fully shown ok"
        texts = re.findall(r'font-style="italic"[^>]*>([^<]*)<', _svg("hero", "light", config))
        assert len(texts) == 2 and not texts[1].endswith("…") and texts[1].endswith("ok")

    def test_language_names_are_escaped(self):
        svg = _svg("language_chart", "dark", data=_card_data({"C<script>&": 100.0}))
        ET.fromstring(svg)
        assert "<script" not in svg and "C&lt;script&gt;&amp;" in svg

    def test_custom_accent_reaches_the_cards(self):
        svg = _svg("hero", "dark", _card_config(accent="#2d6a4f"))
        assert "#2d6a4f" in svg and "#ff6a3c" not in svg

    def test_available_badge_only_when_set(self):
        assert "AVAILABLE FOR WORK" in _svg("hero", "light", _card_config(available=True))
        assert "AVAILABLE FOR WORK" not in _svg("hero", "light", _card_config(available=False))

    def test_no_stars_in_any_card(self):
        for card in CARDS:
            assert "star" not in _svg(card, "dark").lower()

    def test_stats_card_shows_only_the_configured_stats(self):
        svg = _svg("stats_card", "light", _card_config(show=["commits", "issues"]))
        assert "COMMITS" in svg and "ISSUES" in svg
        assert "PULL REQUESTS" not in svg and "STREAK" not in svg

    def test_stats_and_language_cards_render_empty_when_not_configured(self):
        assert _svg("stats_card", "light", _card_config(show=["top_languages"])).strip() == ""
        assert _svg("language_chart", "light", _card_config(show=["commits"])).strip() == ""
        assert _svg("language_chart", "light", data=_card_data()).strip() != ""

    def test_many_long_language_names_wrap_inside_the_card(self):
        langs = {f"A-rather-long-language-{i}": 10.0 for i in range(8)}
        svg = _svg("language_chart", "dark", data=_card_data(langs))
        root = ET.fromstring(svg)
        height = int(root.get("height"))
        for rect in root.iter("{http://www.w3.org/2000/svg}rect"):
            if rect.get("rx") == "15":                     # a pill
                x, w, y = float(rect.get("x")), float(rect.get("width")), float(rect.get("y"))
                assert x + w <= 761 and y + 30 <= height

    def test_long_first_name_is_scaled_down(self):
        short = _svg("hero", "light", _card_config(name="Joe Smith"))
        long_ = _svg("hero", "light", _card_config(name="Bartholomew-Alexander Smith"))
        size = lambda svg: int(re.search(r'font-size="(\d+)" letter-spacing="-2"', svg).group(1))
        assert size(long_) < size(short) == 92


class TestReadmeEditorial:
    def test_auto_theme_picks_light_or_dark_for_each_card(self):
        from folio.render import render_readme
        md = render_readme(_card_data(), _card_config(theme="auto"))
        for card in CARDS:
            assert f'srcset="dist/dark/{card}.svg"' in md
            assert f'src="dist/light/{card}.svg"' in md
        assert "prefers-color-scheme: dark" in md

    @pytest.mark.parametrize("theme", ["light", "dark"])
    def test_explicit_theme_points_at_that_variant_only(self, theme):
        from folio.render import render_readme
        md = render_readme(_card_data(), _card_config(theme=theme))
        assert f"dist/{theme}/hero.svg" in md
        other = "dark" if theme == "light" else "light"
        assert f"dist/{other}/" not in md and "<picture>" not in md

    def test_cards_without_content_are_not_referenced(self):
        from folio.render import render_readme
        md = render_readme(_card_data(), _card_config(show=[]))
        assert "hero.svg" in md
        assert "stats_card" not in md and "language_chart" not in md

    def test_hero_links_to_the_site_and_alt_is_escaped(self):
        from folio.render import render_readme
        md = render_readme(_card_data(), _card_config(name='A&B "q"'))
        assert md.count("https://testdev.github.io/testdev/") == 2
        assert 'alt="A&amp;B &#34;q&#34;"' in md

    def test_no_blank_line_runs(self):
        from folio.render import render_readme
        assert "\n\n\n" not in render_readme(_card_data(), _card_config())
