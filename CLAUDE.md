# kanban — architecture notes

Personal project tracker (kanban of projects synced from GitHub). Single-user,
no auth, deployed nowhere yet (tailnet host runs it directly).

## Shape

Mirrors chore-tracker: root `main.py` launcher → uvicorn `kanban.main:app` on
**:3040** (reload in dev); flat package `kanban/` (`main.py` routes, `db.py`
persistence, `sync.py` GitHub); `frontend/` is a Vue 3 SPA from app-template,
vite dev on **:3041** proxying `/api` → 3040. In prod the backend serves
`frontend/dist` same-origin (StaticFiles `/assets` mount + SPA catch-all
registered last) — no CORS anywhere, keep it that way.

## Conventions / gotchas

- `kanban/db.py` reads `KANBAN_BASE` / `KANBAN_DB` and connects **at import
  time**. Tests must set env vars before importing anything from `kanban`
  (see `tests/conftest.py`). One module-level connection; all routes are
  async on one event loop, so access is serialized. Writes go through
  `with conn:` transactions.
- **Hierarchy:** projects → columns (each project's own kanban; default
  Todo/Doing/Done, `is_done` flag drives the done-count) → tasks. Column
  deletion is guarded (never the last column, never one with tasks).
- **The sync invariant:** `sync.apply()` upserts `repos` metadata columns,
  and auto-creates an "idea" card (setting `repos.project_id`) for repos that
  are unassigned and non-archived. It never overwrites a user-set assignment
  and never modifies existing `projects`, `columns`, or `tasks` — kanban
  state, grouping, notes, tasks are user state. Any future sync feature must
  preserve this.
- **Husk rule** (`db._maybe_delete_husk`): when a repo is reassigned away,
  its old project is deleted only if it has no repos, no tasks, empty notes,
  AND still carries the repo's name (i.e. an untouched sync-auto-created
  card). Don't loosen these guards.
- Move/reorder: `db.move(table, id, status, index)` rewrites `sort_order`
  0..n for both affected columns in one transaction. Tasks are scoped per
  project; projects are global per column.
- Sync uses the `gh` CLI via subprocess (authed on the host) — not the REST
  API. Owners list is `sync.OWNERS`.
- Migrations: none. `CREATE TABLE IF NOT EXISTS` at import; schema changes are
  hand-run `ALTER TABLE` (or delete `kanban.sqlite` and resync — state is cheap).
- Frontend inherits app-template conventions: HSL triplet tokens (don't let
  the shadcn CLI rewrite `src/assets/index.css`), icons from `@lucide/vue`,
  theme presets in `src/assets/themes/`. Drag-and-drop is `vuedraggable`
  (`:list` mode — it mutates the arrays in place; that IS the optimistic
  update, the `@change` handler just PATCHes and refetches on error).
- `tsconfig` has `erasableSyntaxOnly` — no TS constructor parameter
  properties / enums.

## Dev

`direnv allow`, then `dev` (both servers), `check` (vue-tsc + pytest),
`build` + `serve` (prod mode on :3040). Tests: `pytest` — API tests
monkeypatch `sync.fetch_repos`, nothing hits the network.
