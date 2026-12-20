import asyncio
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any, Optional
from urllib.parse import quote, urlparse

import httpx

from app.config import Settings, get_settings
from app.schemas.reports import FileTreeNode, FileTreePayload, LanguageStat, RepoMetadata


class GitHubServiceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


IGNORED_DIRS = {
    ".git",
    ".github/workflows",  # keep small workflows? actually allow workflows, skip caches
    "node_modules",
    "venv",
    ".venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    ".next",
    ".nuxt",
    "out",
    "coverage",
    "vendor",
    "target",
    ".idea",
    ".vscode",
    "Pods",
}
IGNORED_DIRS.discard(".github/workflows")

IGNORED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".bmp",
    ".pdf", ".zip", ".tar", ".gz", ".rar", ".7z", ".exe", ".dll", ".so",
    ".dylib", ".bin", ".pyc", ".pyo", ".class", ".jar", ".war", ".wasm",
    ".mp3", ".mp4", ".mov", ".avi", ".wav", ".ttf", ".otf", ".woff", ".woff2",
    ".eot", ".db", ".sqlite", ".sqlite3", ".lock", ".min.js", ".min.css", ".map",
}

IGNORED_FILENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "pipfile.lock",
    "cargo.lock",
    "composer.lock",
    ".ds_store",
    "thumbs.db",
}

MANIFEST_FILENAMES = {
    "pyproject.toml",
    "requirements.txt",
    "setup.py",
    "setup.cfg",
    "pipfile",
    "package.json",
    "tsconfig.json",
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "makefile",
    "cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "vercel.json",
    "render.yaml",
    "procfile",
    ".env.example",
}

CODE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".kt",
    ".rb", ".php", ".cs", ".cpp", ".c", ".h", ".swift", ".sql", ".sh",
    ".yaml", ".yml", ".toml", ".json",
}

ENTRYPOINT_NAMES = {
    "main.py", "app.py", "server.py", "manage.py", "wsgi.py", "asgi.py", "cli.py",
    "index.ts", "index.tsx", "index.js", "app.tsx", "app.jsx", "server.ts", "server.js",
    "main.go", "main.rs", "program.cs",
}

REPO_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def parse_github_url(raw_url: str) -> tuple[str, str, str]:
    """Parse a GitHub repo URL or 'owner/repo' string into (owner, repo, canonical_url)."""
    cleaned = raw_url.strip()
    if not cleaned:
        raise GitHubServiceError("Repository URL cannot be empty.", 422)

    if cleaned.startswith("git@github.com:"):
        cleaned = "https://github.com/" + cleaned.split("git@github.com:", 1)[1]
    elif not cleaned.startswith(("http://", "https://")):
        if cleaned.startswith("github.com/"):
            cleaned = "https://" + cleaned
        elif cleaned.count("/") == 1 and " " not in cleaned:
            cleaned = f"https://github.com/{cleaned}"
        else:
            raise GitHubServiceError(
                "Please enter a valid GitHub repository URL (e.g. https://github.com/owner/repo).",
                422,
            )

    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").lower()
    if host not in ("github.com", "www.github.com"):
        raise GitHubServiceError(
            "Only public github.com repository URLs are supported.", 422
        )

    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) < 2:
        raise GitHubServiceError(
            "URL must include both repository owner and name (e.g. https://github.com/owner/repo).",
            422,
        )

    owner = parts[0]
    repo = parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]

    if not owner or not repo or not REPO_SEGMENT_RE.match(owner) or not REPO_SEGMENT_RE.match(repo):
        raise GitHubServiceError("Invalid GitHub repository owner or name.", 422)

    canonical_url = f"https://github.com/{owner}/{repo}"
    return owner, repo, canonical_url


@dataclass
class RepositoryBundle:
    metadata: RepoMetadata
    file_tree: FileTreePayload
    readme_path: Optional[str] = None
    readme_content: Optional[str] = None
    sampled_files: dict[str, str] = field(default_factory=dict)
    python_files: dict[str, str] = field(default_factory=dict)
    all_file_paths: list[str] = field(default_factory=list)


