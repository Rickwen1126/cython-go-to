import * as vscode from "vscode";
import * as fs from "fs";
import * as path from "path";

interface SymbolInfo {
  type: string;
  file: string;
  line: number;
  c_header?: string;
}

interface CythonIndex {
  version: string;
  project_root: string;
  cimports: Record<string, string>;
  symbols: Record<string, SymbolInfo>;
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

  const word = getWordAtCursor(editor.document, editor.selection.active);
  if (!word) {
    vscode.window.showInformationMessage("No symbol under cursor");
    return;
  }

  // Look up the symbol
  const symbolInfo = index.symbols[word];
  if (symbolInfo) {
    const targetPath = path.join(workspaceFolder.uri.fsPath, symbolInfo.file);
    const uri = vscode.Uri.file(targetPath);
    const position = new vscode.Position(symbolInfo.line - 1, 0);
    const selection = new vscode.Selection(position, position);

    await vscode.commands.executeCommand("vscode.open", uri, { selection });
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

export function activate(context: vscode.ExtensionContext): void {
  console.log("cython-go-to extension activated");

  const disposable = vscode.commands.registerCommand(
    "cython-go-to.goToDefinition",
    goToDefinition
  );

  context.subscriptions.push(disposable);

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
