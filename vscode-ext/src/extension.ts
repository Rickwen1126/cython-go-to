import * as vscode from "vscode";
import * as fs from "fs";
import * as path from "path";

interface SymbolInfo {
  type: string;
  file: string;
  line: number;
  c_header?: string;
  c_source?: string;
  c_line?: number;
}

interface HeaderMatch {
  file: string;
  line: number;
}

interface CythonIndex {
  version: string;
  project_root: string;
  c_source_root?: string;
  cimports: Record<string, string>;
  symbols: Record<string, SymbolInfo>;
  headers?: Record<string, HeaderMatch[]>;
}

let cachedIndex: CythonIndex | null = null;
let cachedIndexPath: string | null = null;

function loadIndex(workspaceRoot: string): CythonIndex | null {
  const indexPath = path.join(workspaceRoot, ".cython-index.json");

  // Return cached index if path matches
  if (cachedIndexPath === indexPath && cachedIndex) {
    return cachedIndex;
  }

  if (!fs.existsSync(indexPath)) {
    return null;
  }

  try {
    const content = fs.readFileSync(indexPath, "utf-8");
    cachedIndex = JSON.parse(content);
    cachedIndexPath = indexPath;
    return cachedIndex;
  } catch (e) {
    console.error("Failed to load cython index:", e);
    return null;
  }
}

function getWordAtCursor(
  document: vscode.TextDocument,
  position: vscode.Position
): string | null {
  // Get the word range at cursor position
  const wordRange = document.getWordRangeAtPosition(position, /[\w.]+/);
  if (!wordRange) {
    return null;
  }

  const word = document.getText(wordRange);

  // Handle lib.xxx patterns - extract the symbol name after lib.
  if (word.startsWith("lib.")) {
    return word.substring(4);
  }

  // Handle qualified names like av.frame.Frame - return last part
  const parts = word.split(".");
  return parts[parts.length - 1];
}

// Extract header path from line like: cdef extern from "libavformat/avformat.h"
function getHeaderPathFromLine(
  document: vscode.TextDocument,
  position: vscode.Position
): string | null {
  const line = document.lineAt(position.line).text;

  // Match: cdef extern from "header.h" or 'header.h'
  const match = line.match(/(?:cdef\s+extern\s+from|from)\s+["']([^"']+\.h)["']/);
  if (match) {
    return match[1];
  }

  // Also try to match just a quoted .h path (cursor might be on the path)
  const quotedMatch = line.match(/["']([^"']+\.h)["']/);
  if (quotedMatch) {
    // Check if cursor is within or near the quoted string
    const startIdx = line.indexOf(quotedMatch[0]);
    const endIdx = startIdx + quotedMatch[0].length;
    if (position.character >= startIdx && position.character <= endIdx) {
      return quotedMatch[1];
    }
  }

  return null;
}

interface JumpTarget {
  label: string;
  description: string;
  path: string;
  line: number;
}

