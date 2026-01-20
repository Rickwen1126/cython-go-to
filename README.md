# Cython Go To Definition

VSCode extension for navigating Cython symbols - jump to `cimport`, `cdef class`, `extern` declarations, and C source files.

## Features

- **Cython Symbol Navigation**: Jump to definitions in `.pyx` and `.pxd` files
- **C Source Integration**: Navigate from Cython extern declarations to actual C source code
- **Header File Navigation**: Click on `cdef extern from "header.h"` to open the header
- **Pure Python Mode**: Supports `cython.cimports` style imports

## Installation

### From Release

Download `.vsix` from [Releases](../../releases), then:

```bash
code --install-extension cython-go-to-*.vsix
```

### Build from Source

```bash
git clone https://github.com/user/cython-go-to.git
cd cython-go-to
npm install
npx @vscode/vsce package --allow-missing-repository
code --install-extension cython-go-to-0.1.0.vsix
```

## Usage

1. Open a Cython project in VSCode
2. Run **Command Palette** → `Cython: Rebuild Index`
3. Use `Cmd+Shift+F12` (Mac) or `Ctrl+Shift+F12` (Windows/Linux) to jump to definition

### Commands

| Command | Keybinding | Description |
|---------|------------|-------------|
| Cython: Go to Definition | `Cmd+Shift+F12` | Jump to symbol definition |
| Cython: Go to C Source | `Cmd+Alt+F12` | Jump directly to C source |
| Cython: Rebuild Index | - | Rebuild the symbol index |

## Configuration

Create `.cython-goto.json` in your project root (optional):

```json
{
  "c_source_root": "/path/to/c/source"
}
```

| Field | Description |
|-------|-------------|
| `c_source_root` | Path to C source directory (e.g., FFmpeg source). Can be relative or absolute. |

## Supported Symbols

- `cimport module`
- `from module cimport symbol`
- `cdef class ClassName`
- `cdef struct StructName`
- `cdef extern from "header.h"`
- `cdef ReturnType func_name()`
- `cpdef ReturnType func_name()`
- Pure Python mode: `from cython.cimports import module`

## Requirements

- Python 3 (for rebuilding index)
- VSCode 1.85.0+

## How It Works

1. **Rebuild Index** runs `extractor/build_index.py` to scan your project
2. Generates `.cython-index.json` with all symbol locations
3. Extension reads the index for instant navigation

## Development

```bash
# Install dependencies
npm install

# Compile
npm run compile

# Package
npx @vscode/vsce package --allow-missing-repository
```

## License

MIT
