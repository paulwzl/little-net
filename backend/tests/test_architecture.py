import ast
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
HTTP_PACKAGES = {"fastapi", "starlette"}


def imported_packages(source: str) -> set[str]:
    packages: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            packages.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            packages.add(node.module.split(".")[0])
    return packages


def test_services_do_not_handle_http() -> None:
    violations = [
        path.relative_to(APP_DIR).as_posix()
        for path in (APP_DIR / "services").rglob("*.py")
        if imported_packages(path.read_text(encoding="utf-8")) & HTTP_PACKAGES
    ]

    assert violations == []