async function goToDefinition(): Promise<void> {
  const editor = vscode.window.activeTextEditor;
  if (!editor) {
    return;
  }

  const workspaceFolder = vscode.workspace.getWorkspaceFolder(
    editor.document.uri
  );
  if (!workspaceFolder) {
    vscode.window.showInformationMessage("No workspace folder found");
    return;
  }

  const index = loadIndex(workspaceFolder.uri.fsPath);
  if (!index) {
    vscode.window.showInformationMessage(
      "No .cython-index.json found. Run the extractor first."
    );
    return;
  }

  // First, check if cursor is on a header path
  const headerPath = getHeaderPathFromLine(
    editor.document,
    editor.selection.active
  );
  if (headerPath && index.headers && index.c_source_root) {
    const matches = index.headers[headerPath] || [];

    // Also try partial matches
    const filename = headerPath.split("/").pop() || headerPath;
    const filenameMatches = index.headers[filename] || [];

    // Combine and deduplicate
    const allMatches = [...matches];
    for (const m of filenameMatches) {
      if (!allMatches.some((x) => x.file === m.file)) {
        allMatches.push(m);
      }
    }

    if (allMatches.length > 0) {
      const targets: JumpTarget[] = allMatches.map((m) => ({
        label: `$(file) ${m.file}`,
        description: "C header",
        path: path.join(index.c_source_root!, m.file),
        line: m.line,
      }));

      if (targets.length === 1) {
        const target = targets[0];
        const uri = vscode.Uri.file(target.path);
        const position = new vscode.Position(target.line - 1, 0);
        const selection = new vscode.Selection(position, position);
        await vscode.commands.executeCommand("vscode.open", uri, { selection });
        return;
      }

      const selected = await vscode.window.showQuickPick(targets, {
        placeHolder: `Jump to ${headerPath}`,
      });

      if (selected) {
        const uri = vscode.Uri.file(selected.path);
        const position = new vscode.Position(selected.line - 1, 0);
        const selection = new vscode.Selection(position, position);
        await vscode.commands.executeCommand("vscode.open", uri, { selection });
      }
      return;
    }
  }

  const word = getWordAtCursor(editor.document, editor.selection.active);
  if (!word) {
    vscode.window.showInformationMessage("No symbol under cursor");
    return;
  }

  // Look up the symbol
  const symbolInfo = index.symbols[word];
  if (symbolInfo) {
    const targets: JumpTarget[] = [];

    // Primary target: .pxd/.pyx file
    targets.push({
      label: `$(file-code) ${symbolInfo.file}`,
      description: `Line ${symbolInfo.line} (${symbolInfo.type})`,
      path: path.join(workspaceFolder.uri.fsPath, symbolInfo.file),
      line: symbolInfo.line,
    });

    // Secondary target: C source (if available)
    if (symbolInfo.c_source && symbolInfo.c_line && index.c_source_root) {
      targets.push({
        label: `$(file) ${symbolInfo.c_source}`,
        description: `Line ${symbolInfo.c_line} (C source)`,
        path: path.join(index.c_source_root, symbolInfo.c_source),
        line: symbolInfo.c_line,
      });
    }

    // If only one target, jump directly
    if (targets.length === 1) {
      const target = targets[0];
      const uri = vscode.Uri.file(target.path);
      const position = new vscode.Position(target.line - 1, 0);
      const selection = new vscode.Selection(position, position);
      await vscode.commands.executeCommand("vscode.open", uri, { selection });
      return;
    }

    // Multiple targets: show quick pick
    const selected = await vscode.window.showQuickPick(targets, {
      placeHolder: `Jump to ${word}`,
    });

    if (selected) {
      const uri = vscode.Uri.file(selected.path);
      const position = new vscode.Position(selected.line - 1, 0);
      const selection = new vscode.Selection(position, position);
      await vscode.commands.executeCommand("vscode.open", uri, { selection });
    }
    return;
  }

  // Also check cimports (for module-level jumps)
  const cimportPath = index.cimports[word];
  if (cimportPath) {
    const targetPath = path.join(workspaceFolder.uri.fsPath, cimportPath);
    const uri = vscode.Uri.file(targetPath);
    await vscode.commands.executeCommand("vscode.open", uri);
    return;
  }

  vscode.window.showInformationMessage(`Symbol not found: ${word}`);
}

// Direct jump to C source (skips quick pick)
async function goToCSource(): Promise<void> {
  const editor = vscode.window.activeTextEditor;
  if (!editor) {
    return;
  }

  const workspaceFolder = vscode.workspace.getWorkspaceFolder(
    editor.document.uri
  );
  if (!workspaceFolder) {
    vscode.window.showInformationMessage("No workspace folder found");
    return;
  }

  const index = loadIndex(workspaceFolder.uri.fsPath);
  if (!index) {
    vscode.window.showInformationMessage(
      "No .cython-index.json found. Run the extractor first."
    );
    return;
  }

  const word = getWordAtCursor(editor.document, editor.selection.active);
  if (!word) {
    vscode.window.showInformationMessage("No symbol under cursor");
    return;
  }

  const symbolInfo = index.symbols[word];
  if (
    symbolInfo &&
    symbolInfo.c_source &&
    symbolInfo.c_line &&
    index.c_source_root
  ) {
    const targetPath = path.join(index.c_source_root, symbolInfo.c_source);
    const uri = vscode.Uri.file(targetPath);
    const position = new vscode.Position(symbolInfo.c_line - 1, 0);
    const selection = new vscode.Selection(position, position);
    await vscode.commands.executeCommand("vscode.open", uri, { selection });
    return;
  }

  vscode.window.showInformationMessage(`No C source found for: ${word}`);
}

export function activate(context: vscode.ExtensionContext): void {
  console.log("cython-go-to extension activated");

  const goToDefDisposable = vscode.commands.registerCommand(
    "cython-go-to.goToDefinition",
    goToDefinition
  );

  const goToCDisposable = vscode.commands.registerCommand(
    "cython-go-to.goToCSource",
    goToCSource
  );

  context.subscriptions.push(goToDefDisposable, goToCDisposable);

  // Watch for index file changes to invalidate cache
  const watcher = vscode.workspace.createFileSystemWatcher(
    "**/.cython-index.json"
  );
  watcher.onDidChange(() => {
    cachedIndex = null;
    cachedIndexPath = null;
  });
  watcher.onDidCreate(() => {
    cachedIndex = null;
    cachedIndexPath = null;
  });
  watcher.onDidDelete(() => {
    cachedIndex = null;
    cachedIndexPath = null;
  });
  context.subscriptions.push(watcher);
}

export function deactivate(): void {
  cachedIndex = null;
  cachedIndexPath = null;
}
