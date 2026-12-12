"""Deterministic Mermaid architecture diagrams from a repo's import graph.

Issue #297. Read-only and deterministic: the graph is built from the
real file tree plus import/require edges (Python via ``ast``, JS/TS via
a regex scan), grouped by top-level directory, and the compiler only
renders nodes whose path exists in the tree, so a node path is never
invented. The model may add a short streamed explanation around the
result, but it never writes diagram syntax itself.
"""

import ast
import os
import re
from pathlib import Path

DEFAULT_MAX_COMPONENTS = 34

_SOURCE_SUFFIXES = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv",
              "dist", "build", ".next", ".idea", ".hukix"}

# import x from "y" | import "y" | require("y") | import("y")
_JS_IMPORT_RE = re.compile(
    r"(?:from\s+|import\s*\(\s*|require\(\s*|import\s+)['\"]([^'\"]+)['\"]")
_JS_EXTS = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")


def _collect_source_files(root, subdir="."):
    """Source files under ``subdir`` (project-relative), sorted.

    Skips skipped/hidden directories and symlinks that escape the root.
    """
    base = root if subdir in (".", "") else root / subdir
    files = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in _SKIP_DIRS and not d.startswith("."))
        for fn in sorted(filenames):
            f = Path(dirpath) / fn
            if f.suffix not in _SOURCE_SUFFIXES:
                continue
            try:
                if not f.resolve().is_relative_to(root.resolve()):
                    continue
            except OSError:
                continue
            files.append(f.relative_to(root).as_posix())
    return sorted(files)


def _python_module_map(files):
    """Dotted module name -> project-relative file, for .py files."""
    mapping = {}
    for rel in files:
        if not rel.endswith(".py"):
            continue
        dotted = rel[:-3].replace("/", ".")
        if dotted.endswith(".__init__"):
            dotted = dotted[:-len(".__init__")]
        mapping[dotted] = rel
    return mapping


def _resolve_python_module(dotted, mapping):
    """Longest-prefix match of a dotted name in the module map."""
    parts = dotted.split(".")
    for i in range(len(parts), 0, -1):
        hit = mapping.get(".".join(parts[:i]))
        if hit is not None:
            return hit
    return None


