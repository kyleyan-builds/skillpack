"""Tests for skillpack.version — SemVer parsing, comparison, and range matching."""

from __future__ import annotations

import pytest

from skillpack.version import SemVer, matches_range


# ── SemVer.parse ──────────────────────────────────────────────────────


class TestSemVerParse:
    """Parsing valid and invalid semver strings."""

    def test_parse_simple(self):
        v = SemVer.parse("1.2.3")
        assert v.major == 1
        assert v.minor == 2
        assert v.patch == 3
        assert v.pre is None
        assert v.build is None

    def test_parse_with_v_prefix(self):
        v = SemVer.parse("v1.2.3")
        assert v.major == 1
        assert v.minor == 2
        assert v.patch == 3

    def test_parse_with_prerelease(self):
        v = SemVer.parse("1.0.0-alpha.1")
        assert v.major == 1
        assert v.minor == 0
        assert v.patch == 0
        assert v.pre == "alpha.1"
        assert v.build is None

    def test_parse_with_build_metadata(self):
        v = SemVer.parse("1.0.0+build.42")
        assert v.build == "build.42"
        assert v.pre is None

    def test_parse_with_prerelease_and_build(self):
        v = SemVer.parse("2.1.0-beta.3+sha.abc123")
        assert v.major == 2
        assert v.minor == 1
        assert v.patch == 0
        assert v.pre == "beta.3"
        assert v.build == "sha.abc123"

    def test_parse_with_v_prefix_and_prerelease(self):
        v = SemVer.parse("v3.0.0-rc.1")
        assert v.major == 3
        assert v.pre == "rc.1"

    def test_parse_strips_whitespace(self):
        v = SemVer.parse("  1.2.3  ")
        assert v == SemVer(1, 2, 3)

    def test_parse_zero_version(self):
        v = SemVer.parse("0.0.0")
        assert v.major == 0
        assert v.minor == 0
        assert v.patch == 0

    def test_parse_large_numbers(self):
        v = SemVer.parse("100.200.300")
        assert v.major == 100
        assert v.minor == 200
        assert v.patch == 300

    def test_parse_invalid_empty(self):
        with pytest.raises(ValueError, match="Invalid semver"):
            SemVer.parse("")

    def test_parse_invalid_two_parts(self):
        with pytest.raises(ValueError, match="Invalid semver"):
            SemVer.parse("1.2")

    def test_parse_invalid_text(self):
        with pytest.raises(ValueError, match="Invalid semver"):
            SemVer.parse("not-a-version")

    def test_parse_invalid_extra_dots(self):
        with pytest.raises(ValueError, match="Invalid semver"):
            SemVer.parse("1.2.3.4")

    def test_parse_invalid_negative(self):
        with pytest.raises(ValueError, match="Invalid semver"):
            SemVer.parse("-1.2.3")


# ── SemVer.__str__ and .tag ──────────────────────────────────────────


class TestSemVerStringRepresentation:
    def test_str_simple(self):
        assert str(SemVer(1, 2, 3)) == "1.2.3"

    def test_str_with_prerelease(self):
        assert str(SemVer(1, 0, 0, pre="alpha")) == "1.0.0-alpha"

    def test_str_with_build(self):
        assert str(SemVer(1, 0, 0, build="20240101")) == "1.0.0+20240101"

    def test_str_with_prerelease_and_build(self):
        s = str(SemVer(1, 0, 0, pre="beta.1", build="sha.abc"))
        assert s == "1.0.0-beta.1+sha.abc"

    def test_tag_property(self):
        v = SemVer(1, 2, 3)
        assert v.tag == "v1.2.3"

    def test_tag_with_prerelease(self):
        v = SemVer(1, 0, 0, pre="rc.1")
        assert v.tag == "v1.0.0-rc.1"


# ── SemVer comparison ────────────────────────────────────────────────


class TestSemVerComparison:
    def test_equal(self):
        assert SemVer(1, 2, 3) == SemVer(1, 2, 3)

    def test_not_equal_patch(self):
        assert SemVer(1, 2, 3) != SemVer(1, 2, 4)

    def test_not_equal_minor(self):
        assert SemVer(1, 2, 3) != SemVer(1, 3, 3)

    def test_not_equal_major(self):
        assert SemVer(1, 2, 3) != SemVer(2, 2, 3)

    def test_less_than_patch(self):
        assert SemVer(1, 0, 0) < SemVer(1, 0, 1)

    def test_less_than_minor(self):
        assert SemVer(1, 0, 0) < SemVer(1, 1, 0)

    def test_less_than_major(self):
        assert SemVer(1, 9, 9) < SemVer(2, 0, 0)

    def test_greater_than(self):
        assert SemVer(2, 0, 0) > SemVer(1, 9, 9)

    def test_greater_than_or_equal(self):
        assert SemVer(1, 2, 3) >= SemVer(1, 2, 3)
        assert SemVer(1, 2, 4) >= SemVer(1, 2, 3)

    def test_less_than_or_equal(self):
        assert SemVer(1, 2, 3) <= SemVer(1, 2, 3)
        assert SemVer(1, 2, 2) <= SemVer(1, 2, 3)

    def test_prerelease_lower_than_release(self):
        """A pre-release version has lower precedence than the release."""
        assert SemVer(1, 0, 0, pre="alpha") < SemVer(1, 0, 0)

    def test_prerelease_lower_than_release_beta(self):
        assert SemVer(1, 0, 0, pre="beta") < SemVer(1, 0, 0)

    def test_prerelease_ordering(self):
        """Pre-release strings are compared lexicographically."""
        assert SemVer(1, 0, 0, pre="alpha") < SemVer(1, 0, 0, pre="beta")

    def test_eq_with_non_semver_returns_not_implemented(self):
        assert SemVer(1, 0, 0).__eq__("1.0.0") is NotImplemented

    def test_lt_with_non_semver_returns_not_implemented(self):
        assert SemVer(1, 0, 0).__lt__("1.0.0") is NotImplemented

    def test_frozen_dataclass(self):
        """SemVer is frozen — attributes cannot be mutated."""
        v = SemVer(1, 0, 0)
        with pytest.raises(AttributeError):
            v.major = 2  # type: ignore[misc]


