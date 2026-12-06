"""Tests for folio.config module."""

import pytest
from pathlib import Path

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SAMPLE_CONFIG = FIXTURES_DIR / "sample_config.yml"


# ---------------------------------------------------------------------------
# RepoEntry tests
# ---------------------------------------------------------------------------

class TestRepoEntry:
    def test_from_flexible_with_string(self):
        from folio.config import RepoEntry
        entry = RepoEntry.from_flexible("my-repo")
        assert entry.name == "my-repo"
        assert entry.private_reason is None

    def test_from_flexible_with_dict(self):
        from folio.config import RepoEntry
        entry = RepoEntry.from_flexible({"name": "my-repo", "private_reason": "NDA"})
        assert entry.name == "my-repo"
        assert entry.private_reason == "NDA"

    def test_from_flexible_with_dict_no_reason(self):
        from folio.config import RepoEntry
        entry = RepoEntry.from_flexible({"name": "my-repo"})
        assert entry.name == "my-repo"
        assert entry.private_reason is None

    def test_from_flexible_with_repo_entry_instance(self):
        from folio.config import RepoEntry
        original = RepoEntry(name="existing")
        result = RepoEntry.from_flexible(original)
        assert result.name == "existing"
        assert result.private_reason is None

    def test_repo_entry_direct_construction(self):
        from folio.config import RepoEntry
        entry = RepoEntry(name="direct", private_reason="secret")
        assert entry.name == "direct"
        assert entry.private_reason == "secret"


# ---------------------------------------------------------------------------
# ReposSection include field coercion tests
# ---------------------------------------------------------------------------

class TestReposSectionIncludeCoercion:
    def test_include_list_coerces_strings(self):
        from folio.config import ReposSection
        repos = ReposSection(include=["repo-a", "repo-b"])
        assert len(repos.include) == 2
        assert repos.include[0].name == "repo-a"
        assert repos.include[1].name == "repo-b"

    def test_include_list_coerces_dicts(self):
        from folio.config import ReposSection
        repos = ReposSection(include=[{"name": "repo-a"}, {"name": "repo-b", "private_reason": "NDA"}])
        assert repos.include[0].name == "repo-a"
        assert repos.include[1].private_reason == "NDA"

    def test_include_list_mixed(self):
        from folio.config import ReposSection
        repos = ReposSection(include=["plain-string", {"name": "dict-entry"}])
        assert repos.include[0].name == "plain-string"
        assert repos.include[1].name == "dict-entry"

    def test_include_defaults_to_none_when_omitted(self):
        from folio.config import ReposSection
        repos = ReposSection()
        assert repos.include is None

    def test_include_none_explicit(self):
        from folio.config import ReposSection
        repos = ReposSection(include=None)
        assert repos.include is None


# ---------------------------------------------------------------------------
# AISection provider validation
# ---------------------------------------------------------------------------

class TestAISectionProvider:
    @pytest.mark.parametrize("provider", ["anthropic", "openai", "ollama", "openrouter"])
    def test_valid_providers(self, provider):
        from folio.config import AISection
        ai = AISection(provider=provider, model="some-model")
        assert ai.provider == provider

    def test_invalid_provider_raises(self):
        from folio.config import AISection
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            AISection(provider="badprovider", model="some-model")

    def test_invalid_provider_empty_raises(self):
        from folio.config import AISection
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            AISection(provider="", model="some-model")


# ---------------------------------------------------------------------------
# StatsSection range validation
# ---------------------------------------------------------------------------

class TestStatsSectionRange:
    @pytest.mark.parametrize("range_val", ["1mo", "3mo", "1yr", "alltime"])
    def test_valid_ranges(self, range_val):
        from folio.config import StatsSection
        stats = StatsSection(range=range_val)
        assert stats.range == range_val

    def test_invalid_range_raises(self):
        from folio.config import StatsSection
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            StatsSection(range="2yr")

    def test_invalid_range_month_raises(self):
        from folio.config import StatsSection
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            StatsSection(range="6mo")


# ---------------------------------------------------------------------------
# StatsSection show field validation
# ---------------------------------------------------------------------------

