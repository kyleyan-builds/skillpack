"""Semver parsing and comparison."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import total_ordering


_SEMVER_RE = re.compile(
    r"^v?(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)"
    r"(?:-(?P<pre>[a-zA-Z0-9.]+))?"
    r"(?:\+(?P<build>[a-zA-Z0-9.]+))?$"
)


@total_ordering
@dataclass(frozen=True)
class SemVer:
    major: int
    minor: int
    patch: int
    pre: str | None = None
    build: str | None = None

    @classmethod
    def parse(cls, version_str: str) -> SemVer:
        m = _SEMVER_RE.match(version_str.strip())
        if not m:
            raise ValueError(f"Invalid semver: {version_str!r}")
        return cls(
            major=int(m.group("major")),
            minor=int(m.group("minor")),
            patch=int(m.group("patch")),
            pre=m.group("pre"),
            build=m.group("build"),
        )

    def __str__(self) -> str:
        s = f"{self.major}.{self.minor}.{self.patch}"
        if self.pre:
            s += f"-{self.pre}"
        if self.build:
            s += f"+{self.build}"
        return s

    @property
    def tag(self) -> str:
        return f"v{self}"

    def _tuple(self) -> tuple:
        # Pre-release versions have lower precedence than release.
        # None → (1,) so it sorts higher; a string → (0, string).
        pre_key = (1,) if self.pre is None else (0, self.pre)
        return (self.major, self.minor, self.patch, pre_key)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, SemVer):
            return NotImplemented
        return self._tuple() == other._tuple()

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, SemVer):
            return NotImplemented
        return self._tuple() < other._tuple()

    def bump_patch(self) -> SemVer:
        return SemVer(self.major, self.minor, self.patch + 1)

    def bump_minor(self) -> SemVer:
        return SemVer(self.major, self.minor + 1, 0)

    def bump_major(self) -> SemVer:
        return SemVer(self.major + 1, 0, 0)


def matches_range(version: SemVer, range_str: str) -> bool:
    """Check if *version* satisfies a simple range string.

    Supported formats:
      "1.2.3"    — exact match
      "^1.2.3"   — compatible (same major, >= given)
      "~1.2.3"   — close-to (same major.minor, >= given)
      ">=1.2.3"  — greater-or-equal
      "latest"   — always matches
      "*"        — always matches
    """
    range_str = range_str.strip()
    if range_str in ("latest", "*"):
        return True
    if range_str.startswith("^"):
        base = SemVer.parse(range_str[1:])
        return version.major == base.major and version >= base
    if range_str.startswith("~"):
        base = SemVer.parse(range_str[1:])
        return (
            version.major == base.major
            and version.minor == base.minor
            and version >= base
        )
    if range_str.startswith(">="):
        base = SemVer.parse(range_str[2:])
        return version >= base
    # Exact match
    return version == SemVer.parse(range_str)
