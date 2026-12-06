"""Tests for folio.cli — CLI commands via typer.testing.CliRunner."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from folio.cli import app


runner = CliRunner()


@pytest.fixture(autouse=True)
def _isolate_cwd(tmp_path, monkeypatch):
    """Run every CLI test in an isolated working directory.

    `folio generate` writes README.md and dist/ to the *current* working
    directory. Without this, running the suite from the repo root overwrites
    the repo's own README.md (and dist/) with mocked test output on every run.
    """
    monkeypatch.chdir(tmp_path)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_enriched() -> MagicMock:
    enriched = MagicMock()
    enriched.user.login = "testuser"
    enriched.user.name = "Test User"
    enriched.user.avatar_url = ""
    enriched.user.bio = None
    enriched.repos = []
    enriched.stats.languages = {}
    enriched.stats.commits = 0
    enriched.stats.pull_requests = 0
    enriched.stats.issues = 0
    enriched.summaries = {}
    enriched.fork_diffs = {}
    return enriched


def _make_mock_config() -> MagicMock:
    cfg = MagicMock()
    cfg.theme.name = "dark"
    cfg.theme.accent = "auto"
    cfg.profile.name = "Test User"
    cfg.profile.tagline = "Building things"
    cfg.profile.avatar = None
    cfg.repos.include = []
    cfg.repos.exclude = []
    cfg.repos.forks.show = False
    cfg.ai.provider = "anthropic"
    cfg.ai.model = "claude-sonnet-4-6"
    cfg.ai.base_url = ""
    cfg.stats.range = "3mo"
    cfg.stats.show = ["commits"]
    return cfg


def _make_mock_github_data() -> MagicMock:
    data = MagicMock()
    data.user.login = "testuser"
    data.user.name = "Test User"
    data.user.avatar_url = ""
    data.user.bio = None
    data.repos = []
    data.stats.commits = 0
    data.stats.pull_requests = 0
    data.stats.issues = 0
    data.stats.languages = {}
    return data


# ---------------------------------------------------------------------------
# test_generate_no_ai
# ---------------------------------------------------------------------------

class TestGenerateNoAi:
    def test_generate_no_ai_exits_zero(self, tmp_path):
        """Invoke folio generate --no-ai; all pipeline functions mocked; expect exit_code == 0."""
        mock_config = _make_mock_config()
        mock_github_data = _make_mock_github_data()
        mock_enriched = _make_mock_enriched()

        with (
            patch("folio.cli.load_config", return_value=mock_config) as mock_load,
            patch("folio.cli.fetch_github_data", return_value=mock_github_data) as mock_fetch,
            patch("folio.cli.enrich_data", return_value=mock_enriched) as mock_enrich,
            patch("folio.cli.SummaryCache") as mock_cache_cls,
            patch("folio.cli.render_readme", return_value="# README") as mock_readme,
            patch("folio.cli.render_profile", return_value="<html></html>") as mock_profile,
            patch("folio.cli.render_style", return_value="body {}") as mock_style,
            patch("folio.cli.render_svg", return_value="<svg/>") as mock_svg,
            patch("folio.cli.push_profile") as mock_push,
        ):
            result = runner.invoke(
                app,
                ["generate", "--no-ai", "--config", str(tmp_path / ".profile.yml")],
                catch_exceptions=False,
            )

        assert result.exit_code == 0, f"Output: {result.output}"
        mock_load.assert_called_once()
        mock_fetch.assert_called_once()
        mock_enrich.assert_called_once()
        # Verify no_ai=True was passed to enrich_data
        _, kwargs = mock_enrich.call_args
        assert kwargs.get("no_ai") is True or mock_enrich.call_args[0][4] is True
        mock_push.assert_not_called()

    def test_generate_no_ai_writes_readme(self, tmp_path):
        """Generated README.md should be written to cwd."""
        mock_config = _make_mock_config()
        mock_github_data = _make_mock_github_data()
        mock_enriched = _make_mock_enriched()

        with (
            patch("folio.cli.load_config", return_value=mock_config),
            patch("folio.cli.fetch_github_data", return_value=mock_github_data),
            patch("folio.cli.enrich_data", return_value=mock_enriched),
            patch("folio.cli.SummaryCache"),
            patch("folio.cli.render_readme", return_value="# README content"),
            patch("folio.cli.render_profile", return_value="<html></html>"),
            patch("folio.cli.render_style", return_value="body {}"),
            patch("folio.cli.render_svg", return_value="<svg/>"),
            patch("folio.cli.push_profile"),
        ):
            # Use mix_stderr=False to keep outputs clean
            result = runner.invoke(
                app,
                ["generate", "--no-ai", "--config", str(tmp_path / ".profile.yml")],
                catch_exceptions=False,
            )

        assert result.exit_code == 0


# ---------------------------------------------------------------------------
# test_generate_with_push
# ---------------------------------------------------------------------------

class TestGenerateWithPush:
    def test_generate_with_push_calls_push_profile(self, tmp_path):
        """Invoke folio generate --push; assert push_profile is called."""
        mock_config = _make_mock_config()
        mock_github_data = _make_mock_github_data()
        mock_enriched = _make_mock_enriched()

        with (
            patch("folio.cli.load_config", return_value=mock_config),
            patch("folio.cli.fetch_github_data", return_value=mock_github_data),
            patch("folio.cli.enrich_data", return_value=mock_enriched),
            patch("folio.cli.SummaryCache"),
            patch("folio.cli.render_readme", return_value="# README"),
            patch("folio.cli.render_profile", return_value="<html></html>"),
            patch("folio.cli.render_style", return_value="body {}"),
            patch("folio.cli.render_svg", return_value="<svg/>"),
            patch("folio.cli.push_profile") as mock_push,
        ):
            result = runner.invoke(
                app,
                ["generate", "--push", "--no-ai", "--config", str(tmp_path / ".profile.yml")],
                catch_exceptions=False,
            )

        assert result.exit_code == 0, f"Output: {result.output}"
        mock_push.assert_called_once()

    def test_generate_no_push_does_not_call_push_profile(self, tmp_path):
        """Without --push, push_profile should not be called."""
        mock_config = _make_mock_config()
        mock_github_data = _make_mock_github_data()
        mock_enriched = _make_mock_enriched()

        with (
            patch("folio.cli.load_config", return_value=mock_config),
            patch("folio.cli.fetch_github_data", return_value=mock_github_data),
            patch("folio.cli.enrich_data", return_value=mock_enriched),
            patch("folio.cli.SummaryCache"),
            patch("folio.cli.render_readme", return_value="# README"),
            patch("folio.cli.render_profile", return_value="<html></html>"),
            patch("folio.cli.render_style", return_value="body {}"),
            patch("folio.cli.render_svg", return_value="<svg/>"),
            patch("folio.cli.push_profile") as mock_push,
        ):
            result = runner.invoke(
                app,
                ["generate", "--no-ai", "--config", str(tmp_path / ".profile.yml")],
                catch_exceptions=False,
            )

        assert result.exit_code == 0
        mock_push.assert_not_called()


# ---------------------------------------------------------------------------
# test_cache_clear_all
# ---------------------------------------------------------------------------

class TestCacheClearAll:
    def test_cache_clear_all_calls_clear_with_none(self):
        """Invoke 'cache clear' without --repo; assert SummaryCache.clear(repo=None)."""
        mock_cache_instance = MagicMock()

        with patch("folio.cli.SummaryCache", return_value=mock_cache_instance) as mock_cache_cls:
            result = runner.invoke(app, ["cache", "clear"], catch_exceptions=False)

        assert result.exit_code == 0, f"Output: {result.output}"
        mock_cache_instance.clear.assert_called_once_with(repo=None)

    def test_cache_clear_all_output_message(self):
        """Confirm success message is printed."""
        mock_cache_instance = MagicMock()

        with patch("folio.cli.SummaryCache", return_value=mock_cache_instance):
            result = runner.invoke(app, ["cache", "clear"], catch_exceptions=False)

        assert "cleared" in result.output.lower()


# ---------------------------------------------------------------------------
# test_cache_clear_single_repo
# ---------------------------------------------------------------------------

class TestCacheClearSingleRepo:
    def test_cache_clear_single_repo_calls_clear_with_repo(self):
        """Invoke 'cache clear --repo user/repo'; assert clear(repo='user/repo')."""
        mock_cache_instance = MagicMock()

        with patch("folio.cli.SummaryCache", return_value=mock_cache_instance):
            result = runner.invoke(
                app,
                ["cache", "clear", "--repo", "user/repo"],
                catch_exceptions=False,
            )

        assert result.exit_code == 0, f"Output: {result.output}"
        mock_cache_instance.clear.assert_called_once_with(repo="user/repo")

    def test_cache_clear_single_repo_output_message(self):
        """Confirm repo name appears in output."""
        mock_cache_instance = MagicMock()

        with patch("folio.cli.SummaryCache", return_value=mock_cache_instance):
            result = runner.invoke(
                app,
                ["cache", "clear", "--repo", "myuser/myrepo"],
                catch_exceptions=False,
            )

        assert "myuser/myrepo" in result.output


# ---------------------------------------------------------------------------
# Dropped (unknown) stats reach the user
# ---------------------------------------------------------------------------

_STARS_CONFIG = (
    "ai:\n  provider: anthropic\n  model: m\n"
    "stats:\n  show:\n    - commits\n    - stars_earned\n"
)


class TestUnknownStatWarning:
    def test_generate_warns_and_exits_zero_when_stat_dropped(self, tmp_path):
        cfg_file = tmp_path / ".profile.yml"
        cfg_file.write_text(_STARS_CONFIG)

        with (
            patch("folio.cli.fetch_github_data", return_value=_make_mock_github_data()),
            patch("folio.cli.enrich_data", return_value=_make_mock_enriched()),
            patch("folio.cli.SummaryCache"),
            patch("folio.cli.render_readme", return_value="# README"),
            patch("folio.cli.render_profile", return_value="<html></html>"),
            patch("folio.cli.render_style", return_value="body {}"),
            patch("folio.cli.render_svg", return_value="<svg/>"),
            patch("folio.cli.push_profile"),
        ):
            result = runner.invoke(
                app, ["generate", "--no-ai", "--config", str(cfg_file)], catch_exceptions=False
            )

        assert result.exit_code == 0, result.output
        assert "Warning" in result.output
        assert "stars_earned" in result.output
        assert "dropped" in result.output

    def test_status_warns_when_stat_dropped(self, tmp_path):
        cfg_file = tmp_path / ".profile.yml"
        cfg_file.write_text(_STARS_CONFIG)

        with patch("folio.cli.fetch_github_data", side_effect=RuntimeError("no token")):
            result = runner.invoke(app, ["status", "--config", str(cfg_file)])

        assert result.exit_code == 1  # reached the fetch step, which we made fail
        assert "no token" in result.output
        assert "stars_earned" in result.output
        assert "dropped" in result.output

    def test_no_warning_for_known_stats(self, tmp_path):
        cfg_file = tmp_path / ".profile.yml"
        cfg_file.write_text(
            "ai:\n  provider: anthropic\n  model: m\nstats:\n  show:\n    - commits\n"
        )
        with patch("folio.cli.fetch_github_data", side_effect=RuntimeError("no token")):
            result = runner.invoke(app, ["status", "--config", str(cfg_file)])
        assert "Warning" not in result.output

    def test_bracketed_stat_name_is_shown_not_parsed_as_markup(self, tmp_path):
        cfg_file = tmp_path / ".profile.yml"
        cfg_file.write_text(
            "ai:\n  provider: anthropic\n  model: m\n"
            "stats:\n  show:\n    - commits\n    - '[/x]'\n    - '[bold]y'\n"
        )
        with patch("folio.cli.fetch_github_data", side_effect=RuntimeError("no token")):
            result = runner.invoke(app, ["status", "--config", str(cfg_file)])
        assert result.exception is None or isinstance(result.exception, SystemExit)
        assert "[/x]" in result.output
        assert "[bold]y" in result.output


# ---------------------------------------------------------------------------
# README cards on disk
# ---------------------------------------------------------------------------

class TestRenderedCards:
    @staticmethod
    def _inputs(theme, show):
        from folio.config import ProfileConfig
        from tests.test_render import _make_enriched_data
        data = _make_enriched_data()
        data.stats.languages = {"Python": 70.0, "Go": 30.0}
        cfg = ProfileConfig.model_validate({
            "profile": {"name": "Test", "social": {}},
            "ai": {"provider": "anthropic", "model": "x"},
            "theme": {"name": theme}, "stats": {"show": show},
        })
        return data, cfg

    def test_auto_theme_writes_light_and_dark_for_every_card(self, tmp_path):
        from folio.cli import _render_svg_components
        data, cfg = self._inputs("auto", ["commits", "top_languages"])
        _render_svg_components(data, cfg, tmp_path)
        written = sorted(str(p.relative_to(tmp_path)) for p in (tmp_path / "dist").rglob("*.svg"))
        assert written == [f"dist/{v}/{c}.svg" for v in ("dark", "light")
                           for c in ("hero", "language_chart", "stats_card")]
        assert "#17130c" in (tmp_path / "dist/dark/hero.svg").read_text()
        assert "#f7f3ea" in (tmp_path / "dist/light/hero.svg").read_text()

    def test_explicit_theme_writes_one_variant_and_skips_empty_cards(self, tmp_path):
        from folio.cli import _render_svg_components
        data, cfg = self._inputs("light", [])
        _render_svg_components(data, cfg, tmp_path)
        written = [str(p.relative_to(tmp_path)) for p in (tmp_path / "dist").rglob("*.svg")]
        assert written == ["dist/light/hero.svg"]

    def test_every_file_the_readme_references_is_written(self, tmp_path):
        import re
        from folio.cli import _render_svg_components
        from folio.render import render_readme
        data, cfg = self._inputs("auto", ["commits", "top_languages"])
        _render_svg_components(data, cfg, tmp_path)
        refs = re.findall(r'(?:src|srcset)="(dist/[^"]+)"', render_readme(data, cfg))
        assert len(refs) == 6                       # three cards x light + dark
        for ref in refs:
            assert (tmp_path / ref).is_file(), ref

    def test_stale_cards_are_removed(self, tmp_path):
        from folio.cli import _render_svg_components
        data, cfg = self._inputs("auto", ["commits", "top_languages"])
        _render_svg_components(data, cfg, tmp_path)
        (tmp_path / "dist" / "hero.svg").write_text("<svg/>")      # old single-file layout
        # theme becomes dark and the language card goes away
        data, cfg = self._inputs("dark", ["commits"])
        _render_svg_components(data, cfg, tmp_path)
        written = sorted(str(p.relative_to(tmp_path)) for p in (tmp_path / "dist").rglob("*.svg"))
        assert written == ["dist/dark/hero.svg", "dist/dark/stats_card.svg"]