class TestStatsSectionShow:
    @pytest.mark.parametrize("stat", ["commits", "pull_requests", "issues", "streak", "top_languages"])
    def test_valid_stats(self, stat):
        from folio.config import StatsSection
        stats = StatsSection(show=[stat])
        assert stat in stats.show

    def test_normal_list_kept_whole_with_no_warning(self):
        from folio.config import ProfileConfig, AISection, StatsSection
        stats = StatsSection(show=["commits", "streak", "top_languages"])
        assert stats.show == ["commits", "streak", "top_languages"]
        assert stats.dropped_stats == []
        cfg = ProfileConfig(ai=AISection(provider="anthropic", model="m"), stats=stats)
        assert cfg.warnings() == []

    def test_removed_stat_stars_earned_is_dropped_with_warning(self):
        from folio.config import ProfileConfig, AISection, StatsSection
        stats = StatsSection(show=["commits", "stars_earned", "issues"])
        assert stats.show == ["commits", "issues"]
        assert stats.dropped_stats == ["stars_earned"]
        cfg = ProfileConfig(ai=AISection(provider="anthropic", model="m"), stats=stats)
        warnings = cfg.warnings()
        assert len(warnings) == 1
        assert "stars_earned" in warnings[0] and "dropped" in warnings[0]

    def test_misspelt_stat_is_dropped_with_warning(self):
        from folio.config import ProfileConfig, AISection, StatsSection
        stats = StatsSection(show=["comits", "streak"])
        assert stats.show == ["streak"]
        cfg = ProfileConfig(ai=AISection(provider="anthropic", model="m"), stats=stats)
        warnings = cfg.warnings()
        assert len(warnings) == 1 and "comits" in warnings[0]

    def test_all_unknown_list_leaves_empty_show_and_one_warning_each(self):
        from folio.config import ProfileConfig, AISection, StatsSection
        stats = StatsSection(show=["stars_earned", "bad_stat"])
        assert stats.show == []
        cfg = ProfileConfig(ai=AISection(provider="anthropic", model="m"), stats=stats)
        assert len(cfg.warnings()) == 2

    def test_non_string_entry_is_dropped_not_crashed(self):
        from folio.config import StatsSection
        stats = StatsSection(show=["commits", 5, {"a": 1}])
        assert stats.show == ["commits"]
        assert len(stats.dropped_stats) == 2

    def test_show_that_is_not_a_list_still_fails(self):
        from folio.config import StatsSection
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            StatsSection(show="commits")

    def test_bad_range_with_bad_stat_still_fails(self):
        from folio.config import StatsSection
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            StatsSection(range="2yr", show=["stars_earned"])

    def test_dropped_stats_not_serialised(self):
        from folio.config import StatsSection
        stats = StatsSection(show=["stars_earned"])
        assert "dropped_stats" not in stats.model_dump()

    def test_load_config_with_stars_earned_in_yaml(self, tmp_path):
        from folio.config import load_config
        cfg_file = tmp_path / "p.yml"
        cfg_file.write_text(
            "ai:\n  provider: anthropic\n  model: m\n"
            "stats:\n  show:\n    - commits\n    - stars_earned\n"
        )
        config = load_config(cfg_file)
        assert config.stats.show == ["commits"]
        assert "stars_earned" in config.warnings()[0]


# ---------------------------------------------------------------------------
# ThemeSection name validation
# ---------------------------------------------------------------------------

class TestThemeSectionName:
    @pytest.mark.parametrize("theme", ["dark", "light", "auto"])
    def test_valid_themes(self, theme):
        from folio.config import ThemeSection
        t = ThemeSection(name=theme)
        assert t.name == theme

    def test_invalid_theme_raises(self):
        from folio.config import ThemeSection
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            ThemeSection(name="solarized")


# ---------------------------------------------------------------------------
# load_config tests
# ---------------------------------------------------------------------------

