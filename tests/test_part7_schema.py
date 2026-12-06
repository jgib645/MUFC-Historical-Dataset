"""Every published Part 7 row validates against its src.schema.part7 model."""

import csv
from pathlib import Path

import pytest

from src.schema import part7

DATA = Path(__file__).resolve().parents[1] / "data" / "published"

FILES = {
    "mufc_matches.csv": part7.Match,
    "mufc_staff.csv": part7.Staff,
    "staff_roles.csv": part7.StaffRole,
    "teams.csv": part7.Team,
    "mufc_staff_tenures.csv": part7.StaffTenure,
    "mufc_match_staff.csv": part7.MatchStaff,
    "mufc_owners.csv": part7.Owner,
    "mufc_ownership_stakes.csv": part7.OwnershipStake,
    "mufc_finance_events.csv": part7.FinanceEvent,
    "mufc_club_finances.csv": part7.ClubFinances,
}


@pytest.mark.parametrize("name,model", FILES.items())
def test_published_rows_validate(name, model):
    path = DATA / name
    if not path.exists():
        pytest.skip(f"{name} not built")
    errors = []
    with path.open(encoding="utf-8") as fh:
        for n, row in enumerate(csv.DictReader(fh), start=2):
            try:
                model.model_validate(row)
            except Exception as exc:  # collect, then report a sample
                errors.append(f"{name}:{n}: {str(exc).splitlines()[0:3]}")
    assert not errors, f"{len(errors)} invalid rows, e.g. {errors[:5]}"


def test_unknown_never_stored_as_zero():
    with pytest.raises(ValueError):
        part7.ClubFinances.model_validate(
            {"fiscal_year_id": "FY2013", "reporting_entity": "x", "gross_debt": "0",
             "gross_debt_status": "unknown", "needs_review": "false"}
        )


def test_derived_bridge_row_needs_tenure():
    with pytest.raises(ValueError):
        part7.MatchStaff.model_validate(
            {"match_id": "M00001", "staff_id": "S00001", "role_code": "manager",
             "link_basis": "derived_from_tenure", "needs_review": "false"}
        )
