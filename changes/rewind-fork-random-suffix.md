- `--rewind` fork session names now carry a random suffix
  (fixes #637), like detached run ids, and regenerate while the
  name is taken, so rewinding twice within the same second no
  longer silently overwrites the first fork. Adds one selftest
  rewinding twice and asserting both forks survive.
