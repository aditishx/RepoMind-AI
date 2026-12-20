"""Backend verification suite covering URL parsing, Pylint/Bandit static analysis, exports, and FastAPI routes."""

import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Point tests at an isolated temporary sqlite DB inside backend/
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_repomind.db"

import httpx  # noqa: E402

from app.database import SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.analysis import Analysis  # noqa: E402
from app.schemas.reports import (  # noqa: E402
    ArchitectureReport,
    CodeReviewReport,
    DocumentationReport,
)
from app.services.export_service import build_json_export, build_pdf_export  # noqa: E402
from app.services.github_service import GitHubServiceError, parse_github_url  # noqa: E402
from app.services.static_analysis import StaticAnalysisService  # noqa: E402
from google.genai import _transformers as genai_transformers  # noqa: E402


def test_gemini_response_schemas() -> None:
    dummy_client = type("DummyClient", (), {"vertexai": False})()
    for model in (ArchitectureReport, CodeReviewReport, DocumentationReport):
        schema = genai_transformers.t_schema(dummy_client, model)
        assert schema is not None


def test_url_parsing() -> None:
    assert parse_github_url("https://github.com/tiangolo/fastapi") == (
        "tiangolo",
        "fastapi",
        "https://github.com/tiangolo/fastapi",
    )
    assert parse_github_url("pallets/flask") == (
        "pallets",
        "flask",
        "https://github.com/pallets/flask",
    )
    assert parse_github_url("https://github.com/owner/repo.git/") == (
        "owner",
        "repo",
        "https://github.com/owner/repo",
    )
    try:
        parse_github_url("https://gitlab.com/owner/repo")
        raise AssertionError("Expected GitHubServiceError for non-github URL")
    except GitHubServiceError as exc:
        assert exc.status_code == 422


def test_static_analysis_pylint_and_bandit() -> None:
    svc = StaticAnalysisService()

    # Non-Python repo check
    empty_res = svc.analyze_python_files({})
    assert empty_res.applicable is False

    # Sample Python file with deliberate Pylint + Bandit triggers
    sample = {
        "app/sample.py": (
            "import os\n"
            "import subprocess\n\n"
            "PASSWORD = 'super_secret_password_123'\n\n"
            "def run_cmd(user_input):\n"
            "    unused_var = 42\n"
            "    return subprocess.Popen(user_input, shell=True)\n"
        )
    }
    res = svc.analyze_python_files(sample)
    assert res.applicable is True
    assert res.pylint.ran is True, f"Pylint failed: {res.pylint.error}"
    assert res.pylint.score is not None and 0.0 <= res.pylint.score <= 10.0
    assert res.pylint.issue_count > 0
    assert all(i.path == "app/sample.py" for i in res.pylint.issues)

    assert res.bandit.ran is True, f"Bandit failed: {res.bandit.error}"
    assert res.bandit.issue_count > 0
    assert res.bandit.high >= 1
    assert all(i.path == "app/sample.py" for i in res.bandit.issues)


