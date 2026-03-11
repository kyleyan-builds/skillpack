"""Tests for skillpack.cli — Typer CLI commands."""

from __future__ import annotations

import re

from typer.testing import CliRunner

from skillpack.cli import app

runner = CliRunner()

# The 8 commands registered on the app
EXPECTED_COMMANDS = [
    "init",
    "auth",
    "install",
    "uninstall",
    "sync",
    "list",
    "show",
    "rollback",
]


# ── --help ───────────────────────────────────────────────────────────


class TestCLIHelp:
    def test_help_exits_zero(self):
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0

    def test_help_contains_app_name(self):
        result = runner.invoke(app, ["--help"])
        assert "skillpack" in result.output.lower()

    def test_help_contains_description(self):
        result = runner.invoke(app, ["--help"])
        # The app help string: "Manage Claude skills per project"
        assert "skill" in result.output.lower()

    def test_no_args_shows_help(self):
        """The app is configured with no_args_is_help=True.
        Typer may exit with 0 or 2 depending on version, but should
        always display help text including command names.
        """
        result = runner.invoke(app, [])
        assert result.exit_code in (0, 2)
        # Should show available commands
        assert "install" in result.output.lower()


# ── All 8 commands registered ────────────────────────────────────────


class TestCommandsRegistered:
    """Verify that every expected command appears in --help output."""

    def test_all_commands_in_help(self):
        result = runner.invoke(app, ["--help"])
        output_lower = result.output.lower()
        for cmd in EXPECTED_COMMANDS:
            assert cmd in output_lower, f"Command '{cmd}' not found in --help output"

    def test_exact_command_count(self):
        """There should be exactly 8 registered commands."""
        registered = [
            cmd.name or cmd.callback.__name__
            for cmd in app.registered_commands
        ]
        assert len(registered) == 8

    def test_command_names(self):
        """Registered command names match the expected set."""
        registered = set()
        for cmd in app.registered_commands:
            name = cmd.name or cmd.callback.__name__
            registered.add(name)
        assert registered == set(EXPECTED_COMMANDS)

    def test_reload_not_registered(self):
        """reload was removed in v0.2."""
        registered = set()
        for cmd in app.registered_commands:
            name = cmd.name or cmd.callback.__name__
            registered.add(name)
        assert "reload" not in registered


# ── Per-command --help ───────────────────────────────────────────────


class TestSubcommandHelp:
    """Each command should respond to --help without errors."""

    def test_init_help(self):
        result = runner.invoke(app, ["init", "--help"])
        assert result.exit_code == 0
        assert "setup" in result.output.lower() or "skillsync" in result.output.lower()

    def test_auth_help(self):
        result = runner.invoke(app, ["auth", "--help"])
        assert result.exit_code == 0
        assert "token" in result.output.lower()

    def test_install_help(self):
        result = runner.invoke(app, ["install", "--help"])
        assert result.exit_code == 0
        assert "install" in result.output.lower()

    def test_uninstall_help(self):
        result = runner.invoke(app, ["uninstall", "--help"])
        assert result.exit_code == 0
        assert "remove" in result.output.lower() or "uninstall" in result.output.lower()

    def test_sync_help(self):
        result = runner.invoke(app, ["sync", "--help"])
        assert result.exit_code == 0
        assert "sync" in result.output.lower()

    def test_list_help(self):
        result = runner.invoke(app, ["list", "--help"])
        assert result.exit_code == 0
        assert "list" in result.output.lower()

    def test_show_help(self):
        result = runner.invoke(app, ["show", "--help"])
        assert result.exit_code == 0
        assert "show" in result.output.lower() or "skill" in result.output.lower()

    def test_rollback_help(self):
        result = runner.invoke(app, ["rollback", "--help"])
        assert result.exit_code == 0
        assert "rollback" in result.output.lower()


# ── Install command options ──────────────────────────────────────────


class TestInstallOptions:
    def test_install_has_source_argument(self):
        result = runner.invoke(app, ["install", "--help"])
        assert "source" in result.output.lower()

    def test_install_has_local_option(self):
        result = runner.invoke(app, ["install", "--help"])
        assert "--local" in result.output

    def test_install_has_skill_option(self):
        result = runner.invoke(app, ["install", "--help"])
        assert "--skill" in result.output

    def test_install_has_global_option(self):
        result = runner.invoke(app, ["install", "--help"])
        assert "--global" in result.output

    def test_install_has_command_option(self):
        result = runner.invoke(app, ["install", "--help"])
        assert "--command" in result.output


# ── Uninstall command options ────────────────────────────────────────


class TestUninstallOptions:
    def test_uninstall_has_purge_option(self):
        result = runner.invoke(app, ["uninstall", "--help"])
        assert "--purge" in result.output

    def test_uninstall_has_global_option(self):
        result = runner.invoke(app, ["uninstall", "--help"])
        assert "--global" in result.output

    def test_uninstall_has_command_option(self):
        result = runner.invoke(app, ["uninstall", "--help"])
        assert "--command" in result.output


# ── Sync command options ─────────────────────────────────────────────


class TestSyncOptions:
    def test_sync_has_dry_run_option(self):
        result = runner.invoke(app, ["sync", "--help"])
        assert "--dry-run" in result.output

    def test_sync_has_allow_downgrade_option(self):
        result = runner.invoke(app, ["sync", "--help"])
        assert "--allow-downgrade" in result.output


# ── Auth command options ─────────────────────────────────────────────


class TestAuthOptions:
    def test_auth_has_remove_option(self):
        result = runner.invoke(app, ["auth", "--help"])
        assert "--remove" in result.output


# ── Unknown command ──────────────────────────────────────────────────


class TestUnknownCommand:
    def test_unknown_command_fails(self):
        result = runner.invoke(app, ["nonexistent-command"])
        assert result.exit_code != 0
