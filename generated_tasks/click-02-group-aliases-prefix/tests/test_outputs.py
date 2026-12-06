import pytest
import click


def test_command_aliases_dispatch_and_help(runner):
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["st", "stat"])
    def status():
        """Show repository status."""
        click.echo("status-ok")

    res1 = runner.invoke(cli, ["st"])
    assert res1.exit_code == 0
    assert res1.output.strip() == "status-ok"

    res2 = runner.invoke(cli, ["stat"])
    assert res2.exit_code == 0
    assert res2.output.strip() == "status-ok"

    help_res = runner.invoke(cli, ["--help"])
    assert help_res.exit_code == 0
    assert "status (st, stat)" in help_res.output


def test_alias_collision_raises_value_error():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["d"])
    def deploy():
        pass

    with pytest.raises(ValueError):
        @cli.command(aliases=["d"])
        def destroy():
            pass


def test_prefix_match_unique_and_ambiguous(runner):
    @click.group(allow_prefix_match=True)
    def cli():
        pass

    @cli.command()
    def build():
        click.echo("built")

    @cli.command()
    def deploy():
        click.echo("deployed")

    @cli.command()
    def describe():
        click.echo("described")

    ok = runner.invoke(cli, ["bui"])
    assert ok.exit_code == 0
    assert ok.output.strip() == "built"

    amb = runner.invoke(cli, ["de"])
    assert amb.exit_code == 2
    assert "ambiguous command" in amb.output.lower()
    assert "deploy" in amb.output and "describe" in amb.output

    miss = runner.invoke(cli, ["zzz"])
    assert miss.exit_code == 2
    assert "no such command" in miss.output.lower()
