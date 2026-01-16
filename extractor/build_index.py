#!/usr/bin/env python3
"""
Cython Symbol Index Builder

Parses .pyx and .pxd files to build a symbol index for navigation.
Outputs .cython-index.json in the target project root.
"""

import argparse
import json
import os
import re
from pathlib import Path


def find_cython_files(project_root: Path) -> list[Path]:
    """Find all .pyx and .pxd files in the project."""
    files = []
    for ext in ("*.pyx", "*.pxd"):
        files.extend(project_root.rglob(ext))
    return files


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
        # Match: ReturnType funcname( or ReturnType* funcname(
        if in_extern_block:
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


def build_index(project_root: Path) -> dict:
    """Build the complete symbol index for a project."""
    index = {
        "version": "1.0",
        "project_root": str(project_root.resolve()),
        "cimports": {},
        "symbols": {},
    }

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

    args = parser.parse_args()

    project_root = args.project_root.resolve()
    if not project_root.is_dir():
        print(f"Error: {project_root} is not a directory")
        return 1

    output_path = args.output or (project_root / ".cython-index.json")

    print(f"Building index for: {project_root}")
    index = build_index(project_root)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2)

    print(f"Index written to: {output_path}")
    print(f"  - {len(index['cimports'])} cimports")
    print(f"  - {len(index['symbols'])} symbols")

    return 0


if __name__ == "__main__":
    exit(main())