def _python_imports(rel, text, mapping):
    """Project-relative files imported by one Python file."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set()
    parts = rel[:-3].split("/")  # package path without .py
    targets = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                hit = _resolve_python_module(alias.name, mapping)
                if hit is not None:
                    targets.add(hit)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                if node.module:
                    for name in (node.module,
                                 *("%s.%s" % (node.module, a.name)
                                   for a in node.names)):
                        hit = _resolve_python_module(name, mapping)
                        if hit is not None:
                            targets.add(hit)
            else:
                # Relative import: level 1 is the file's own package.
                pkg = parts[:-1]
                if node.level - 1 > len(pkg):
                    continue
                base = pkg[:len(pkg) - (node.level - 1)]
                candidates = []
                if node.module:
                    candidates.append(".".join(base + node.module.split(".")))
                    candidates.extend(
                        ".".join(base + node.module.split(".") + [a.name])
                        for a in node.names)
                else:
                    candidates.extend(".".join(base + [a.name])
                                      for a in node.names)
                for name in candidates:
                    hit = _resolve_python_module(name, mapping)
                    if hit is not None:
                        targets.add(hit)
    return targets


def _resolve_js_specifier(spec, importer_dir, root):
    """Resolve a relative JS/TS specifier to a project-relative file."""
    if not spec.startswith("."):
        return None  # bare specifier: an external package, not in the tree
    target = (importer_dir / spec).as_posix()
    candidates = [target]
    candidates.extend(target + ext for ext in _JS_EXTS)
    candidates.extend(target + "/index" + ext for ext in _JS_EXTS)
    for cand in candidates:
        p = root / cand
        try:
            if p.is_file():
                # Normalise away any ".." so the path is tree-relative.
                return p.resolve().relative_to(root.resolve()).as_posix()
        except (OSError, ValueError):
            continue
    return None


def _js_imports(rel, text, root):
    """Project-relative files imported by one JS/TS file."""
    targets = set()
    importer_dir = Path(rel).parent
    for spec in _JS_IMPORT_RE.findall(text):
        hit = _resolve_js_specifier(spec, importer_dir, root)
        if hit is not None:
            targets.add(hit)
    return targets


def _component_of(rel):
    """(component name, representative path) for a project-relative file.

    Files in a subdirectory group under that top-level directory; a
    root-level file is its own component, named after the file stem.
    """
    parts = Path(rel).parts
    if len(parts) == 1:
        return Path(rel).stem, rel
    return parts[0], parts[0]


def build_import_graph(root, subdir="."):
    """Build the import graph for ``subdir`` of the repo at ``root``.

    Returns {"components": {name: {"path":, "files": [...]}},
    "edges": [[src, dst], ...] (sorted, component-level, deduplicated),
    "omitted": <components dropped by the cap>, "total": <all found>}.
    Every component path is checked against the tree before it is kept.
    """
    root = Path(root)
    files = _collect_source_files(root, subdir)
    mapping = _python_module_map(files)
    edges = set()
    components = {}
    for rel in files:
        name, path = _component_of(rel)
        comp = components.setdefault(name, {"path": path, "files": []})
        comp["files"].append(rel)
    for rel in files:
        try:
            text = (root / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if rel.endswith(".py"):
            targets = _python_imports(rel, text, mapping)
        else:
            targets = _js_imports(rel, text, root)
        src = _component_of(rel)[0]
        for target in targets:
            if target == rel:
                continue
            dst = _component_of(target)[0]
            if dst != src:
                edges.add((src, dst))
    # Every node path must exist in the tree; drop any that does not.
    components = {n: c for n, c in components.items()
                  if (root / c["path"]).exists()}
    edges = sorted(e for e in edges if e[0] in components and e[1] in components)
    total = len(components)
    return {"components": components, "edges": edges,
            "omitted": 0, "total": total}


def apply_cap(graph, max_components):
    """Keep the ``max_components`` largest components (deterministic).

    Ranked by file count desc, then name; edges touching a dropped
    component are dropped with it.
    """
    components = graph["components"]
    if len(components) <= max_components:
        return graph
    keep = sorted(components, key=lambda n: (-len(components[n]["files"]), n))
    keep = set(keep[:max_components])
    graph = {"components": {n: components[n] for n in sorted(keep)},
             "edges": [e for e in graph["edges"]
                       if e[0] in keep and e[1] in keep],
             "omitted": len(components) - len(keep),
             "total": graph["total"]}
    return graph


def render_mermaid(graph):
    """Compile the graph to Mermaid source (deterministic).

    Node ids are assigned in sorted component order; labels carry the
    real path and file count, and each node links to its path.
    """
    components = graph["components"]
    ids = {name: "c%d" % i for i, name in enumerate(sorted(components))}
    lines = ["flowchart TD"]
    for name in sorted(components):
        comp = components[name]
        n = len(comp["files"])
        label = "%s<br/>%d file%s" % (comp["path"], n, "s" if n != 1 else "")
        lines.append('    %s["%s"]' % (ids[name], label.replace('"', "'")))
    for src, dst in sorted(graph["edges"]):
        lines.append("    %s --> %s" % (ids[src], ids[dst]))
    for name in sorted(components):
        path = components[name]["path"].replace('"', "'")
        lines.append('    click %s href "%s"' % (ids[name], path))
    return "\n".join(lines)


def diagram(root, subdir=".", max_components=DEFAULT_MAX_COMPONENTS):
    """Full pipeline: graph -> cap -> Mermaid source."""
    graph = apply_cap(build_import_graph(root, subdir), max_components)
    return graph, render_mermaid(graph)
