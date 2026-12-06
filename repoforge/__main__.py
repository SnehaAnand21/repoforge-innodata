"""Module entrypoint for `python -m repoforge`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
