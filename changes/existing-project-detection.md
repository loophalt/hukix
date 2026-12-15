- Existing-project mode: detect the stack and extend it (fixes #94).
  At session start the project stack is identified from marker files
  (`package.json` with framework configs like `next.config.*` /
  `tailwind.config.*`, `pyproject.toml` / `requirements.txt` /
  `manage.py`, `go.mod`, `Cargo.toml`, and monorepo workspaces with
  their subpackages), recorded in session state (saved and restored
  with the session), and shown to the user once — `Detected: Next.js
  15 + Tailwind — using npm run build`. The plan/build pipeline gets
  the detected stack and the project's real build/test/dev/lint
  commands (package.json scripts via its package manager, `uv run
  pytest`, `go test ./...`, …) in the system prompt and extends the
  project in place; `scaffold_project` refuses to drop a greenfield
  template beside an existing project unless `force: true` marks an
  explicitly separate new app. Detection is correctable via the
  `project_stack` config key (label/language/framework/
  package_manager/*_command overrides, or `false` to disable). 8 new
  selftests cover Next.js+Tailwind, FastAPI, Go and monorepo fixtures.
