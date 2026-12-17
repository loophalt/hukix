- Removed the stray `prwatch-0123pkt-1217/` worktree gitlinks
  (fixes #659) that shipped in every clone as broken
  submodule-looking directories, and extended `.gitignore` to cover
  `.env`, `node_modules/`, `dist/`, `*.vsix` and worktree scratch
  directories (`prwatch-*/`, `.worktrees/`, `worktrees/`). Adds one
  selftest asserting the ignore patterns stay in place.
