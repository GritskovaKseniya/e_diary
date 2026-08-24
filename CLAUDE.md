# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

e_diary is a Django-based school electronic diary (electronic gradebook/timetable system,
UI text in Russian). It has three user-facing surfaces built with Django templates
(server-rendered), plus one React SPA for the teacher gradebook:

- **core** — shared domain models (`Classes`, `Students`, `Teachers`, `Parents`, `Lessons`,
  `OneLesson`, `Grade`, `TimeSlot`, `DateSlot`) and the student-facing views/templates
  (timetable, homework, grades, progress table/graph). Also owns `core/api_urls.py` /
  `core/api_views.py`, the JSON API consumed by the React frontend, and `core/decorators.py`
  (the shared `group_required(*names)` decorator).
- **teacher** — teacher-facing Django views/templates (timetable, progress table) and
  `teacher/utils.py` (timetable building, Excel timetable import via pandas).
- **parent** — parent-facing views/templates; a parent has a `ManyToMany` to their
  `Students` (children) and can view each child's grades/progress.
- **students** — despite the name, this app does **not** contain student views. It is the
  Django host for the compiled React app (see Frontend below): a catch-all URL that serves
  `students/templates/students/index.html` and static assets, gated to `admin`/`teacher`
  groups. This is the "teacher gradebook" SPA (grade entry UI).
- **frontend** — the React/TypeScript SPA source, built with Vite. Its output is written
  directly into the `students` app (not into a local `frontend/dist`) via `vite.config.ts`.

All apps share the `core` models — `teacher`, `parent`, and `students` have empty
`models.py` files by design.

### Auth & access control

- Standard Django auth (`django.contrib.auth`), with Django **groups** (`student`,
  `teacher`/`admin`, `parents`) used for authorization via the shared `group_required(*names)`
  decorator in `core/decorators.py` (imported by `core/views.py`, `parent/views.py`, and
  `students/views.py`; superusers always pass). There's no `Meta.ordering`/DRF — views are
  plain Django function views returning `render()` or `JsonResponse`.
- Login is a single shared form at `/form` (`core.views.authorization`); it looks up the
  authenticated user across `Teachers`/`Students`/`Parents` and redirects to `/students`,
  `/`, or `/parent` respectively. `LOGIN_URL = '/form'`. Note: if an authenticated user has
  no matching `Teachers`/`Students`/`Parents` row (e.g. a bare superuser account), this view
  falls through without returning a response and Django raises a 500 — known bug, not fixed.
- The React SPA (teacher gradebook) relies on Django session auth — API calls use
  `credentials: 'same-origin'` against a relative `/api` base URL. `students/views.py:main`
  is decorated `@ensure_csrf_cookie` so the SPA always has a fresh `csrftoken` cookie, and
  `frontend/src/api.ts` sends it back as `X-CSRFToken` on every POST — the `core/api_views.py`
  endpoints are no longer `@csrf_exempt`.

### URL routing

Top-level (`e_diary/urls.py`) mounts each app at its own prefix: `/` → core (student views),
`/teacher/`, `/parent/`, `/students/` (React SPA), `/admin/` (Django admin). `core`'s own
`api/` sub-path (`/api/...`) serves the JSON API used by the SPA.

### Data model notes (`core/models.py`)

- `Students.user` / `Teachers.user` / `Parents.user` are `OneToOneField`s (one profile per
  Django `User`).