def test_api_and_exports() -> None:
    init_db()
    db = SessionLocal()
    try:
        seed = Analysis(
            repo_url="https://github.com/demo/repo",
            owner="demo",
            repo_name="repo",
            repo_full_name="demo/repo",
            default_branch="main",
            status="completed",
            current_step="Completed",
            overall_score=84,
            metadata_json={
                "full_name": "demo/repo",
                "owner": "demo",
                "name": "repo",
                "html_url": "https://github.com/demo/repo",
                "description": "Demo repo with <xml> & special chars",
                "default_branch": "main",
                "primary_language": "Python",
                "stars": 120,
                "forks": 15,
                "watchers": 10,
                "open_issues": 3,
                "size_kb": 200,
                "license": "MIT",
                "topics": ["python", "ai"],
                "languages": [{"name": "Python", "bytes": 10000, "percentage": 100.0}],
            },
            file_tree_json={
                "truncated": False,
                "total_files": 2,
                "total_directories": 1,
                "analyzed_paths": ["app/main.py"],
                "nodes": [],
            },
            static_analysis_json={
                "applicable": True,
                "message": "Done",
                "analyzed_files": ["app/main.py"],
                "pylint": {"ran": True, "score": 8.5, "issue_count": 1, "issues": []},
                "bandit": {"ran": True, "high": 0, "medium": 1, "low": 0, "issue_count": 1, "issues": []},
            },
            architecture_report_json={
                "score": 85,
                "summary": "Clean layered FastAPI architecture.",
                "architecture_style": "Layered REST API",
                "tech_stack": ["FastAPI", "SQLAlchemy"],
                "entry_points": ["app/main.py"],
                "modules": [{"path": "app/services", "responsibility": "Business logic"}],
                "data_flow": "HTTP -> Router -> Service -> DB",
                "strengths": ["Clear separation"],
                "improvements": ["Add caching"],
                "mermaid_diagram": 'flowchart TD\n  A["API"] --> B["DB"]',
            },
            code_review_report_json={
                "quality_score": 82,
                "security_score": 86,
                "summary": "Solid code with minor improvements.",
                "strengths": ["Typed models"],
                "quality_issues": [],
                "security_issues": [],
                "refactoring_priorities": ["Add unit tests"],
            },
            documentation_report_json={
                "score": 83,
                "has_readme": True,
                "summary": "Good README, missing env var docs.",
                "strengths": ["Clear quickstart"],
                "gaps": ["Missing .env table"],
                "improved_readme_markdown": "# demo/repo\n\nImproved README content.",
            },
            consolidated_report_json={
                "overall_score": 84,
                "grade": "B",
                "executive_summary": "Healthy Python repository.",
                "category_scores": {
                    "architecture": 85,
                    "code_quality": 82,
                    "security": 86,
                    "documentation": 83,
                },
                "top_risks": ["Missing rate limit"],
                "key_strengths": ["Clean layering"],
                "action_plan": [
                    {"priority": "P2", "category": "Documentation", "task": "Add .env docs", "impact": "Medium"}
                ],
            },
            completed_at=datetime.now(timezone.utc),
        )
        db.add(seed)
        db.commit()
        db.refresh(seed)
        seed_id = seed.id

        # Direct export unit checks
        print("   - build_json_export...", flush=True)
        json_bytes = build_json_export(seed)
        parsed = json.loads(json_bytes.decode("utf-8"))
        assert parsed["repo_full_name"] == "demo/repo"

        print("   - build_pdf_export...", flush=True)
        pdf_bytes = build_pdf_export(seed)
        assert pdf_bytes.startswith(b"%PDF-")
        assert len(pdf_bytes) > 1500
    finally:
        db.close()

    async def _call_routes() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            r_health = await client.get("/api/health")
            assert r_health.status_code == 200
            assert r_health.json()["database"] == "connected"

            r_list = await client.get("/api/analyses")
            assert r_list.status_code == 200
            assert r_list.json()["total"] >= 1

            r_detail = await client.get(f"/api/analyses/{seed_id}")
            assert r_detail.status_code == 200
            assert r_detail.json()["overall_score"] == 84

            r_json = await client.get(f"/api/analyses/{seed_id}/export/json")
            assert r_json.status_code == 200
            assert r_json.headers["content-type"].startswith("application/json")

            r_pdf = await client.get(f"/api/analyses/{seed_id}/export/pdf")
            assert r_pdf.status_code == 200
            assert r_pdf.headers["content-type"].startswith("application/pdf")
            assert r_pdf.content.startswith(b"%PDF-")

            r_del = await client.delete(f"/api/analyses/{seed_id}")
            assert r_del.status_code == 204

            r_missing = await client.get(f"/api/analyses/{seed_id}")
            assert r_missing.status_code == 404

    asyncio.run(_call_routes())

    engine.dispose()
    test_db = Path("test_repomind.db")
    if test_db.exists():
        test_db.unlink()


if __name__ == "__main__":
    print("1. Testing URL parsing...", flush=True)
    test_url_parsing()
    print("2. Testing Gemini response schemas...", flush=True)
    test_gemini_response_schemas()
    print("3. Testing Pylint & Bandit static analysis...", flush=True)
    test_static_analysis_pylint_and_bandit()
    print("4. Testing FastAPI routes & JSON/PDF exports...", flush=True)
    test_api_and_exports()
    print("ALL BACKEND CHECKS PASSED!", flush=True)
