# Contributing to NOMTP

Thank you for your interest in contributing to the **Network-Oriented Media Transfer Protocol (NOMTP)**!

## Development Workflow

1. Fork the repository on GitHub: `https://github.com/TypeAbdullah/nomtp`
2. Clone your fork locally:
   ```bash
   git clone https://github.com/<your-username>/nomtp.git
   cd nomtp
   ```
3. Install development dependencies:
   ```bash
   pip install -e .[dev,docs]
   ```
4. Run tests:
   ```bash
   pytest
   ```
5. Check code quality:
   ```bash
   ruff check .
   mypy src/nomtp
   ```

## Pull Request Guidelines

- Ensure all existing and new unit tests pass.
- Maintain full type hints across all Python modules.
- Adhere to the NOMTP wire specification defined in `PROTOCOL.md`.
- Keep pull requests focused on a single feature or bugfix.