- `OneLesson` is a single scheduled lesson occurrence (date + `TimeSlot` + `Lessons` +
  `Teachers` + `Classes`), unique per `(date, lesson_time, a_class)` *and* per
  `(date, lesson_time, teacher)` (a class can't double-book, and neither can a teacher). It
  also carries `homework` and `comment_teacher` free-text fields edited from the teacher SPA.
  `lesson_status` distinguishes active/canceled/substituted lessons.
  `Grade` references `OneLesson` (not just a date), is unique per `(lesson, student,
  grade_type)`, and has a `grade_type` (lesson_work/test/control_test/homework) and a 1–5
  `grade` value.
- `DateSlot` defines the four school quarters (`quarter_number`, `date_begin`, `date_end`);
  `core/utils.py:get_quarter()` maps a date to its quarter, including the holiday gaps
  between quarters and summer before/after the school year — covered by
  `core/tests/test_utils.py:GetQuarterTests`.
- Grade type / display-string conversions go through the free functions
  `norm_view_for(grade_type)` and `from_str_to_choise(str_type)` in `core/models.py` (thin
  wrappers around `GradeType.label`/`GradeType.choices`) — used wherever the API/templates
  need to convert between the integer `GradeType` and its Russian display string.
- `Classes.number` is unique; `TimeSlot`'s 7 fixed lesson slots are still duplicated as
  hardcoded lists in both `core/utils.py:get_timetable` and `teacher/utils.py:get_timetable`
  rather than queried from the `TimeSlot` table — a known, not-yet-fixed inconsistency.

## Development commands

Backend (from `e_diary/`, the directory containing `manage.py`; a `.venv` and
`requirements.txt` live there too):

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # first-time setup
cp .env.example .env   # then fill in DJANGO_SECRET_KEY etc; .env is gitignored
python manage.py runserver          # or: python e-diary.py
python manage.py migrate
python manage.py test               # core/teacher/parent have real tests; students is a stub
python manage.py test core          # run a single app's tests
python manage.py test core.tests.test_schema   # run a single test module
python manage.py createsuperuser
```

`SECRET_KEY`/`DEBUG`/`ALLOWED_HOSTS` in `e_diary/settings.py` are read from the environment
(via `python-dotenv` loading `.env`) rather than hardcoded.

Tests live in a `tests/` package per app (`core/tests/test_utils.py`,
`core/tests/test_models.py`, `core/tests/test_schema.py`, `core/tests/test_views.py`,
similarly under `teacher/tests/` and `parent/tests/`) rather than a single `tests.py` —
add new test modules there rather than growing one file. `students` has no real Python
logic (just a gated SPA host), so it has no test package.

One-off data loaders (run via `python manage.py shell < script` — plain scripts that import
Django models directly, not management commands):
- `load_data.py` — seeds demo users/classes/lessons/teachers/students from `data.json`.
- `teacher/utils.py:add_timetable()` — imports a weekly timetable from `timetable.xlsx`
  (via `pandas`) into `OneLesson`. Sheet name (`class5`) and week are hardcoded; column
  headers are in Russian.

### Frontend (React SPA in `frontend/`, built with Vite)

```bash
cd frontend
yarn install
yarn start     # `vite build --watch`: rebuilds into ../students on every save, no HMR
yarn build     # one-shot production build, also writes into ../students
yarn test      # vitest (watch mode); yarn test:ci for a single non-watch run
```

`vite.config.ts` sets `base: '/students/static/'` and `build.outDir` to `../students/static`,
plus a small `writeBundle` plugin that relocates the built `index.html` to
`../students/templates/students/index.html` — so the SPA is always built directly into the
Django app that serves it (`students/urls.py` + `students/views.py`), same-origin with the
Django API. There is no separate JS dev server: the dev workflow is `yarn start` (watch
rebuild) in one terminal + `manage.py runserver` in another, browsing
`http://127.0.0.1:8000/students/` and refreshing manually after each rebuild. This is
deliberate — a standalone Vite dev server on its own port would be cross-origin from Django,
which would break the `credentials: 'same-origin'` session-cookie auth the SPA relies on.
`frontend/src/api.ts` uses a relative `/api` base URL (resolves against whatever origin
actually serves the page).

## Working across the Django/React boundary

When adding or changing an API endpoint used by the gradebook SPA:
1. Add/modify the view in `core/api_views.py` and wire it in `core/api_urls.py`. POST
   endpoints are CSRF-protected (no `@csrf_exempt`) — the frontend must send `X-CSRFToken`.
2. Add/modify the matching fetch wrapper in `frontend/src/api.ts` (POST helpers go through
   the shared `postHeaders()` helper, which attaches `X-CSRFToken` from the `csrftoken`
   cookie — reuse it rather than building headers by hand).
3. Rebuild (`yarn build` or `yarn start`) so the compiled output lands in `students/`.

Most `core/api_views.py` endpoints look up `request.user` against `Teachers`/`Students` by
hand (`Model.objects.filter(user=...)[0]`) rather than using `request.user.teacher` reverse
relations — follow this existing pattern for consistency rather than introducing new ORM
access patterns.
