import click


def test_bad_parameter_redacts_secret_value(runner):
    @click.command()
    @click.option("--pin", type=click.INT, redact=True)
    def auth(pin):
        click.echo("ok")

    res = runner.invoke(auth, ["--pin", "my-secret-token-999"])
    assert res.exit_code == 2
    assert "my-secret-token-999" not in res.output
    assert "***" in res.output


def test_hide_input_enables_redaction_unless_overridden(runner):
    @click.command()
    @click.option("--code", type=click.INT, hide_input=True)
    @click.option("--visible", type=click.INT, hide_input=True, redact=False)
    def login(code, visible):
        pass

    r1 = runner.invoke(login, ["--code", "secret123"])
    assert r1.exit_code == 2
    assert "secret123" not in r1.output

    r2 = runner.invoke(login, ["--visible", "shown123"])
    assert r2.exit_code == 2
    assert "shown123" in r2.output


def test_context_to_info_dict_redact_secrets_nested_group():
    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option("--token", default="top-secret-default", redact=True)
    @click.option("--mode", default="prod")
    def push(token, mode):
        pass

    with click.Context(cli, info_name="cli") as ctx:
        unredacted = ctx.to_info_dict()
        redacted = ctx.to_info_dict(redact_secrets=True)

    push_unredacted = {
        p["name"]: p["default"] for p in unredacted["command"]["commands"]["push"]["params"]
    }
    push_redacted = {
        p["name"]: p["default"] for p in redacted["command"]["commands"]["push"]["params"]
    }
    assert push_unredacted["token"] == "top-secret-default"
    assert push_redacted["token"] == "***"
    assert push_redacted["mode"] == "prod"
