#!/usr/bin/env python3
"""OGDP manufacturer spec-list validator.

Validates OGDP registry YAML files (organisation files and product-type
spec-list entries) against the JSON Schema 2020-12 definitions in
../schema/, plus a few semantic checks JSON Schema cannot express:
unique capability ids, range order, enum key normalisation, duplicate
YAML mapping keys, and UCUM validation of every `unit` code.

Usage:
    python validate.py                 validate every YAML file under ../examples/
    python validate.py FILE [PATH...]  validate the given files or directories

Exit status is 0 when every file is valid, 1 otherwise.

Requires: pyyaml, jsonschema, ucumvert (see requirements.txt).
"""

import json
import pathlib
import sys

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
import ucumvert
from ucumvert import InvalidUcumError

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC_LIST_SCHEMA = ROOT / "schema" / "spec-list.schema.json"
ORG_SCHEMA = ROOT / "schema" / "organisation.schema.json"

try:  # format "uri" checking is optional and needs no extra packages
    from jsonschema import FormatChecker
    FORMAT_CHECKER = FormatChecker()
except Exception:  # pragma: no cover
    FORMAT_CHECKER = None

# One UCUM parser instance serves every file: building it is the slow
# part and parsing itself is stateless, so cache it once.
try:
    UCUM_PARSER = ucumvert.get_ucum_parser()
except Exception:  # pragma: no cover - fall back to the module function
    UCUM_PARSER = None


class DuplicateKeyLoader:
    """SafeLoader that reports duplicate mapping keys as errors."""

    def __init__(self):
        self.duplicates = []

    def load(self, stream):
        loader = yaml.SafeLoader(stream)
        # Wrap the constructor for mappings to notice repeated keys:
        # PyYAML would otherwise keep only the last one silently.
        def construct_mapping(loader, node, deep=False):
            seen = set()
            for key_node, _ in node.value:
                key = loader.construct_object(key_node, deep=deep)
                if key in seen:
                    self.duplicates.append(
                        "duplicate mapping key %r" % (key,))
                seen.add(key)
            return yaml.SafeLoader.construct_mapping(loader, node, deep)

        yaml.SafeLoader.add_constructor(
            yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
            construct_mapping)
        try:
            return loader.get_single_data()
        finally:
            loader.dispose()


def pick_schema(document):
    """A file with a 'capabilities' key is a product-type entry; the
    shape of an organisation file is everything else."""
    if isinstance(document, dict) and "capabilities" in document:
        return SPEC_LIST_SCHEMA
    return ORG_SCHEMA


def check_ucum_unit(cap, label, errors):
    """Validate a capability's `unit` as a case-sensitive UCUM code.
    The schema already confines `unit` to numeric formats."""
    unit = cap.get("unit")
    if not isinstance(unit, str) or not unit:
        return
    try:
        if UCUM_PARSER is not None:
            ucumvert.parse_ucum(unit, parser=UCUM_PARSER)
        else:
            ucumvert.parse_ucum(unit)
    except InvalidUcumError as exc:
        errors.append("%s: unit %r is not a valid UCUM code: %s"
                      % (label, unit, str(exc).splitlines()[0]))
    except Exception as exc:  # keep odd parser failures readable
        errors.append("%s: unit %r is not a valid UCUM code: %s"
                      % (label, unit, str(exc).splitlines()[0]))

def semantic_checks(document):
    """Checks beyond JSON Schema. Returns a list of error strings."""
    errors = []
    if not isinstance(document, dict) or "capabilities" not in document:
        return errors
    seen_ids = {}
    for i, cap in enumerate(document.get("capabilities") or []):
        if not isinstance(cap, dict):
            continue
        cid = cap.get("id")
        label = "capability %d" % i
        if isinstance(cid, int):
            label = "capability 0x%04X (%s)" % (cid, cap.get("name", "?"))
            if cid in seen_ids:
                errors.append("%s: duplicate capability id (also on %s)"
                              % (label, seen_ids[cid]))
            else:
                seen_ids[cid] = label
            # The schema already rejects these; the check makes the
            # reason explicit rather than a bare id-range error.
            if 0x0000 <= cid <= 0x000F:
                errors.append("%s: id is in the protocol-reserved block "
                              "0x0000-0x000F" % label)
        check_ucum_unit(cap, label, errors)
        enum_map = cap.get("enum")
        if isinstance(enum_map, dict):
            # Keys are quoted decimal integer strings; "01" and "1"
            # would normalise to the same value in a consumer.
            normalised = {}
            for key in enum_map:
                try:
                    value = str(int(key))
                except (TypeError, ValueError):
                    continue
                if value in normalised:
                    errors.append("%s: enum keys %r and %r normalise to "
                                  "the same value %s"
                                  % (label, normalised[value], key, value))
                else:
                    normalised[value] = key
        rng = cap.get("range")
        if (isinstance(rng, list) and len(rng) == 2
                and all(isinstance(n, (int, float)) for n in rng)
                and rng[0] > rng[1]):
            errors.append("%s: range [%s, %s] has the lower bound above "
                          "the upper" % (label, rng[0], rng[1]))
    return errors


def validate_file(path):
    """Validate one YAML file. Returns a list of error strings."""
    errors = []
    loader = DuplicateKeyLoader()
    try:
        document = loader.load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return ["not parseable as YAML: %s" % str(exc).replace("\n", "; ")]
    errors.extend("duplicate key: %s" % d for d in loader.duplicates)
    if not isinstance(document, dict):
        if document is not None:
            errors.append("top level must be a mapping, got %s"
                          % type(document).__name__)
        return errors
    schema_path = pick_schema(document)
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    try:
        validator = Draft202012Validator(schema, format_checker=FORMAT_CHECKER)
    except SchemaError as exc:
        return ["schema %s is invalid: %s" % (schema_path.name, exc.message)]
    # Report every schema error, not only the first.
    for err in sorted(validator.iter_errors(document), key=str):
        where = "$".join(str(p) for p in err.absolute_path)
        errors.append("at %s: %s" % (where or "<top level>", err.message))
    errors.extend(semantic_checks(document))
    return errors


def gather(paths):
    """Expand directories recursively into YAML files."""
    files = []
    for p in paths:
        if p.is_dir():
            found = sorted(p.rglob("*.yaml")) + sorted(p.rglob("*.yml"))
            files.extend(found)
        else:
            files.append(p)
    return files


def main(argv):
    if argv:
        targets = [pathlib.Path(a) for a in argv]
    else:
        targets = [ROOT / "examples"]
    files = [f for f in gather(targets) if f.is_file()]
    if not files:
        print("no YAML files found to validate", file=sys.stderr)
        return 1
    failed = False
    for f in files:
        try:
            rel = f.relative_to(ROOT)
        except ValueError:
            rel = f
        errors = validate_file(f)
        if errors:
            failed = True
            print("FAIL %s" % rel)
            for e in errors:
                print("     %s" % e)
        else:
            print("OK   %s" % rel)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
