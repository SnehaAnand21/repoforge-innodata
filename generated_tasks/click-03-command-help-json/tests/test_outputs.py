import json
import click


def test_command_help_json_serializable_with_callables():
    @click.command()
    @click.option("--count", default=lambda: 3, type=click.Choice(["1", "3", "5"]))
    @click.argument("target")
    def sync(count, target):
        """Synchronize target artifacts."""

    with click.Context(sync, info_name="sync") as ctx:
        raw = ctx.get_help_json()
        parsed = json.loads(raw)

    assert parsed["name"] == "sync"
    assert "Usage: sync" in parsed["usage"]
    assert parsed["short_help"] == "Synchronize target artifacts."
    param_names = [p["name"] for p in parsed["params"]]
    assert "count" in param_names and "target" in param_names


def test_group_to_help_dict_skips_hidden_commands():
    @click.group()
    def cli():
        """Root CLI."""

    @cli.command()
    def visible():
        """Visible subcommand."""

    @cli.command(hidden=True)
    def secret():
        """Hidden subcommand."""

    with click.Context(cli, info_name="cli") as ctx:
        data = json.loads(cli.get_help_json(ctx, indent=None))

    assert "visible" in data["commands"]
    assert "secret" not in data["commands"]
    assert data["commands"]["visible"]["usage"].startswith("Usage: cli visible")
