#!/usr/bin/env python3
"""
Cython Symbol Index Builder

Parses .pyx and .pxd files to build a symbol index for navigation.
Optionally indexes C source files for deeper navigation.
Outputs .cython-index.json in the target project root.
"""

import argparse
import json
import os
import re
from pathlib import Path


# C function definition pattern
# Matches: [modifiers] ReturnType func_name(params)
# Handles: const, static, inline, extern, and pointer styles
# At the start of a line (not indented, not in a comment)
C_FUNC_PATTERN = re.compile(
    r'^(?:(?:const|static|inline|extern|av_cold|av_warn_unused_result)\s+)*'  # Optional modifiers
    r'([A-Za-z_]\w*(?:\s*\*+)?)\s*\*?\s*'  # Return type with optional pointer
    r'([A-Za-z_]\w*)\s*'  # Function name
    r'\([^;]*\)\s*$'  # Parameters (not ending with semicolon = definition)
)


def find_cython_files(project_root: Path) -> list[Path]:
    """Find all .pyx, .pxd, and Pure Python mode .py files in the project."""
    files = []
    for ext in ("*.pyx", "*.pxd"):
        files.extend(project_root.rglob(ext))

    # Also find .py files that use cython.cimports (Pure Python mode)
    for py_file in project_root.rglob("*.py"):
        try:
            content = py_file.read_text(encoding="utf-8", errors="ignore")
            # Check for Pure Python mode markers
            if "cython.cimports" in content or "from cython.cimports" in content:
                files.append(py_file)
        except Exception:
            pass

    return files


def find_c_files(c_source_root: Path) -> list[Path]:
    """Find all .c files in the C source directory."""
    return list(c_source_root.rglob("*.c"))


def find_header_files(c_source_root: Path) -> list[Path]:
    """Find all .h files in the C source directory."""
    return list(c_source_root.rglob("*.h"))


def build_header_index(c_source_root: Path) -> dict[str, list[dict]]:
    """
    Build an index of header files for fuzzy matching.

    Returns dict of header_name -> list of {"file": relative_path, "line": 1}
    This allows matching "libavformat/avformat.h" to possible locations.
    """
    headers: dict[str, list[dict]] = {}
    header_files = find_header_files(c_source_root)
    print(f"Found {len(header_files)} header files")

    for h_file in header_files:
        relative_path = str(h_file.relative_to(c_source_root))

        # Index by various path patterns for fuzzy matching
        # e.g., "libavformat/avformat.h" might match:
        #   - libavformat/avformat.h (exact)
        #   - avformat.h (filename only)
        patterns = [
            relative_path,  # Full relative path
            h_file.name,    # Just filename
        ]

        # Also add partial paths (last 2-3 components)
        parts = relative_path.split("/")
        if len(parts) >= 2:
            patterns.append("/".join(parts[-2:]))
        if len(parts) >= 3:
            patterns.append("/".join(parts[-3:]))

        for pattern in patterns:
            if pattern not in headers:
                headers[pattern] = []
            # Avoid duplicates
            if not any(h["file"] == relative_path for h in headers[pattern]):
                headers[pattern].append({
                    "file": relative_path,
                    "line": 1,
                })

    return headers


def build_c_function_index(c_source_root: Path) -> dict[str, dict]:
    """
    Build an index of C function definitions.

    Returns dict of function_name -> {"file": relative_path, "line": line_number}
    """
    c_funcs: dict[str, dict] = {}
    c_files = find_c_files(c_source_root)
    print(f"Found {len(c_files)} C files")

    for c_file in c_files:
        try:
            content = c_file.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            print(f"Warning: Could not read {c_file}: {e}")
            continue

        lines = content.split("\n")
        in_comment = False

        for line_num, line in enumerate(lines, start=1):
            # Skip multi-line comments
            if "/*" in line:
                in_comment = True
            if "*/" in line:
                in_comment = False
                continue
            if in_comment:
                continue

            # Skip single-line comments and preprocessor directives
            stripped = line.strip()
            if stripped.startswith("//") or stripped.startswith("#"):
                continue

            # Skip lines that are clearly not function definitions
            if not stripped or stripped.startswith("*") or "=" in stripped:
                continue

            # Try to match function definition
            match = C_FUNC_PATTERN.match(stripped)
            if match:
                func_name = match.group(2)
                relative_path = str(c_file.relative_to(c_source_root))
                # Only store first definition (avoid duplicates from static functions)
                if func_name not in c_funcs:
                    c_funcs[func_name] = {
                        "file": relative_path,
                        "line": line_num,
                    }

    return c_funcs


