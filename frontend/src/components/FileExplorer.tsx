import { useMemo, useState } from "react";
import {
  ChevronDown,
  ChevronRight,
  FileCode2,
  Folder,
  FolderOpen,
  Loader2,
  Search,
  Sparkles,
  X,
} from "lucide-react";
import { api } from "../api/client";
import type { FileContentResponse, FileTreeNode, FileTreePayload } from "../types/analysis";

interface FileExplorerProps {
  analysisId: string;
  fileTree: FileTreePayload;
}

function formatBytes(bytes?: number | null): string {
  if (bytes == null) return "";
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

function filterTree(nodes: FileTreeNode[], query: string): FileTreeNode[] {
  if (!query) return nodes;
  const q = query.toLowerCase();
  const result: FileTreeNode[] = [];
  for (const node of nodes) {
    if (node.type === "tree") {
      const children = filterTree(node.children || [], query);
      if (children.length > 0 || node.name.toLowerCase().includes(q)) {
        result.push({ ...node, children });
      }
    } else if (node.path.toLowerCase().includes(q)) {
      result.push(node);
    }
  }
  return result;
}

export function FileExplorer({ analysisId, fileTree }: FileExplorerProps) {
  const [search, setSearch] = useState("");
  const [selectedPath, setSelectedPath] = useState<string | null>(null);
  const [fileData, setFileData] = useState<FileContentResponse | null>(null);
  const [loadingFile, setLoadingFile] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);

  const visibleNodes = useMemo(
    () => filterTree(fileTree.nodes || [], search.trim()),
    [fileTree.nodes, search]
  );

  async function handleSelectFile(path: string) {
    setSelectedPath(path);
    setLoadingFile(true);
    setFileError(null);
    setFileData(null);
    try {
      const data = await api.getFileContent(analysisId, path);
      setFileData(data);
    } catch (err) {
      setFileError(err instanceof Error ? err.message : "Failed to load file preview.");
    } finally {
      setLoadingFile(false);
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
      {/* Tree Panel */}
      <div className="lg:col-span-5 rounded-2xl border border-slate-800 bg-slate-900/70 flex flex-col max-h-[640px]">
        <div className="p-4 border-b border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Repository Files</h3>
            <span className="text-xs text-slate-400">
              {fileTree.total_files} files &middot; {fileTree.analyzed_paths.length} analyzed
            </span>
          </div>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter files by name or path..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-8 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          {fileTree.truncated && (
            <p className="text-[11px] text-amber-300/90">
              Large repository: tree preview capped to keep browsing fast.
            </p>
          )}
        </div>

        <div className="flex-1 overflow-y-auto p-2.5 text-xs">
          {visibleNodes.length === 0 ? (
            <div className="py-10 text-center text-slate-500">No matching files.</div>
          ) : (
            visibleNodes.map((node) => (
              <TreeItem
                key={node.path}
                node={node}
                depth={0}
                selectedPath={selectedPath}
                forceOpen={Boolean(search.trim())}
                onSelectFile={handleSelectFile}
              />
            ))
          )}
        </div>
      </div>

      {/* Preview Panel */}
      <div className="lg:col-span-7 rounded-2xl border border-slate-800 bg-slate-900/70 flex flex-col max-h-[640px]">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800">
          <div className="flex items-center gap-2 min-w-0">
            <FileCode2 className="h-4 w-4 text-indigo-400 shrink-0" />
            <span className="text-xs font-mono text-slate-200 truncate">
              {selectedPath || "Select a file from the tree to preview source code"}
            </span>
          </div>
          {selectedPath && (
            <button
              type="button"
              onClick={() => {
                setSelectedPath(null);
                setFileData(null);
                setFileError(null);
              }}
              className="text-slate-400 hover:text-white p-1"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        <div className="flex-1 overflow-auto p-4">
          {loadingFile ? (
            <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-400">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-400" />
              Fetching file from GitHub...
            </div>
          ) : fileError ? (
            <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-200">
              {fileError}
            </div>
          ) : fileData ? (
            <div>
              <div className="mb-2 flex items-center justify-between text-[11px] text-slate-400">
                <span>Size: {formatBytes(fileData.size)}</span>
                {fileData.truncated && (
                  <span className="text-amber-300">Preview truncated at 120 KB</span>
                )}
              </div>
              <pre className="rounded-xl border border-slate-800 bg-slate-950 p-4 text-xs font-mono text-slate-200 overflow-x-auto leading-relaxed">
                <code>{fileData.content}</code>
              </pre>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center py-20 text-center text-slate-500">
              <FileCode2 className="h-8 w-8 mb-2 opacity-50" />
              <p className="text-sm text-slate-400">Click any file in the explorer to inspect it</p>
              <p className="text-xs mt-1">
                Files marked with an <span className="text-indigo-400">AI</span> badge were sampled
                by the agents &amp; static analyzers.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function TreeItem({
  node,
  depth,
  selectedPath,
  forceOpen,
  onSelectFile,
}: {
  node: FileTreeNode;
  depth: number;
  selectedPath: string | null;
  forceOpen: boolean;
  onSelectFile: (path: string) => void;
}) {
  const [open, setOpen] = useState(depth < 1);
  const isOpen = forceOpen || open;

  if (node.type === "tree") {
    return (
      <div>
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          style={{ paddingLeft: `${depth * 14 + 8}px` }}
          className="flex w-full items-center gap-1.5 rounded-md py-1 pr-2 text-left text-slate-300 hover:bg-slate-800/70 transition"
        >
          {isOpen ? (
            <ChevronDown className="h-3.5 w-3.5 text-slate-500 shrink-0" />
          ) : (
            <ChevronRight className="h-3.5 w-3.5 text-slate-500 shrink-0" />
          )}
          {isOpen ? (
            <FolderOpen className="h-3.5 w-3.5 text-amber-400/90 shrink-0" />
          ) : (
            <Folder className="h-3.5 w-3.5 text-amber-400/80 shrink-0" />
          )}
          <span className="truncate font-medium">{node.name}</span>
        </button>
        {isOpen &&
          node.children.map((child) => (
            <TreeItem
              key={child.path}
              node={child}
              depth={depth + 1}
              selectedPath={selectedPath}
              forceOpen={forceOpen}
              onSelectFile={onSelectFile}
            />
          ))}
      </div>
    );
  }

  const isSelected = selectedPath === node.path;
  return (
    <button
      type="button"
      onClick={() => onSelectFile(node.path)}
      style={{ paddingLeft: `${depth * 14 + 24}px` }}
      className={`flex w-full items-center justify-between gap-2 rounded-md py-1 pr-2 text-left transition ${
        isSelected
          ? "bg-indigo-600/25 text-indigo-200"
          : "text-slate-300 hover:bg-slate-800/70"
      }`}
    >
      <span className="flex items-center gap-1.5 min-w-0">
        <FileCode2 className="h-3.5 w-3.5 text-slate-500 shrink-0" />
        <span className="truncate">{node.name}</span>
      </span>
      <span className="flex items-center gap-1.5 shrink-0">
        {node.analyzed && (
          <span
            title="Sampled for AI / static analysis"
            className="inline-flex items-center gap-0.5 rounded bg-indigo-500/20 px-1.5 py-0.5 text-[10px] font-medium text-indigo-300"
          >
            <Sparkles className="h-2.5 w-2.5" />
            AI
          </span>
        )}
        <span className="text-[10px] text-slate-500">{formatBytes(node.size)}</span>
      </span>
    </button>
  );
}
