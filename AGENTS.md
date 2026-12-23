# Repository guidance

## Integration
- Domain: `neve_assari` (`Neve Assari` / HACS `Home Assari`), `cloud_polling`, depends on `recorder`, requires `beautifulsoup4>=4.12.0`.
- Architecture: `ConfigEntry` setup/unload in `__init__.py` with 15-minute polling, persisted state, dispatcher signals, recorder statistics import, and `Platform.SENSOR`. Prefer `DataUpdateCoordinator` if refactoring shared polling.
- CI & Releases: GitHub Actions in `.github/workflows/` runs `hassfest.yaml` and `validate.yaml`; `release.yml` packages `home-assari.zip` per `hacs.json`. No local `tests/` suite is configured.

## Responsibility map
- `custom_components/neve_assari/__init__.py`: ConfigEntry setup/unload, 15-minute polling, persisted state, hourly recorder-statistic import.
- `custom_components/neve_assari/api.py`: aiohttp/Keycloak login, metering-point parsing, authenticated JSON requests, and hourly usage fetches.
- `custom_components/neve_assari/config_flow.py`: username/password flow, metering-point selection, validation, duplicate abort, and entry creation.
- `custom_components/neve_assari/const.py`: domain, credentials/metering keys, URLs, update signal, and shared constants.
- `custom_components/neve_assari/sensor.py`: two energy sensor entities for running total and today's completed consumption.
- `custom_components/neve_assari/translations/en.json`: English config-flow labels, errors, abort text, and sensor names.
- `custom_components/neve_assari/translations/fi.json`: Finnish config-flow labels, errors, abort text, and sensor names.

## Strict rules
- Never search or read `.git/`, `__pycache__/`, `.venv/`, `venv/`, `.pytest_cache/`, `.ruff_cache/`, `node_modules/`, or `custom_components/neve_assari/brand/`.
- Do not inspect or edit `translations/` or `.github/` unless UI text, entity names, or CI workflows explicitly need changes.
- Keep this `AGENTS.md` synchronized and strictly under 45 lines whenever Python modules or platforms are added, renamed, or removed.