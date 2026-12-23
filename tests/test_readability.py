"""用 Python AST 自动检查自编代码的模块说明、函数长度和文档字符串。由 pytest 调用。"""
import ast
from app.config import ROOT


def test_teaching_style():
    """装饰器之外的函数定义、中文说明、空行及正文总计不超过 30 行。"""
    issues = []
    for directory in ("app", "scripts", "tests", "examples"):
        for path in (ROOT / directory).rglob("*.py"):
            module = ast.parse(path.read_text(encoding="utf8"))
            if not ast.get_docstring(module):
                issues.append(path.name)
            for node in ast.walk(module):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    if not ast.get_docstring(node):
                        issues.append(f"{path.name}:{node.name} 缺少说明")
                    if not isinstance(node, ast.ClassDef) and node.end_lineno - node.lineno >= 30:
                        issues.append(f"{path.name}:{node.name} 超过 30 行")
    assert not issues, issues
