# sk-py-django

sk-py-django: generated from the skeletons catalog

Generated from the `py-django` template of the skeletons catalog: a Django 6 service with a Django Ninja API on
Postgres, the admin, a small HTML page, and a reusable **Job/JobItem** module run by
Celery (Redis broker);
containerised, with tests at every layer and configuration for `local`, `ci`, `stg` and `prod`.

## Quick start

```bash
make setup     # uv sync (creates uv.lock: commit it) + git hooks
make up        # web + worker + beat + Redis + Postgres + migrations on http://127.0.0.1:14200
make ci        # what the PR pipeline runs (incl. Testcontainers and a Docker smoke test)
make down
```
For a reload loop on the host: `make up` (for the database and Redis), then `make run` and `make worker`.
Admin user: `uv run python -m sk_py_django.manage createsuperuser`, then `/admin/`.

## Endpoints

| Path | What |
|---|---|
| `GET /healthz` | liveness (no dependencies), with the build version |
| `GET /readyz` | readiness: the database and the broker answer (503 otherwise) |
| `/api/v1/notes` | the example API: create, list (paging, `include_archived`), get, update, archive |
| `/api/v1/jobs` | jobs: create (`Idempotency-Key`), list, get (counts + progress %), items (filter by status), cancel, retry |
| `GET /` | a small HTML page (forms, no JavaScript): the target of the test-automation templates |
| `/admin/` | Django admin: notes; jobs with progress, items inline, cancel / retry actions |
| `/api/v1/openapi.json`, `/api/v1/docs` | only when `DOCS_ENABLED=true` (local, ci, stg) |

Errors are RFC 9457 problem details (`application/problem+json`).

## Jobs: one action, many units of work

A **job** has a `kind`, `params` and one **item** per unit of work; the kind's handler is registered by a feature
(`jobs.registry`): `plan(params) -> payloads` once at creation, `handle(payload) -> result` per item. The example
kind `notes.archive_old` (`{"days": 30}`) archives every note not updated for that many days, one item per note.

```bash
curl -X POST localhost:14200/api/v1/jobs -H 'Content-Type: application/json' -H 'Idempotency-Key: k1' \
     -d '{"kind": "notes.archive_old", "params": {"days": 30}}'
```

- **Statuses**: job `pending → running → succeeded | failed | partially_failed | cancelled`; items `pending →
  running → succeeded | failed | cancelled` (a failed job's items can be retried).
- **Retries**: `RetryableError` (or any unexpected exception) retries with exponential backoff and full jitter up to
  the kind's `max_attempts`; `PermanentError` fails the item at once.
- **Exactly-once finish**: an item is claimed with `SELECT … FOR UPDATE SKIP LOCKED` and leased to one worker
  (`JOB_LEASE_SECONDS`); its outcome and the job's counters are written in one transaction that locks the job row,
  so the final status is set exactly once (no chords). A worker that dies loses its lease and the item runs again:
  **handlers must be idempotent**.
- **Cancel**: pending items are cancelled at once; running items finish and still count.
- **Executor** (`JOB_EXECUTOR`): `celery` here: one task per item (`acks_late`, retries as delayed messages);
  beat re-sends items whose message may be lost (`jobs.requeue_stale`, every minute). The other choice of the
  template is `db`, a worker polling Postgres (`manage.py run_job_worker`). Tests use `inline`.

## Commands

| Target | Does |
|---|---|
| `make lint` / `make typecheck` | ruff, import-linter (layers), deptry / mypy strict (django-stubs) + basedpyright |
| `make test` | unit + architecture tests with branch coverage (≥ 85 %), on SQLite with the inline executor |
| `make test-int` | Testcontainers Postgres + Redis: migrations, two workers never run one item, an expired lease is taken over, cancellation, a real Celery worker |
| `make config-check` | `config/{local,ci,stg,prod}.env`: parity, no secret literals, prod invariants; loads each one |
| `make docker-build` / `make smoke` | build the image / run the stack (ephemeral ports): `/readyz`, the page, a job to `succeeded` |
| `make migrate` / `make makemigrations` | apply / create migrations |
| `make ci` | setup, lint, typecheck, test, test-int, config-check, docker-build, smoke |

## Environments: local + CI / STG / PROD

`APP_ENV` selects `config/<env>.env` (typed settings, `config/app.py`) and the Django settings module
`sk_py_django.settings.<env>`: `base.py` holds everything, `local`/`ci`/`stg`/`prod` change only what differs
(HTTPS redirect, secure cookies, HSTS: 1 hour in ci, 1 day in stg, 1 year + preload in prod). Deployed
environments must have https URLs, no `*` host, JSON logs, no debug; prod has the API docs off. `SECRET_KEY`,
`DB_PASSWORD` and `REDIS_PASSWORD` are secrets: in `ci`/`stg`/`prod` the
file holds a `secretsmanager:` reference and the platform injects the real value as an environment variable; the
app refuses to start without it. Locally, Postgres runs with trust authentication, bound to 127.0.0.1.

## Runtime conventions

JSON logs (`env`, `service`, `version` on every line, one line per request), a non-root container with a read-only
root file system and a `HEALTHCHECK`; static files are collected at build time and served by whitenoise. The same
image runs `web` (uvicorn, ASGI), `worker`, `beat` and `migrate` (see
`compose.yaml`).

## Layout and layers

```
src/sk_py_django/
  config/     typed settings (app.py), logging, APP_ENV -> settings module
  settings/   Django settings: base + local, ci, stg, prod (+ test)
  core/       health, the Ninja API object + problem details, access log
  notes/      the example feature: domain (pure) < models < services < jobs (the example kind) < api, views, admin
  jobs/       domain (pure) < models, ports, registry < services < executors, tasks < api, admin, worker command
  urls.py, asgi.py, manage.py, celery.py
```
`make lint` enforces the arrows (import-linter): domains are framework-free, services never import an executor,
and `jobs` knows no feature.## Delete the example

The example feature is the `notes` app (with its migration, template and tests) and its job kind
(`notes/jobs.py`). Keep `jobs/` and register your own kinds from your app's `AppConfig.ready()`.
