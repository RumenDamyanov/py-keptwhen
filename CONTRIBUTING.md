# Contributing to keptwhen

Thanks for helping with keptwhen.

## Setup

1. Fork the repository.
2. Clone your fork.
3. Install [uv](https://docs.astral.sh/uv/) and run `uv sync`.

## Tests and checks

```bash
make test
make quality
make coverage
```

`make quality` runs the tests, mypy, and Ruff. `make fix` formats the tree and applies safe lint fixes. `make wiki` checks the local wiki pages.

## Pull requests

- Add tests for new behaviour.
- Update the README and the wiki pages when the public commands or reason codes change.
- Use a conventional commit such as `feat:`, `fix:`, `test:`, or `docs:`.

## Issues

Use the [GitHub issue tracker](https://github.com/RumenDamyanov/py-keptwhen/issues). Include the Python version, the command, and a short description of the clocks on the file.

## Code of Conduct

Be respectful and inclusive. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
