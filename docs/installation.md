# Installation

NOMTP requires **Python 3.12 or newer**.

## Install from PyPI

```bash
pip install nomtp
```

## Install from Source

```bash
git clone https://github.com/nomtp/nomtp.git
cd nomtp
pip install -e .
```

## Optional Dependencies

### Development Suite
Includes pytest, ruff, mypy, and cryptography types:
```bash
pip install -e .[dev]
```

### Documentation Builder
Includes MkDocs Material and mkdocstrings:
```bash
pip install -e .[docs]
```

## Verification

Verify that the CLI is correctly installed:

```bash
nomtp --version
```