class TestLoadConfig:
    def test_load_valid_config(self):
        from folio.config import load_config, ProfileConfig
        config = load_config(SAMPLE_CONFIG)
        assert isinstance(config, ProfileConfig)

    def test_load_config_profile_fields(self):
        from folio.config import load_config
        config = load_config(SAMPLE_CONFIG)
        assert config.profile.name == "Test User"
        assert config.profile.tagline == "Building things"
        assert config.profile.location == "Austin, TX"

    def test_load_config_social_fields(self):
        from folio.config import load_config
        config = load_config(SAMPLE_CONFIG)
        assert config.profile.social.twitter == "testuser"
        assert config.profile.social.linkedin == "testuser"

    def test_load_config_ai_section(self):
        from folio.config import load_config
        config = load_config(SAMPLE_CONFIG)
        assert config.ai.provider == "anthropic"
        assert config.ai.model == "claude-sonnet-4-6"

    def test_load_config_repos_section(self):
        from folio.config import load_config
        config = load_config(SAMPLE_CONFIG)
        # Sample config has 3 include entries: public-project, private-project, my-fork
        assert config.repos.include is not None
        assert len(config.repos.include) == 3
        names = [e.name for e in config.repos.include]
        assert "public-project" in names
        assert "private-project" in names

    def test_load_config_repos_private_reason(self):
        from folio.config import load_config
        config = load_config(SAMPLE_CONFIG)
        private = next(e for e in config.repos.include if e.name == "private-project")
        assert private.private_reason == "Under NDA"

    def test_load_config_stats_section(self):
        from folio.config import load_config
        config = load_config(SAMPLE_CONFIG)
        assert config.stats.range == "3mo"
        assert "commits" in config.stats.show
        assert config.stats.language_count == 6

    def test_load_config_theme_section(self):
        from folio.config import load_config
        config = load_config(SAMPLE_CONFIG)
        assert config.theme.name == "dark"

    def test_load_config_missing_file_raises(self, tmp_path):
        from folio.config import load_config
        missing = tmp_path / "nonexistent.yml"
        with pytest.raises(FileNotFoundError):
            load_config(missing)

    def test_load_config_omitted_include_is_none(self, tmp_path):
        """When 'include' is omitted from repos section, it should default to None."""
        import yaml
        config_data = {
            "profile": {"name": "Test", "social": {}},
            "ai": {"provider": "openai", "model": "gpt-4"},
            "repos": {"exclude": ["old-repo"], "forks": {"show": False}},
            "stats": {"range": "1mo", "show": ["commits"]},
            "theme": {"name": "light"},
        }
        config_file = tmp_path / "config.yml"
        config_file.write_text(yaml.dump(config_data))
        from folio.config import load_config
        config = load_config(config_file)
        assert config.repos.include is None

    def test_load_config_string_to_repo_entry_coercion(self, tmp_path):
        """String items in include list are coerced to RepoEntry."""
        import yaml
        config_data = {
            "profile": {"name": "Test", "social": {}},
            "ai": {"provider": "openai", "model": "gpt-4"},
            "repos": {"include": ["my-string-repo"]},
            "stats": {"range": "1mo", "show": ["commits"]},
            "theme": {"name": "light"},
        }
        config_file = tmp_path / "config.yml"
        config_file.write_text(yaml.dump(config_data))
        from folio.config import load_config, RepoEntry
        config = load_config(config_file)
        assert len(config.repos.include) == 1
        assert isinstance(config.repos.include[0], RepoEntry)
        assert config.repos.include[0].name == "my-string-repo"


# ---------------------------------------------------------------------------
# Editorial redesign: repo link, activity_range, profile email/available
# ---------------------------------------------------------------------------

def test_repo_entry_accepts_link_block():
    from folio.config import ReposSection
    section = ReposSection.model_validate({
        "include": [{"name": "folio", "link": {"label": "View site", "url": "https://x.dev"}}]
    })
    entry = section.include[0]
    assert entry.link.label == "View site"
    assert entry.link.url == "https://x.dev"

def test_repo_entry_without_link_is_none():
    from folio.config import RepoEntry
    assert RepoEntry.from_flexible("folio").link is None

def test_repo_entry_link_missing_a_field_fails_validation():
    from pydantic import ValidationError
    from folio.config import RepoEntry
    with pytest.raises(ValidationError):
        RepoEntry.from_flexible({"name": "folio", "link": {"label": "Site"}})
    with pytest.raises(ValidationError):
        RepoEntry.from_flexible({"name": "folio", "link": {"url": "https://x.dev"}})

def test_repo_entry_link_empty_strings_are_accepted_as_written():
    # Config validation does not police emptiness; fetch_github_data ignores such a link
    # (see TestSecondLinkAttributeStyleAndEmpty in test_github.py).
    from folio.config import RepoEntry
    entry = RepoEntry.from_flexible({"name": "folio", "link": {"label": "", "url": ""}})
    assert (entry.link.label, entry.link.url) == ("", "")

def test_repo_entry_link_survives_from_flexible_round_trip():
    from folio.config import RepoEntry
    first = RepoEntry.from_flexible({"name": "folio", "link": {"label": "Site", "url": "https://x.dev"}})
    assert RepoEntry.from_flexible(first) is first
    assert first.link.url == "https://x.dev"

def test_activity_range_defaults_to_3mo():
    from folio.config import StatsSection
    assert StatsSection().activity_range == "3mo"

def test_activity_range_rejects_invalid():
    import pytest
    from folio.config import StatsSection
    with pytest.raises(ValueError, match="activity_range"):
        StatsSection(activity_range="2yr")

def test_stars_earned_is_no_longer_a_stat_and_is_dropped():
    from folio.config import StatsSection, VALID_STATS
    assert "stars_earned" not in VALID_STATS
    stats = StatsSection(show=["stars_earned"])
    assert stats.show == []
    assert stats.dropped_stats == ["stars_earned"]

def test_profile_available_for_work_and_email_defaults():
    from folio.config import ProfileSection
    p = ProfileSection()
    assert p.available_for_work is False
    assert p.email is None
