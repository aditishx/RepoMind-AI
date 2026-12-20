import json
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Optional

from app.config import Settings, get_settings
from app.schemas.reports import (
    BanditIssue,
    BanditSummary,
    PylintIssue,
    PylintSummary,
    StaticAnalysisReport,
)


class StaticAnalysisService:
    """Runs Pylint and Bandit safely on sampled Python files inside an isolated temp directory."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()

    def analyze_python_files(self, python_files: dict[str, str]) -> StaticAnalysisReport:
        if not python_files:
            return StaticAnalysisReport(
                applicable=False,
                message=(
                    "No Python files were found in the sampled repository files. "
                    "Pylint and Bandit apply to Python codebases; AI Code Review still analyzes this repository."
                ),
            )

        analyzed_paths = sorted(python_files.keys())

        with tempfile.TemporaryDirectory(prefix="repomind_sa_") as tmp_dir:
            root = Path(tmp_dir).resolve()
            written_files: list[Path] = []
            total_lines = 0

            for rel_path, content in python_files.items():
                parts = PurePosixPath(rel_path).parts
                if not parts or ".." in parts or rel_path.startswith("/"):
                    continue
                target = (root.joinpath(*parts)).resolve()
                if root not in target.parents:
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8", errors="replace")
                written_files.append(target)
                total_lines += max(1, content.count("\n") + 1)

            if not written_files:
                return StaticAnalysisReport(
                    applicable=False,
                    message="No valid Python files available for static analysis.",
                )

            pylint_summary = self._run_pylint(root, written_files, total_lines)
            bandit_summary = self._run_bandit(root, written_files)

            return StaticAnalysisReport(
                applicable=True,
                message=f"Static analysis completed on {len(written_files)} Python file(s).",
                analyzed_files=analyzed_paths,
                pylint=pylint_summary,
                bandit=bandit_summary,
            )

    def _to_rel_posix(self, root: Path, raw_path: str) -> str:
        try:
            resolved = Path(raw_path).resolve()
            return resolved.relative_to(root).as_posix()
        except Exception:
            return raw_path.replace("\\", "/")

    def _run_pylint(
        self, root: Path, files: list[Path], total_lines: int
    ) -> PylintSummary:
        cmd = [
            sys.executable,
            "-m",
            "pylint",
            "--output-format=json",
            "--persistent=n",
            "--disable=import-error,no-name-in-module,missing-module-docstring,missing-class-docstring,missing-function-docstring,too-few-public-methods",
            *[str(f) for f in files],
        ]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=self.settings.static_analysis_timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return PylintSummary(ran=False, error="Pylint timed out on sampled files.")
        except Exception as exc:
            return PylintSummary(ran=False, error=f"Pylint execution failed: {exc}")

        stdout = (proc.stdout or "").strip()
        if not stdout:
            if proc.returncode == 0:
                return PylintSummary(ran=True, score=10.0, issue_count=0, issues=[])
            err = (proc.stderr or "").strip()[:300]
            return PylintSummary(ran=False, error=err or "Pylint produced no output.")

        try:
            raw_issues = json.loads(stdout)
        except json.JSONDecodeError:
            return PylintSummary(ran=False, error="Unable to parse Pylint JSON output.")

        issues: list[PylintIssue] = []
        penalty = 0.0
        weights = {"fatal": 5.0, "error": 3.0, "warning": 1.0, "refactor": 0.4, "convention": 0.2}

        for item in raw_issues:
            issue_type = str(item.get("type", "warning")).lower()
            penalty += weights.get(issue_type, 0.5)
            issues.append(
                PylintIssue(
                    type=issue_type,
                    symbol=str(item.get("symbol", "")),
                    message_id=str(item.get("message-id", "")),
                    path=self._to_rel_posix(root, str(item.get("path", ""))),
                    line=int(item.get("line", 0) or 0),
                    column=int(item.get("column", 0) or 0),
                    message=str(item.get("message", "")),
                )
            )

        # Normalized 0.0 - 10.0 score scaled by analyzed code volume
        effective_units = max(total_lines / 15.0, 5.0)
        score = max(0.0, min(10.0, round(10.0 - (penalty / effective_units) * 2.5, 2)))

        return PylintSummary(
            ran=True,
            score=score,
            issue_count=len(issues),
            issues=issues[:60],
        )

    def _run_bandit(self, root: Path, files: list[Path]) -> BanditSummary:
        cmd = [
            sys.executable,
            "-m",
            "bandit",
            "-f",
            "json",
            "-q",
            *[str(f) for f in files],
        ]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=self.settings.static_analysis_timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return BanditSummary(ran=False, error="Bandit timed out on sampled files.")
        except Exception as exc:
            return BanditSummary(ran=False, error=f"Bandit execution failed: {exc}")

        stdout = (proc.stdout or "").strip()
        if not stdout:
            if proc.returncode == 0:
                return BanditSummary(ran=True, issue_count=0, issues=[])
            err = (proc.stderr or "").strip()[:300]
            return BanditSummary(ran=False, error=err or "Bandit produced no output.")

        try:
            payload = json.loads(stdout)
        except json.JSONDecodeError:
            return BanditSummary(ran=False, error="Unable to parse Bandit JSON output.")

        raw_results = payload.get("results") or []
        issues: list[BanditIssue] = []
        high = medium = low = 0

        for item in raw_results:
            sev = str(item.get("issue_severity", "LOW")).upper()
            if sev == "HIGH":
                high += 1
            elif sev == "MEDIUM":
                medium += 1
            else:
                low += 1

            issues.append(
                BanditIssue(
                    test_id=str(item.get("test_id", "")),
                    test_name=str(item.get("test_name", "")),
                    severity=sev,
                    confidence=str(item.get("issue_confidence", "MEDIUM")).upper(),
                    path=self._to_rel_posix(root, str(item.get("filename", ""))),
                    line=int(item.get("line_number", 0) or 0),
                    issue_text=str(item.get("issue_text", "")),
                    more_info=item.get("more_info"),
                )
            )

        return BanditSummary(
            ran=True,
            high=high,
            medium=medium,
            low=low,
            issue_count=len(issues),
            issues=issues[:50],
        )
