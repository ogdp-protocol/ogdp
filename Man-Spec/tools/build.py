#!/usr/bin/env python3
"""OGDP registry build: convert the YAML registry tree to the published JSON.

This is the reference implementation of the registry build step. It reads
the registry layout - `organisations/*.yaml` (one file per organisation,
non-recursive) and `types/**/*.yaml` (one file per product type,
recursive) - validates every file, checks cross-file integrity and
writes one deterministic JSON bundle, the document the registry serves
from its stable URL.

Validation is a hard gate: if any file fails validation or any integrity
check fails, the errors are printed and nothing is written.

Usage:
    python build.py
        Read <Man-Spec>/examples/registry, write
        <Man-Spec>/examples/build/ogdp-registry.json.

    python build.py --input path/to/registry --output path/to/ogdp-registry.json
        Build from a registry checkout of your own.

The bundle shape:
    {"format": "ogdp-registry", "format_version": 1,
     "organisations": [...], "types": [...]}

organisations are sorted by manufacturer, types by (manufacturer, type).
Entries carry the same fields as their YAML files. Output is UTF-8,
two-space indented, LF line endings, keys sorted alphabetically, no
timestamps: identical YAML always produces byte-identical JSON.

Exit status is 0 on success, 1 on validation, integrity or IO errors.

Requires: pyyaml, jsonschema, ucumvert (see requirements.txt).
"""

import argparse
import json
import os
import pathlib
import sys

import yaml

# Keep the package tree clean: importing validate.py would otherwise
# drop a __pycache__ beside it.
sys.dont_write_bytecode = True

# Make the sibling validate.py importable however the script is invoked.
TOOLS = pathlib.Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from validate import validate_file  # noqa: E402

ROOT = TOOLS.parent
DEFAULT_INPUT = ROOT / "examples" / "registry"
DEFAULT_OUTPUT = ROOT / "examples" / "build" / "ogdp-registry.json"


def yaml_files(directory, recursive):
    """Every YAML file under directory; recursive or not."""
    if not directory.is_dir():
        return None
    if recursive:
        found = sorted(directory.rglob("*.yaml")) + sorted(directory.rglob("*.yml"))
    else:
        found = sorted(directory.glob("*.yaml")) + sorted(directory.glob("*.yml"))
    return [f for f in found if f.is_file()]


def collect(input_dir):
    """Gather the registry tree. Returns (files, problems)."""
    problems = []
    org_files = yaml_files(input_dir / "organisations", recursive=False)
    type_files = yaml_files(input_dir / "types", recursive=True)
    if org_files is None:
        problems.append("no organisations directory under %s" % input_dir)
        org_files = []
    if type_files is None:
        problems.append("no types directory under %s" % input_dir)
        type_files = []
    return org_files, type_files, problems


def load_file(path, expect_type):
    """Validate one file and load it. Returns (document, problems).

    The document's own content decides its kind: a mapping with a
    'capabilities' key is a product-type entry, anything else an
    organisation file. A file that sits in the wrong directory is an
    error, so the tree stays unambiguous.
    """
    rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
    errors = validate_file(path)
    if errors:
        return None, ["%s: %s" % (rel, e) for e in errors]
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:  # validated clean above; defensive only
        return None, ["%s: unreadable after validation: %s" % (rel, exc)]
    is_type = isinstance(document, dict) and "capabilities" in document
    if is_type != expect_type:
        kind = "product-type entry" if is_type else "organisation file"
        where = "types/" if expect_type else "organisations/"
        return None, ["%s: %s belongs in the %s part of the tree"
                      % (rel, kind, where)]
    return document, []


def build_bundle(input_dir):
    """Validate the tree and build the bundle.

    Returns (bundle, problems): problems non-empty means nothing is
    written and the caller exits 1.
    """
    problems = []
    org_files, type_files, gather_problems = collect(input_dir)
    problems.extend(gather_problems)

    organisations = []
    types = []
    for path, sink in [(f, organisations) for f in org_files] + \
                      [(f, types) for f in type_files]:
        expect = sink is types
        document, load_problems = load_file(path, expect_type=expect)
        problems.extend(load_problems)
        if document is not None:
            sink.append((path, document))

    # Cross-file integrity. Messages name files: a duplicate M-ID names
    # the two organisation files, a duplicate pair the two type files.
    org_ids = {}
    for path, doc in organisations:
        mid = doc.get("manufacturer")
        if mid in org_ids:
            problems.append("duplicate organisation M-ID 0x%04X in %s and %s"
                            % (mid, org_ids[mid], path.name))
        else:
            org_ids[mid] = path.name
    pair_files = {}
    for path, doc in types:
        pair = (doc.get("manufacturer"), doc.get("type"))
        if pair in pair_files:
            problems.append("duplicate (M-ID, T-ID) pair 0x%04X/0x%04X in %s "
                            "and %s" % (pair[0], pair[1], pair_files[pair],
                                        path.name))
        else:
            pair_files[pair] = path.name
    for path, doc in types:
        if doc.get("manufacturer") not in org_ids:
            problems.append("%s: type %r has M-ID 0x%04X with no "
                            "organisation file"
                            % (path.name, doc.get("name", "?"),
                               doc.get("manufacturer", 0)))

    if problems:
        return None, problems

    org_docs = [d for _, d in organisations]
    type_docs = [d for _, d in types]
    return {
        "format": "ogdp-registry",
        "format_version": 1,
        "organisations": sorted(org_docs, key=lambda d: d.get("manufacturer", 0)),
        "types": sorted(type_docs, key=lambda d: (d.get("manufacturer", 0), d.get("type", 0))),
    }, []


def write_bundle(bundle, output):
    """Serialise and write deterministically; replace atomically."""
    text = json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_name(output.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, output)


def main(argv):
    parser = argparse.ArgumentParser(
        description="Build the published OGDP registry JSON from the YAML "
                    "registry tree. Validates every file and the "
                    "cross-file references first; writes nothing on error.")
    parser.add_argument("-i", "--input", type=pathlib.Path, default=DEFAULT_INPUT,
                        help="registry root containing organisations/ and types/ "
                             "(default: %(default)s)")
    parser.add_argument("-o", "--output", type=pathlib.Path, default=DEFAULT_OUTPUT,
                        help="bundle path to write (default: %(default)s)")
    args = parser.parse_args(argv)

    input_dir = args.input.resolve()
    output = args.output.resolve()
    if not input_dir.is_dir():
        print("FAIL input directory does not exist: %s" % input_dir, file=sys.stderr)
        return 1

    bundle, problems = build_bundle(input_dir)
    if problems:
        print("FAIL %s" % input_dir)
        for p in problems:
            print("     %s" % p)
        return 1

    try:
        write_bundle(bundle, output)
    except OSError as exc:
        print("FAIL could not write %s: %s" % (output, exc), file=sys.stderr)
        return 1

    try:
        shown = output.relative_to(ROOT)
    except ValueError:
        shown = output
    print("Wrote %s (%d organisations, %d types)."
          % (shown, len(bundle["organisations"]), len(bundle["types"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