def resolve_cimport_path(module_path: str, project_root: Path) -> str | None:
    """
    Resolve a cimport module path to a .pxd file path.

    Rules:
    - cimport libav         → include/libav.pxd
    - cimport av.frame      → av/frame.pxd or av/frame/__init__.pxd
    - from av.video cimport → av/video.pxd or av/video/__init__.pxd
    """
    # Handle empty or invalid module paths
    if not module_path or module_path.strip() == ".":
        return None

    # Convert module path to filesystem path
    parts = [p for p in module_path.split(".") if p]
    if not parts:
        return None

    # Try different possible locations
    candidates = [
        # Direct .pxd file
        Path(*parts).with_suffix(".pxd"),
        # Package __init__.pxd
        Path(*parts) / "__init__.pxd",
        # include/ directory (for libav-style imports)
        Path("include") / Path(*parts).with_suffix(".pxd"),
    ]

    for candidate in candidates:
        full_path = project_root / candidate
        if full_path.exists():
            return str(candidate)

    return None


def parse_file(file_path: Path, project_root: Path) -> dict:
    """
    Parse a single Cython file and extract symbols.

    Returns dict with:
    - cimports: dict of module -> resolved path
    - symbols: list of symbol definitions
    """
    result = {
        "cimports": {},
        "symbols": [],
    }

    relative_path = str(file_path.relative_to(project_root))

    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"Warning: Could not read {file_path}: {e}")
        return result

    lines = content.split("\n")

    # Track current extern block context
    in_extern_block = False
    current_c_header = None

    for line_num, line in enumerate(lines, start=1):
        stripped = line.strip()

        # Pattern: cimport module (as alias)?
        match = re.match(r"^cimport\s+(\S+)(?:\s+as\s+\S+)?", stripped)
        if match:
            module = match.group(1)
            resolved = resolve_cimport_path(module, project_root)
            if resolved:
                result["cimports"][module] = resolved
            continue

        # Pattern: from module cimport ...
        match = re.match(r"^from\s+(\S+)\s+cimport\s+(.+)", stripped)
        if match:
            module = match.group(1)
            resolved = resolve_cimport_path(module, project_root)
            if resolved:
                result["cimports"][module] = resolved
            continue

        # Pure Python mode: from cython.cimports import module as alias
        match = re.match(r"^from\s+cython\.cimports\s+import\s+(\S+)(?:\s+as\s+\S+)?", stripped)
        if match:
            module = match.group(1)
            resolved = resolve_cimport_path(module, project_root)
            if resolved:
                result["cimports"][module] = resolved
            continue

        # Pure Python mode: from cython.cimports.module import ...
        match = re.match(r"^from\s+cython\.cimports\.(\S+)\s+import\s+(.+)", stripped)
        if match:
            module = match.group(1)
            resolved = resolve_cimport_path(module, project_root)
            if resolved:
                result["cimports"][module] = resolved
            continue

        # Pattern: cdef extern from "header.h":
        match = re.match(r'^cdef\s+extern\s+from\s+["\'](.+)["\']', stripped)
        if match:
            in_extern_block = True
            current_c_header = match.group(1)
            continue

        # Detect end of extern block (non-indented line that's not empty/comment)
        if in_extern_block and stripped and not stripped.startswith("#"):
            if not line.startswith((" ", "\t")) and not stripped.startswith("cdef extern"):
                in_extern_block = False
                current_c_header = None

        # Pattern: cdef class ClassName
        match = re.match(r"^cdef\s+class\s+(\w+)", stripped)
        if match:
            result["symbols"].append({
                "name": match.group(1),
                "type": "class",
                "file": relative_path,
                "line": line_num,
            })
            continue

        # Pattern: cdef struct StructName or ctypedef struct StructName
        match = re.match(r"^(?:cdef|ctypedef)\s+struct\s+(\w+)", stripped)
        if match:
            symbol = {
                "name": match.group(1),
                "type": "extern_struct" if in_extern_block else "struct",
                "file": relative_path,
                "line": line_num,
            }
            if in_extern_block and current_c_header:
                symbol["c_header"] = current_c_header
            result["symbols"].append(symbol)
            continue

        # Pattern: Function declarations in extern blocks
        # Match: cdef ReturnType funcname( or cdef ReturnType* funcname(
        # Also match without cdef: ReturnType funcname(
        if in_extern_block:
            # Try with cdef prefix first (common in .pxd files)
            match = re.match(r"^\s*cdef\s+(\w+(?:\s*\*)?)\s+(\w+)\s*\(", stripped)
            if not match:
                # Try without cdef (also valid in extern blocks)
                match = re.match(r"^\s*(\w+(?:\s*\*)?)\s+(\w+)\s*\(", stripped)
            if match:
                result["symbols"].append({
                    "name": match.group(2),
                    "type": "extern_func",
                    "file": relative_path,
                    "line": line_num,
                    "c_header": current_c_header,
                })
                continue

        # Pattern: cdef ReturnType funcname( (non-extern functions)
        match = re.match(r"^cdef\s+(?!class|struct|extern)(\w+(?:\s*\*)?)\s+(\w+)\s*\(", stripped)
        if match:
            result["symbols"].append({
                "name": match.group(2),
                "type": "func",
                "file": relative_path,
                "line": line_num,
            })
            continue

        # Pattern: cpdef ReturnType funcname(
        match = re.match(r"^cpdef\s+(\w+(?:\s*\*)?)\s+(\w+)\s*\(", stripped)
        if match:
            result["symbols"].append({
                "name": match.group(2),
                "type": "cpdef_func",
                "file": relative_path,
                "line": line_num,
            })
            continue

    return result


