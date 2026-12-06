"""Every published Part 7 row validates against the Part 7 models (src/schema/matches_staff_ownership.py)."""

import csv
from pathlib import Path

import pytest

from src.schema import matches_staff_ownership as m

PUB = Path(__file__).resolve().parents[1] / "data" / "published"

CASES = [
    ("mufc_matches.csv", m.Match),
    ("mufc_staff.csv", m.StaffMember),
    ("staff_roles.csv", m.StaffRole),
    ("mufc_staff_tenures.csv", m.StaffTenure),
    ("mufc_match_staff.csv", m.MatchStaff),
    ("mufc_owners.csv", m.Owner),
    ("mufc_ownership_stakes.csv", m.OwnershipStake),
    ("mufc_finance_events.csv", m.FinanceEvent),
    ("mufc_club_finances.csv", m.ClubFinanceYear),
]


@pytest.mark.parametrize("filename,model", CASES)
def test_published_rows_validate(filename, model):
    with open(PUB / filename, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert rows, filename
    bad = []
    for i, row in enumerate(rows, start=2):
        try:
            model.model_validate(row)
        except Exception as exc:  # collect, then report a few
            bad.append((i, str(exc).splitlines()[:3]))
    assert not bad, f"{filename}: {len(bad)} invalid rows, e.g. {bad[:3]}"


def test_bad_match_id_rejected():
    with pytest.raises(ValueError):
        m.Match.model_validate({"match_id": "X1", "season_id": "1999-00", "competition_code": "FA_CUP",
                                "match_status": "played", "counts_as_competitive": "true",
                                "opponent_name": "A", "needs_review": "false"})
