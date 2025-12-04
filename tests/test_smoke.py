from click.testing import CliRunner
from epic_events.cli.main import cli


def test_cli_check():
    runner = CliRunner()
    result = runner.invoke(cli, ["check"])
    assert result.exit_code == 0
    assert "EpicEvents CLI opérationnel" in result.output