# ── SemVer.bump_* ────────────────────────────────────────────────────


class TestSemVerBump:
    def test_bump_patch(self):
        assert SemVer(1, 2, 3).bump_patch() == SemVer(1, 2, 4)

    def test_bump_minor_resets_patch(self):
        assert SemVer(1, 2, 3).bump_minor() == SemVer(1, 3, 0)

    def test_bump_major_resets_minor_and_patch(self):
        assert SemVer(1, 2, 3).bump_major() == SemVer(2, 0, 0)

    def test_bump_patch_strips_prerelease(self):
        """Bumping strips pre-release metadata."""
        v = SemVer(1, 0, 0, pre="alpha").bump_patch()
        assert v == SemVer(1, 0, 1)
        assert v.pre is None

    def test_bump_minor_strips_prerelease(self):
        v = SemVer(1, 0, 0, pre="beta").bump_minor()
        assert v == SemVer(1, 1, 0)
        assert v.pre is None

    def test_bump_major_strips_prerelease(self):
        v = SemVer(1, 2, 3, pre="rc.1").bump_major()
        assert v == SemVer(2, 0, 0)
        assert v.pre is None

    def test_bump_from_zero(self):
        assert SemVer(0, 0, 0).bump_patch() == SemVer(0, 0, 1)
        assert SemVer(0, 0, 0).bump_minor() == SemVer(0, 1, 0)
        assert SemVer(0, 0, 0).bump_major() == SemVer(1, 0, 0)


# ── matches_range ────────────────────────────────────────────────────


class TestMatchesRange:
    """Tests for the matches_range() function."""

    # -- exact match --

    def test_exact_match(self):
        assert matches_range(SemVer(1, 2, 3), "1.2.3") is True

    def test_exact_no_match(self):
        assert matches_range(SemVer(1, 2, 4), "1.2.3") is False

    def test_exact_with_v_prefix(self):
        assert matches_range(SemVer(1, 2, 3), "v1.2.3") is True

    # -- wildcards --

    def test_latest(self):
        assert matches_range(SemVer(99, 99, 99), "latest") is True

    def test_star(self):
        assert matches_range(SemVer(0, 0, 1), "*") is True

    def test_latest_with_whitespace(self):
        assert matches_range(SemVer(1, 0, 0), "  latest  ") is True

    # -- caret (^) — same major, >= given --

    def test_caret_same_major_higher_minor(self):
        assert matches_range(SemVer(1, 3, 0), "^1.2.0") is True

    def test_caret_exact(self):
        assert matches_range(SemVer(1, 2, 0), "^1.2.0") is True

    def test_caret_same_major_higher_patch(self):
        assert matches_range(SemVer(1, 2, 5), "^1.2.0") is True

    def test_caret_different_major(self):
        assert matches_range(SemVer(2, 0, 0), "^1.2.0") is False

    def test_caret_lower_version(self):
        assert matches_range(SemVer(1, 1, 0), "^1.2.0") is False

    def test_caret_zero_major(self):
        """^0.x.y — same major (0), >= given."""
        assert matches_range(SemVer(0, 2, 0), "^0.1.0") is True

    def test_caret_zero_major_different(self):
        assert matches_range(SemVer(1, 0, 0), "^0.1.0") is False

    # -- tilde (~) — same major.minor, >= given --

    def test_tilde_same_minor_higher_patch(self):
        assert matches_range(SemVer(1, 2, 5), "~1.2.3") is True

    def test_tilde_exact(self):
        assert matches_range(SemVer(1, 2, 3), "~1.2.3") is True

    def test_tilde_different_minor(self):
        assert matches_range(SemVer(1, 3, 0), "~1.2.3") is False

    def test_tilde_lower_patch(self):
        assert matches_range(SemVer(1, 2, 2), "~1.2.3") is False

    def test_tilde_different_major(self):
        assert matches_range(SemVer(2, 2, 3), "~1.2.3") is False

    # -- >= (greater-or-equal) --

    def test_gte_exact(self):
        assert matches_range(SemVer(1, 2, 3), ">=1.2.3") is True

    def test_gte_higher(self):
        assert matches_range(SemVer(2, 0, 0), ">=1.2.3") is True

    def test_gte_lower(self):
        assert matches_range(SemVer(1, 2, 2), ">=1.2.3") is False

    def test_gte_with_v_prefix(self):
        assert matches_range(SemVer(1, 2, 3), ">=v1.2.3") is True


# ── Roundtrip: parse -> str -> parse ─────────────────────────────────


class TestSemVerRoundtrip:
    @pytest.mark.parametrize(
        "version_str",
        [
            "0.0.0",
            "1.2.3",
            "10.20.30",
            "1.0.0-alpha",
            "1.0.0-alpha.1",
            "1.0.0+build.123",
            "2.0.0-rc.1+sha.abcdef",
        ],
    )
    def test_roundtrip(self, version_str):
        """parse(str(parse(x))) should be idempotent."""
        v = SemVer.parse(version_str)
        assert SemVer.parse(str(v)) == v
