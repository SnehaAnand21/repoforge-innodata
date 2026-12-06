"""AST and Git repository profiler for RepoForge."""

from __future__ import annotations

import ast
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ModuleProfile:
    """Extracted structural summary of a single Python source file."""

    rel_path: str
    classes: dict[str, list[str]] = field(default_factory=dict)
    functions: list[str] = field(default_factory=list)
    line_count: int = 0


@dataclass
class RepoProfile:
    """Repository profile extracted from a clean git commit."""

    repo_path: str
    repo_name: str
    base_commit: str
    is_clean: bool
    tag_or_branch: str
    modules: list[ModuleProfile] = field(default_factory=list)
    public_symbols: set[str] = field(default_factory=set)
    test_files: list[str] = field(default_factory=list)

    def has_symbol(self, name: str) -> bool:
        """Check whether a symbol or method name already exists in the AST."""
        if name in self.public_symbols:
            return True
        for mod in self.modules:
            if name in mod.functions or name in mod.classes:
                return True
            for methods in mod.classes.values():
                if name in methods:
                    return True
        return False

    def to_summary_dict(self) -> dict[str, object]:
        """Return JSON-serializable repository overview."""
        total_classes = sum(len(m.classes) for m in self.modules)
        total_methods = sum(
            len(methods) for m in self.modules for methods in m.classes.values()
        )
        total_functions = sum(len(m.functions) for m in self.modules)
        return {
            "repo_name": self.repo_name,
            "repo_path": self.repo_path,
            "base_commit": self.base_commit,
            "is_clean": self.is_clean,
            "tag_or_branch": self.tag_or_branch,
            "module_count": len(self.modules),
            "class_count": total_classes,
            "method_count": total_methods,
            "function_count": total_functions,
            "test_file_count": len(self.test_files),
            "test_files": self.test_files,
            "modules": [
                {
                    "rel_path": m.rel_path,
                    "line_count": m.line_count,
                    "classes": {k: len(v) for k, v in m.classes.items()},
                    "functions": len(m.functions),
                }
                for m in self.modules
            ],
        }


def _git(repo_dir: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-c", "safe.directory=*", "-C", str(repo_dir), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def copy_repo_snapshot(repo_dir: Path, dest_dir: Path) -> None:
    """Copy a repository snapshot cleanly without spawning git-upload-pack."""
    shutil.copytree(repo_dir, dest_dir, symlinks=True)


def profile_repository(repo_dir: str | Path) -> RepoProfile:
    """Analyze a local git repository using Python's AST module and git CLI."""
    root = Path(repo_dir).resolve()
    if not (root / ".git").exists():
        raise ValueError(f"Not a git repository: {root}")

    base_commit = _git(root, "rev-parse", "HEAD")
    if len(base_commit) != 40:
        raise ValueError(f"Expected 40-char commit hash, got: {base_commit!r}")

    status_out = _git(root, "status", "--porcelain")
    is_clean = status_out == ""

    try:
        tag_or_branch = _git(root, "describe", "--tags", "--exact-match", "HEAD")
    except subprocess.CalledProcessError:
        tag_or_branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD")

    src_root = root / "src" / "click"
    if not src_root.exists():
        src_root = root / "src" if (root / "src").exists() else root

    modules: list[ModuleProfile] = []
    public_symbols: set[str] = set()

    for py_file in sorted(src_root.rglob("*.py")):
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(py_file))
        classes: dict[str, list[str]] = {}
        functions: list[str] = []

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                methods = []
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        methods.append(item.name)
                        for arg in (*item.args.posonlyargs, *item.args.args, *item.args.kwonlyargs):
                            public_symbols.add(arg.arg)
                        for sub in ast.walk(item):
                            if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name) and sub.value.id == "self":
                                public_symbols.add(sub.attr)
                    elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                        public_symbols.add(item.target.id)
                classes[node.name] = methods
                public_symbols.add(node.name)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(node.name)
                if not node.name.startswith("_"):
                    public_symbols.add(node.name)

        modules.append(
            ModuleProfile(
                rel_path=py_file.relative_to(root).as_posix(),
                classes=classes,
                functions=functions,
                line_count=len(source.splitlines()),
            )
        )

    tests_root = root / "tests"
    test_files: list[str] = []
    if tests_root.exists():
        for test_file in sorted(tests_root.rglob("test_*.py")):
            test_files.append(test_file.relative_to(root).as_posix())

    return RepoProfile(
        repo_path=str(root),
        repo_name="pallets/click" if (root / "src" / "click").exists() else root.name,
        base_commit=base_commit,
        is_clean=is_clean,
        tag_or_branch=tag_or_branch,
        modules=modules,
        public_symbols=public_symbols,
        test_files=test_files,
    )
