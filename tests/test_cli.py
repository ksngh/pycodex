from typer.testing import CliRunner

from pycodex.cli import app


def test_doctor_succeeds() -> None:
    result = CliRunner().invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "ready" in result.output

def test_unknown_command_fails() -> None:
    result = CliRunner().invoke(app, ["not-a-command"])

    assert result.exit_code != 0

def test_help_lists_doctor() -> None:
    result = CliRunner().invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "doctor" in result.output