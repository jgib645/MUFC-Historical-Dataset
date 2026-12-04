"""Dictionary-vs-model field coverage tests (Stage 1B-5a).

At test time ``docs/DATA_DICTIONARY.md`` is opened and compared with the pydantic
models in ``src.schema``:

1. Every identifier taken from the FIRST column cell of every row under a
   ``| Field | ... |`` table header must have a matching model field (trailing
   ``_status`` / ``_precision`` stripped on both sides).
2. Every name in the whole dictionary text matching ``[a-z0-9_]+_approximate``
   must be an actual model field name (no stripping).
3. Every stripped model field name that is not a first-column dictionary field
   must be on the explicit allowlist below.

Nothing on either side is modified; this test only compares. A failure means the
dictionary and the models have drifted, or a new un-allowlisted model field has
appeared — both need attention, never a weakened test.
"""

import importlib
import pkgutil
import re
from pathlib import Path

from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parents[1]
DICT_PATH = REPO_ROOT / "docs" / "DATA_DICTIONARY.md"

_FIELD_HEADER_RE = re.compile(r"^\|\s*Field\s*\|")
_IDENT_RE = re.compile(r"[a-z][a-z0-9_]*")
_SEPARATOR_CELL_RE = re.compile(r"^:?-+:?$")
_APPROXIMATE_RE = re.compile(r"[a-z0-9_]+_approximate")


def _strip_state_suffix(name: str) -> str:
    """Strip a trailing ``_status`` or ``_precision`` suffix, if present."""
    for suffix in ("_status", "_precision"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def _dictionary_field_names() -> frozenset[str]:
    """(a) Identifiers from the FIRST column cell of every ``| Field |`` table row,
    with trailing ``_status`` / ``_precision`` stripped."""
    lines = DICT_PATH.read_text(encoding="utf-8").splitlines()
    names: set[str] = set()
    i = 0
    while i < len(lines):
        if not _FIELD_HEADER_RE.match(lines[i].strip()):
            i += 1
            continue
        j = i + 1
        # Table body: following rows that start with "|".
        while j < len(lines) and lines[j].lstrip().startswith("|"):
            cells = [c.strip() for c in lines[j].strip().split("|")]
            non_empty = [c for c in cells if c]
            is_separator = bool(non_empty) and all(
                _SEPARATOR_CELL_RE.match(c) for c in non_empty
            )
            if not is_separator:
                # Markdown rows start and end with "|", so index 1 is the first column.
                first_cell = cells[1] if len(cells) > 2 else ""
                names.update(
                    _strip_state_suffix(m) for m in _IDENT_RE.findall(first_cell)
                )
            j += 1
        i = j
    return frozenset(names)


def _model_field_names(strip_state: bool = True) -> frozenset[str]:
    """(b) Field names of every pydantic BaseModel class defined in the modules of
    ``src.schema`` (package + submodules via pkgutil; only classes whose
    ``__module__`` is exactly that module, so imported/re-exported classes are not
    counted under the wrong module)."""
    import src.schema as schema_pkg

    modules = [schema_pkg]
    for info in pkgutil.iter_modules(schema_pkg.__path__):
        if not info.ispkg:
            modules.append(importlib.import_module(f"{schema_pkg.__name__}.{info.name}"))

    names: set[str] = set()
    for module in modules:
        for obj in vars(module).values():
            if (
                isinstance(obj, type)
                and issubclass(obj, BaseModel)
                and obj.__module__ == module.__name__
            ):
                for key in obj.model_fields:
                    names.add(_strip_state_suffix(key) if strip_state else key)
    return frozenset(names)


def test_dictionary_field_names_are_model_fields():
    """(c) Every first-column dictionary field name exists on some model."""
    dictionary = _dictionary_field_names()
    models = _model_field_names(strip_state=True)
    missing = sorted(dictionary - models)
    assert not missing, (
        "Dictionary field names with no matching model field in src.schema: "
        f"{missing}"
    )


def test_approximate_dictionary_names_are_model_fields():
    """(d) Every ``*_approximate`` name in the dictionary text is a real model field."""
    text = DICT_PATH.read_text(encoding="utf-8")
    approximates = set(_APPROXIMATE_RE.findall(text))
    models = _model_field_names(strip_state=False)
    missing = sorted(approximates - models)
    assert not missing, (
        "'_approximate' names in the dictionary that are not model fields: "
        f"{missing}"
    )


def test_extra_model_fields_are_allowlisted():
    """(e) Stripped model field names absent from the dictionary's first-column
    fields must all be on the allowlist below."""
    dictionary = _dictionary_field_names()
    models = _model_field_names(strip_state=True)
    extra = sorted(models - dictionary)

    allowlist: set[str] = set()
    # "_approximate" names — defined in Value-state cells; covered by
    # test_approximate_dictionary_names_are_model_fields (Test 2).
    allowlist.update(n for n in models if n.endswith("_approximate"))
    # value / status / precision — the common.Metric triple, not a column of any
    # dictionary table.
    allowlist |= {"value", "status", "precision"}
    # target_dataset / target_row_key — sources.csv linkage, defined in prose in
    # Parts 4, 5, 6 rather than in a Field table.
    allowlist |= {"target_dataset", "target_row_key"}
    # observation_id — AMBIGUOUS: not present in the dictionary; surrogate key on
    # the sources side.
    allowlist.add("observation_id")

    unexpected = sorted(set(extra) - allowlist)
    assert not unexpected, (
        "Model field names neither declared as first-column dictionary fields nor "
        f"allowlisted: {unexpected}"
    )
