#!/usr/bin/env python3
"""Static architecture audit for VNVoice; no runtime imports required."""
from __future__ import annotations

import argparse
import ast
import json
from collections import Counter, defaultdict
from pathlib import Path


def module_name(path: Path, source_root: Path) -> str:
    return ".".join(path.relative_to(source_root).with_suffix("").parts)


def resolve_import(current: str, node: ast.ImportFrom) -> str | None:
    if node.level == 0:
        return node.module
    parts = current.split(".")
    package = parts[:-1]
    if node.level > 1:
        package = package[: max(0, len(package) - node.level + 1)]
    if node.module:
        package += node.module.split(".")
    return ".".join(package) if package else None


def audit(source_root: Path) -> dict:
    files = sorted(source_root.rglob("*.py"))
    modules = {module_name(p, source_root): p for p in files}
    graph: dict[str, set[str]] = defaultdict(set)
    eager_graph: dict[str, set[str]] = defaultdict(set)
    symbols: dict[str, list[dict]] = defaultdict(list)
    oversized: list[dict] = []
    parse_errors: list[dict] = []
    main_stats: dict = {}

    for path in files:
        mod = module_name(path, source_root)
        try:
            text = path.read_text(encoding="utf-8-sig")
            tree = ast.parse(text, filename=str(path))
        except Exception as exc:
            parse_errors.append({"module": mod, "error": str(exc)})
            continue
        def visit_imports(nodes, destination):
            for node in nodes:
                # Imports inside functions/classes are lazy dependency edges, not
                # necessarily module-initialization cycles.
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                    continue
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name in modules:
                            destination[mod].add(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    target = resolve_import(mod, node)
                    if target in modules:
                        destination[mod].add(target)
                for child in ast.iter_child_nodes(node):
                    if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                        visit_imports([child], destination)
        visit_imports(tree.body, eager_graph)
        # Include nested/lazy imports in the broader dependency graph as well.
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in modules:
                        graph[mod].add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                target = resolve_import(mod, node)
                if target in modules:
                    graph[mod].add(target)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                symbols[node.name].append({"module": mod, "line": node.lineno, "kind": type(node).__name__})
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                size = (node.end_lineno or node.lineno) - node.lineno + 1
                if size >= 250:
                    oversized.append({"module": mod, "name": node.name, "kind": type(node).__name__,
                                      "start": node.lineno, "end": node.end_lineno, "lines": size})
        if path.name == "main.py":
            main = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "MainWindow"), None)
            methods = []
            if main:
                methods = [{"name": n.name, "start": n.lineno, "end": n.end_lineno,
                            "lines": (n.end_lineno or n.lineno) - n.lineno + 1}
                           for n in main.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            main_stats = {"lines": len(text.splitlines()), "bytes": len(text.encode()),
                          "main_window_methods": len(methods),
                          "main_window_lines": ((main.end_lineno or main.lineno) - main.lineno + 1) if main else 0,
                          "largest_methods": sorted(methods, key=lambda x: x["lines"], reverse=True)[:30]}

    fan_in = Counter(dst for src, dsts in graph.items() for dst in dsts)
    fan_out = Counter({src: len(dsts) for src, dsts in graph.items()})
    duplicates = {name: entries for name, entries in sorted(symbols.items())
                  if len(entries) > 1 and not name.startswith("_")}

    # Tarjan SCC: cycles are review candidates, not automatic defects.
    def strongly_connected_components(dependencies):
        index = 0
        stack: list[str] = []
        on_stack: set[str] = set()
        indices: dict[str, int] = {}
        low: dict[str, int] = {}
        cycles: list[list[str]] = []
        def visit(v: str) -> None:
            nonlocal index
            indices[v] = low[v] = index
            index += 1
            stack.append(v); on_stack.add(v)
            for w in dependencies.get(v, ()):
                if w not in indices:
                    visit(w); low[v] = min(low[v], low[w])
                elif w in on_stack:
                    low[v] = min(low[v], indices[w])
            if low[v] == indices[v]:
                component = []
                while True:
                    w = stack.pop(); on_stack.remove(w); component.append(w)
                    if w == v: break
                if len(component) > 1 or (len(component) == 1 and component[0] in dependencies.get(component[0], ())):
                    cycles.append(sorted(component))
        for mod in modules:
            if mod not in indices: visit(mod)
        return sorted(cycles, key=lambda x: (-len(x), x))
    eager_cycles = strongly_connected_components(eager_graph)
    dependency_cycles = strongly_connected_components(graph)

    return {
        "module_count": len(files), "import_edge_count": sum(len(v) for v in graph.values()),
        "main": main_stats,
        "eager_import_edge_count": sum(len(v) for v in eager_graph.values()),
        "eager_import_cycles": eager_cycles,
        "dependency_cycles": dependency_cycles,
        "highest_fan_in": [{"module": k, "count": v} for k, v in fan_in.most_common(30)],
        "highest_fan_out": [{"module": k, "count": v} for k, v in fan_out.most_common(30)],
        "public_duplicate_symbols": duplicates,
        "oversized_definitions": sorted(oversized, key=lambda x: x["lines"], reverse=True),
        "parse_errors": parse_errors,
    }


def render_markdown(data: dict) -> str:
    m = data["main"]
    out = ["# VNVoice – Static Architecture Audit", "",
           "> Static AST/import analysis only. Duplicate names and import cycles are review candidates, not proof of defects.", "",
           "## Overview", "", f"- Python modules: **{data['module_count']}**",
           f"- Internal import edges: **{data['import_edge_count']}**",
           f"- `main.py`: **{m.get('lines', 0):,} lines**, **{m.get('bytes', 0):,} bytes**",
           f"- `MainWindow` methods: **{m.get('main_window_methods', 0)}**",
           f"- `MainWindow` span: **{m.get('main_window_lines', 0):,} lines**", "",
           "## MainWindow – largest methods", "", "| Method | Lines | Range |", "|---|---:|---:|"]
    for x in m.get("largest_methods", []): out.append(f"| `{x['name']}` | {x['lines']} | {x['start']}–{x['end']} |")
    out += ["", "## Highest fan-in modules", "", "| Module | Importers |", "|---|---:|"]
    for x in data["highest_fan_in"][:20]: out.append(f"| `{x['module']}` | {x['count']} |")
    out += ["", "## Eager import cycles", ""]
    out += ["- `" + "` ↔ `".join(c) + "`" for c in data["eager_import_cycles"]] or ["- No eager cycles detected by this resolver."]
    out += ["", "## Full dependency strongly-connected components", ""]
    out += [f"- {len(c)} modules: `" + "`, `".join(c[:18]) + ("`, …" if len(c) > 18 else "`") for c in data["dependency_cycles"]] or ["- None detected."]
    out += ["", "## Public duplicate top-level names", ""]
    if data["public_duplicate_symbols"]:
        for name, entries in data["public_duplicate_symbols"].items():
            out.append(f"- `{name}`: " + ", ".join(f"`{x['module']}:{x['line']}`" for x in entries))
    else: out.append("- None detected.")
    out += ["", "## Large definitions (250+ lines)", "", "| Module | Definition | Lines |", "|---|---|---:|"]
    for x in data["oversized_definitions"][:50]: out.append(f"| `{x['module']}` | `{x['name']}` | {x['lines']} |")
    out += ["", "## Interpretation and safe refactor order", "",
            "1. Extract cohesive UI controllers from `MainWindow` by feature area, preserving public slots and signal contracts.",
            "2. Move video tab construction and video workflows first; then video AI review; then settings.",
            "3. Add import-contract tests and GUI smoke tests after each extraction.",
            "4. Consolidate only demonstrably equivalent helpers; keep domain-specific caches and leases separate.",
            "5. Remove code only when import/use analysis and regression tests both establish it is dead.", "",
            "## Limitations", "",
            "The full dependency graph includes imports inside functions and classes; its strongly-connected components are not necessarily import-time cycles. Eager import cycles count only module-scope imports.",
            "This report does not execute the GUI, model inference, FFmpeg/NVENC, or device-specific paths. Dynamic imports and runtime plugin loading may not appear in the graph.", ""]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("src/vnvoice"))
    parser.add_argument("--out", type=Path, default=Path("reports/architecture"))
    args = parser.parse_args()
    data = audit(args.source)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "architecture.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    (args.out / "architecture.md").write_text(render_markdown(data), encoding="utf-8")
    print(f"Modules: {data['module_count']}; eager import edges: {data['eager_import_edge_count']}; eager cycles: {len(data['eager_import_cycles'])}; dependency SCCs: {len(data['dependency_cycles'])}; parse errors: {len(data['parse_errors'])}")
    print(f"Wrote {args.out / 'architecture.md'} and architecture.json")
    return 1 if data["parse_errors"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
