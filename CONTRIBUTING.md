# Contributing Guidelines

## 1. Getting Started

1. Clone the repository:
   ```bash
   git clone https://github.com/your-org/AI-Digital-Twin-For-Small-Business.git
   cd AI-Digital-Twin-For-Small-Business
   ```

2. Set up the development environment (see `README.md` for full instructions).

3. Read the documentation relevant to your role (see `TEAM_ROLES.md` and `AGENT_PROTOCOL.md`).

## 2. Branching Strategy

```
main              ← stable, deployable
├── dev           ← integration branch
│   ├── feat/forecasting-model    ← feature branches
│   ├── feat/simulator-engine
│   ├── feat/api-endpoints
│   └── feat/dashboard-ui
```

- **Feature branches**: Branch from `dev`, name as `feat/<short-description>`.
- **Bug fixes**: Branch from `dev`, name as `fix/<short-description>`.
- **Documentation**: Branch from `dev`, name as `docs/<short-description>`.

## 3. Commit Messages

Follow the convention in `AGENT_PROTOCOL.md`:

```
[agent-id] type: short description

Examples:
[agent-data] feat: add rolling window features to forecasting pipeline
[agent-sim] fix: correct marketing lift formula for zero spend edge case
[agent-backend] feat: implement /api/simulate endpoint
```

For human contributors, replace `[agent-id]` with your initials:
```
[HZ] feat: add SHAP explainability endpoint
```

## 4. Pull Request Process

1. Create a feature branch from `dev`.
2. Make your changes, ensuring all tests pass.
3. Update documentation if your changes affect APIs, schemas, or configurations.
4. Update `agents/CONTEXT_LEDGER.json` if you made a significant decision.
5. Update `agents/PROGRESS_TRACKING.md` with completed tasks.
6. Submit a PR to `dev` with:
   - A clear title and description.
   - Reference to relevant documentation.
   - Passing CI checks.
7. Request review from at least one other team member.

## 5. Code Style

### Python (Backend)
- Follow [PEP 8](https://peps.python.org/pep-0008/).
- Use type hints for all function signatures.
- Write docstrings for all public functions (Google style).
- Maximum line length: 100 characters.
- Use `black` for formatting: `black --line-length 100 .`
- Use `isort` for import ordering: `isort .`

### TypeScript/JavaScript (Frontend)
- Use ESLint with the Next.js default config.
- Use Prettier for formatting.
- Use functional components with hooks.
- Use TypeScript for all new files.

### General
- No hardcoded secrets or API keys.
- No `print()` statements in production code — use `logging`.
- All new features must have tests.

## 6. Testing

### Before submitting a PR:

```bash
# Backend
pytest tests/ -v --cov=src

# Frontend
cd frontend/
npm test

# Linting
black --check .
isort --check .
cd frontend/ && npx eslint .
```

## 7. Documentation

- Update the relevant spec document if you change an API, formula, or configuration.
- Add a `CONTEXT_LEDGER.json` entry for significant decisions.
- Keep `README.md` up to date with any new setup steps.

## 8. AI‑Generated Code Policy

- AI‑generated code is welcome but must be **reviewed and understood** by the committer.
- Add a comment or commit message note if a significant block was AI‑generated.
- All AI‑generated code must pass the same quality gates as human‑written code.

## 9. Questions?

- Check the documentation in `docs/` first.
- Raise issues in the GitHub Issues tracker.
- Discuss at the weekly sync (see `TEAM_ROLES.md`).
