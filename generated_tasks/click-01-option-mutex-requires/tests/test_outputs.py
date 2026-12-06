import click


def test_mutually_exclusive_rejects_both_options(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, mutually_exclusive=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True)
    def export(as_json, as_yaml):
        click.echo(f"json={as_json},yaml={as_yaml}")

    ok = runner.invoke(export, ["--json"])
    assert ok.exit_code == 0
    assert "json=True" in ok.output

    bad = runner.invoke(export, ["--json", "--yaml"])
    assert bad.exit_code == 2
    assert "mutually exclusive" in bad.output.lower()


def test_mutually_exclusive_ignores_false_negated_flag(runner):
    @click.command()
    @click.option("--json/--no-json", default=False, mutually_exclusive=["--yaml"])
    @click.option("--yaml", is_flag=True)
    @click.option("--xml", default="fallback", mutually_exclusive=["--yaml"])
    def export(json, yaml, xml):
        click.echo(f"json={json},yaml={yaml},xml={xml}")

    res = runner.invoke(export, ["--no-json", "--yaml"])
    assert res.exit_code == 0
    assert "json=False,yaml=True,xml=fallback" in res.output


def test_requires_enforces_companion_option(runner):
    @click.command()
    @click.option("--ssl", is_flag=True, requires=["cert_path"])
    @click.option("--cert-path", default=None)
    def serve(ssl, cert_path):
        click.echo(f"ssl={ssl},cert={cert_path}")

    missing = runner.invoke(serve, ["--ssl"])
    assert missing.exit_code == 2
    assert "requires" in missing.output.lower()

    ok = runner.invoke(serve, ["--ssl", "--cert-path", "/etc/cert.pem"])
    assert ok.exit_code == 0
    assert "cert=/etc/cert.pem" in ok.output


def test_requires_accepts_envvar_source(runner):
    @click.command()
    @click.option("--deploy", is_flag=True, requires=["token"])
    @click.option("--token", envvar="APP_DEPLOY_TOKEN")
    def run(deploy, token):
        click.echo(f"deploy={deploy},ok={bool(token)}")

    res = runner.invoke(run, ["--deploy"], env={"APP_DEPLOY_TOKEN": "tok-123"})
    assert res.exit_code == 0
    assert "ok=True" in res.output