def build_index(project_root: Path, c_source_root: Path | None = None) -> dict:
    """Build the complete symbol index for a project."""
    index = {
        "version": "1.1",  # Bumped for C source support
        "project_root": str(project_root.resolve()),
        "cimports": {},
        "symbols": {},
    }

    # Add C source root if provided
    if c_source_root:
        index["c_source_root"] = str(c_source_root.resolve())

    files = find_cython_files(project_root)
    print(f"Found {len(files)} Cython files")

    for file_path in files:
        result = parse_file(file_path, project_root)

        # Merge cimports
        index["cimports"].update(result["cimports"])

        # Merge symbols (later definitions override earlier ones)
        for symbol in result["symbols"]:
            name = symbol.pop("name")
            index["symbols"][name] = symbol

    # Build C function index and link to extern_func symbols
    if c_source_root:
        c_funcs = build_c_function_index(c_source_root)
        print(f"Found {len(c_funcs)} C function definitions")

        # Link extern_func symbols to C source
        linked_count = 0
        for name, symbol in index["symbols"].items():
            if symbol.get("type") == "extern_func" and name in c_funcs:
                symbol["c_source"] = c_funcs[name]["file"]
                symbol["c_line"] = c_funcs[name]["line"]
                linked_count += 1

        print(f"Linked {linked_count} extern functions to C source")

        # Build header file index for header jumping
        header_index = build_header_index(c_source_root)
        index["headers"] = header_index
        print(f"Indexed {len(header_index)} header patterns")

    return index


def main():
    parser = argparse.ArgumentParser(
        description="Build Cython symbol index for navigation"
    )
    parser.add_argument(
        "project_root",
        type=Path,
        help="Path to the Cython project root",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Output file path (default: PROJECT_ROOT/.cython-index.json)",
    )
    parser.add_argument(
        "-c", "--c-source",
        type=Path,
        default=None,
        help="Path to C source directory (e.g., FFmpeg source) for deeper navigation",
    )

    args = parser.parse_args()

    project_root = args.project_root.resolve()
    if not project_root.is_dir():
        print(f"Error: {project_root} is not a directory")
        return 1

    c_source_root = None
    if args.c_source:
        c_source_root = args.c_source.resolve()
        if not c_source_root.is_dir():
            print(f"Error: C source path {c_source_root} is not a directory")
            return 1

    output_path = args.output or (project_root / ".cython-index.json")

    print(f"Building index for: {project_root}")
    if c_source_root:
        print(f"C source directory: {c_source_root}")

    index = build_index(project_root, c_source_root)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2)

    print(f"Index written to: {output_path}")
    print(f"  - {len(index['cimports'])} cimports")
    print(f"  - {len(index['symbols'])} symbols")

    return 0


if __name__ == "__main__":
    exit(main())
