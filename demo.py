"""Backward-compatible entry point; see `python demo.py --help`."""

from cli import main


if __name__ == "__main__":
    raise SystemExit(main())