class GitHubService:
    API_BASE = "https://api.github.com"
    RAW_BASE = "https://raw.githubusercontent.com"

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()

    def _api_headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "RepoMind-AI/1.0",
        }
        if self.settings.github_token:
            headers["Authorization"] = f"Bearer {self.settings.github_token}"
        return headers

    def _raw_headers(self) -> dict[str, str]:
        headers = {"User-Agent": "RepoMind-AI/1.0"}
        if self.settings.github_token:
            headers["Authorization"] = f"Bearer {self.settings.github_token}"
        return headers

    async def _api_get(self, client: httpx.AsyncClient, path: str) -> Any:
        url = f"{self.API_BASE}{path}"
        resp = await client.get(url, headers=self._api_headers())

        if resp.status_code == 404:
            raise GitHubServiceError(
                "Repository or resource not found. Make sure the repository exists and is public.",
                404,
            )
        if resp.status_code == 401:
            raise GitHubServiceError(
                "GitHub authentication failed. Check your GITHUB_TOKEN configuration.",
                401,
            )
        if resp.status_code == 403:
            remaining = resp.headers.get("x-ratelimit-remaining")
            if remaining == "0":
                raise GitHubServiceError(
                    "GitHub API rate limit exceeded. Add a GITHUB_TOKEN to backend/.env for 5,000 requests/hour.",
                    429,
                )
            raise GitHubServiceError(
                "Access forbidden by GitHub API. Ensure the repository is public.",
                403,
            )
        if resp.status_code >= 400:
            raise GitHubServiceError(
                f"GitHub API error ({resp.status_code}): {resp.text[:200]}",
                resp.status_code,
            )
        return resp.json()

    async def _fetch_raw_text(
        self,
        client: httpx.AsyncClient,
        owner: str,
        repo: str,
        branch: str,
        file_path: str,
        max_bytes: int,
    ) -> Optional[tuple[str, int, bool]]:
        encoded_path = "/".join(quote(part, safe="") for part in file_path.split("/"))
        encoded_branch = quote(branch, safe="")
        url = f"{self.RAW_BASE}/{owner}/{repo}/{encoded_branch}/{encoded_path}"
        try:
            resp = await client.get(url, headers=self._raw_headers())
            if resp.status_code != 200:
                return None
            raw_bytes = resp.content
            total_size = len(raw_bytes)
            # Skip binary files containing null bytes
            if b"\x00" in raw_bytes[:2048]:
                return None
            truncated = total_size > max_bytes
            sliced = raw_bytes[:max_bytes]
            text = sliced.decode("utf-8", errors="replace")
            return text, total_size, truncated
        except httpx.HTTPError:
            return None

    async def fetch_single_file(
        self, owner: str, repo: str, branch: str, path: str
    ) -> tuple[str, int, bool]:
        normalized = path.strip().lstrip("/")
        if not normalized or ".." in PurePosixPath(normalized).parts:
            raise GitHubServiceError("Invalid file path.", 400)

        async with httpx.AsyncClient(
            timeout=self.settings.github_timeout_seconds, follow_redirects=True
        ) as client:
            result = await self._fetch_raw_text(
                client, owner, repo, branch, normalized, max_bytes=120_000
            )
            if result is None:
                raise GitHubServiceError(
                    "Unable to preview file (it may be binary or unavailable).", 404
                )
            return result

    async def fetch_repository_bundle(self, owner: str, repo: str) -> RepositoryBundle:
        async with httpx.AsyncClient(
            timeout=self.settings.github_timeout_seconds, follow_redirects=True
        ) as client:
            repo_data, languages_data = await asyncio.gather(
                self._api_get(client, f"/repos/{owner}/{repo}"),
                self._api_get(client, f"/repos/{owner}/{repo}/languages"),
            )

            default_branch = repo_data.get("default_branch") or "main"
            languages = self._build_language_stats(languages_data)
            license_info = repo_data.get("license") or {}

            metadata = RepoMetadata(
                full_name=repo_data.get("full_name", f"{owner}/{repo}"),
                owner=owner,
                name=repo_data.get("name", repo),
                html_url=repo_data.get("html_url", f"https://github.com/{owner}/{repo}"),
                description=repo_data.get("description"),
                default_branch=default_branch,
                primary_language=repo_data.get("language"),
                stars=repo_data.get("stargazers_count", 0),
                forks=repo_data.get("forks_count", 0),
                watchers=repo_data.get("subscribers_count", repo_data.get("watchers_count", 0)),
                open_issues=repo_data.get("open_issues_count", 0),
                size_kb=repo_data.get("size", 0),
                license=license_info.get("spdx_id") or license_info.get("name"),
                homepage=repo_data.get("homepage") or None,
                topics=repo_data.get("topics") or [],
                created_at=repo_data.get("created_at"),
                updated_at=repo_data.get("updated_at"),
                languages=languages,
            )

            tree_data = await self._api_get(
                client, f"/repos/{owner}/{repo}/git/trees/{quote(default_branch, safe='')}?recursive=1"
            )
            raw_tree = tree_data.get("tree") or []
            tree_truncated = bool(tree_data.get("truncated", False))

            filtered_entries = [
                entry for entry in raw_tree if not self._should_ignore_path(entry.get("path", ""))
            ]

            blob_entries = [e for e in filtered_entries if e.get("type") == "blob"]
            all_file_paths = [e["path"] for e in blob_entries if e.get("path")]

            readme_path = self._find_readme_path(all_file_paths)
            sampled_paths = self._select_high_signal_files(
                blob_entries, max_files=self.settings.max_sampled_files
            )
            python_paths = self._select_python_files(
                blob_entries, max_files=self.settings.max_python_static_files
            )

            paths_to_download = list(dict.fromkeys(
                ([readme_path] if readme_path else []) + sampled_paths + python_paths
            ))

            semaphore = asyncio.Semaphore(8)

            async def _download(p: str) -> tuple[str, Optional[str]]:
                async with semaphore:
                    res = await self._fetch_raw_text(
                        client,
                        owner,
                        repo,
                        default_branch,
                        p,
                        max_bytes=self.settings.max_file_size_bytes,
                    )
                    return p, (res[0] if res else None)

            downloaded_pairs = await asyncio.gather(*(_download(p) for p in paths_to_download))
            downloaded_map = {p: content for p, content in downloaded_pairs if content is not None}

            readme_content = downloaded_map.get(readme_path) if readme_path else None
            sampled_files = {p: downloaded_map[p] for p in sampled_paths if p in downloaded_map}
            python_files = {p: downloaded_map[p] for p in python_paths if p in downloaded_map}

            analyzed_set = set(sampled_files.keys()) | set(python_files.keys())
            if readme_path and readme_path in downloaded_map:
                analyzed_set.add(readme_path)

            file_tree = self._build_file_tree(
                filtered_entries,
                analyzed_paths=analyzed_set,
                github_truncated=tree_truncated,
                max_nodes=self.settings.max_tree_nodes,
            )

            return RepositoryBundle(
                metadata=metadata,
                file_tree=file_tree,
                readme_path=readme_path,
                readme_content=readme_content,
                sampled_files=sampled_files,
                python_files=python_files,
                all_file_paths=all_file_paths,
            )

    @staticmethod
    def _build_language_stats(languages_data: dict[str, int]) -> list[LanguageStat]:
        if not languages_data:
            return []
        total_bytes = sum(languages_data.values())
        if total_bytes <= 0:
            return []
        stats = [
            LanguageStat(
                name=lang,
                bytes=byte_count,
                percentage=round((byte_count / total_bytes) * 100, 1),
            )
            for lang, byte_count in sorted(
                languages_data.items(), key=lambda item: item[1], reverse=True
            )
        ]
        return stats

    @staticmethod
    def _should_ignore_path(path: str) -> bool:
        if not path:
            return True
        parts = PurePosixPath(path).parts
        for part in parts[:-1]:
            if part in IGNORED_DIRS:
                return True
        name_lower = parts[-1].lower()
        if name_lower in IGNORED_DIRS or name_lower in IGNORED_FILENAMES:
            return True
        return False

    @staticmethod
    def _find_readme_path(file_paths: list[str]) -> Optional[str]:
        candidates = []
        for p in file_paths:
            lower = p.lower()
            name = PurePosixPath(lower).name
            if name.startswith("readme"):
                depth = len(PurePosixPath(p).parts)
                candidates.append((depth, 0 if name == "readme.md" else 1, p))
        if not candidates:
            return None
        candidates.sort()
        return candidates[0][2]

    def _select_high_signal_files(
        self, blob_entries: list[dict[str, Any]], max_files: int
    ) -> list[str]:
        scored: list[tuple[int, int, str]] = []
        for entry in blob_entries:
            path = entry.get("path", "")
            size = entry.get("size") or 0
            if not path or size == 0 or size > self.settings.max_file_size_bytes * 2:
                continue

            p = PurePosixPath(path)
            name_lower = p.name.lower()
            suffix = p.suffix.lower()

            if name_lower.startswith("readme"):
                continue
            if suffix in IGNORED_EXTENSIONS or any(name_lower.endswith(ext) for ext in (".min.js", ".min.css")):
                continue

            depth = len(p.parts)
            score = 0

            if name_lower in MANIFEST_FILENAMES:
                score += 100 - depth * 5
            elif name_lower in ENTRYPOINT_NAMES:
                score += 90 - depth * 4
            elif suffix in CODE_EXTENSIONS:
                score += 55 - depth * 4
                lower_path = path.lower()
                if any(k in lower_path for k in ("route", "api", "service", "model", "auth", "core", "agent", "config", "controller", "schema")):
                    score += 15
                if any(k in lower_path for k in ("test", "spec", "mock", "fixture", "migration", "example")):
                    score -= 25
            else:
                continue

            scored.append((score, size, path))

        scored.sort(key=lambda item: (-item[0], item[1]))
        return [path for _, _, path in scored[:max_files]]

    def _select_python_files(
        self, blob_entries: list[dict[str, Any]], max_files: int
    ) -> list[str]:
        candidates: list[tuple[int, int, str]] = []
        for entry in blob_entries:
            path = entry.get("path", "")
            size = entry.get("size") or 0
            if not path.endswith(".py") or size == 0 or size > self.settings.max_file_size_bytes * 2:
                continue
            lower = path.lower()
            depth = len(PurePosixPath(path).parts)
            priority = 50 - depth * 4
            name = PurePosixPath(lower).name
            if name in ENTRYPOINT_NAMES:
                priority += 30
            if any(k in lower for k in ("route", "api", "service", "model", "auth", "core", "config", "db")):
                priority += 15
            if any(k in lower for k in ("test_", "_test.py", "tests/", "migrations/", "setup.py")):
                priority -= 25
            candidates.append((priority, size, path))

        candidates.sort(key=lambda item: (-item[0], item[1]))
        return [path for _, _, path in candidates[:max_files]]

    @staticmethod
    def _build_file_tree(
        entries: list[dict[str, Any]],
        analyzed_paths: set[str],
        github_truncated: bool,
        max_nodes: int,
    ) -> FileTreePayload:
        truncated = github_truncated or len(entries) > max_nodes
        sliced = entries[:max_nodes]

        root_children: dict[str, FileTreeNode] = {}
        node_lookup: dict[str, FileTreeNode] = {}
        total_files = 0
        total_dirs = 0

        # Ensure parent folders exist even if entries arrive in any order
        def ensure_dir(dir_path: str) -> FileTreeNode:
            nonlocal total_dirs
            if dir_path in node_lookup:
                return node_lookup[dir_path]
            p = PurePosixPath(dir_path)
            node = FileTreeNode(name=p.name, path=dir_path, type="tree")
            node_lookup[dir_path] = node
            total_dirs += 1
            if str(p.parent) == ".":
                root_children[dir_path] = node
            else:
                parent_node = ensure_dir(str(p.parent))
                parent_node.children.append(node)
            return node

        for entry in sliced:
            path = entry.get("path", "")
            entry_type = entry.get("type", "blob")
            if not path:
                continue
            if entry_type == "tree":
                ensure_dir(path)
            elif entry_type == "blob":
                p = PurePosixPath(path)
                blob_node = FileTreeNode(
                    name=p.name,
                    path=path,
                    type="blob",
                    size=entry.get("size"),
                    analyzed=path in analyzed_paths,
                )
                total_files += 1
                if str(p.parent) == ".":
                    root_children[path] = blob_node
                else:
                    parent_node = ensure_dir(str(p.parent))
                    parent_node.children.append(blob_node)

        def sort_nodes(nodes: list[FileTreeNode]) -> list[FileTreeNode]:
            nodes.sort(key=lambda n: (0 if n.type == "tree" else 1, n.name.lower()))
            for n in nodes:
                if n.children:
                    sort_nodes(n.children)
            return nodes

        sorted_roots = sort_nodes(list(root_children.values()))
        return FileTreePayload(
            truncated=truncated,
            total_files=total_files,
            total_directories=total_dirs,
            analyzed_paths=sorted(analyzed_paths),
            nodes=sorted_roots,
        )
