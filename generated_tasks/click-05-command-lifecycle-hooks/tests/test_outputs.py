import click


def test_before_and_after_invoke_hook_ordering_and_stats(runner):
    events = []
    observed_stats = {}

    @click.command()
    @click.option("--name", default="world")
    @click.pass_context
    def greet(ctx, name):
        events.append(("body", ctx.execution_stats))
        return f"hello {name}"

    @greet.before_invoke
    def on_before(ctx):
        events.append(("before_1", ctx.params["name"]))

    @greet.before_invoke
    def on_before_two(ctx):
        events.append(("before_2", ctx.info_name))

    @greet.after_invoke
    def on_after(ctx, result):
        events.append(("after", result))
        observed_stats.update(ctx.execution_stats or {})

    res = runner.invoke(greet, ["--name", "pacers"], standalone_mode=False)
    assert res.exit_code == 0
    assert res.return_value == "hello pacers"
    assert [e[0] for e in events] == ["before_1", "before_2", "body", "after"]
    assert events[2][1] is None
    assert events[3][1] == "hello pacers"
    assert observed_stats["command"] == "greet"
    assert observed_stats["succeeded"] is True
    assert isinstance(observed_stats["duration_ms"], float)
    assert observed_stats["duration_ms"] >= 0.0


def test_execution_stats_records_failure_and_skips_after_hooks(runner):
    after_called = False
    captured_ctx = []

    @click.command()
    @click.pass_context
    def boom(ctx):
        captured_ctx.append(ctx)
        raise click.ClickException("intentional failure")

    @boom.after_invoke
    def on_after(ctx, result):
        nonlocal after_called
        after_called = True

    res = runner.invoke(boom)
    assert res.exit_code == 1
    assert after_called is False
    assert len(captured_ctx) == 1
    assert captured_ctx[0].execution_stats["succeeded"] is False
    assert captured_ctx[0].execution_stats["command"] == "boom"
