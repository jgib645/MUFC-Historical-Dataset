"""Tests for ``src.schema.common`` (Part 1B-1).

Covers the value-state vocabulary, identifier validators, partial dates, and
metric normalization against ``docs/DATA_DICTIONARY.md`` §2/§3, D-01–D-05,
P-1b-1, P-2a-1, U-25.
"""

import pytest

from src.schema.common import (
    Confidence,
    ConflictStatus,
    DataOrigin,
    Metric,
    PartialDate,
    Precision,
    ValueStatus,
    VerificationStatus,
    parse_partial_date,
    validate_competition_code,
    validate_metric,
    validate_nation_code,
    validate_note_id,
    validate_observation_id,
    validate_player_id,
    validate_season_id,
    validate_value_state,
)

from src.schema.common import partial_date_leq  # Part 1B-4a shared ordering helper


_ERR = object()


# ---------------------------------------------------------------------------
# Enum value sets (DATA_DICTIONARY §2 state vocabulary, §3 provenance)
# ---------------------------------------------------------------------------


def test_value_status_has_exactly_seven_tokens():
    assert {m.value for m in ValueStatus} == {
        "observed", "zero", "unknown", "not_tracked",
        "not_applicable", "calculated", "disputed",
    }


def test_precision_tokens():
    assert {m.value for m in Precision} == {"exact", "at_least", "partial"}


def test_conflict_status_has_all_four_tokens():
    # §2 state precedence enumerates four; the §3 table shows three — owner decision: all four.
    assert {m.value for m in ConflictStatus} == {"none", "open", "resolved", "published_qualified"}


def test_data_origin_tokens():
    assert {m.value for m in DataOrigin} == {"raw_observation", "normalized", "reconciled", "derived"}


def test_verification_status_tokens():
    assert {m.value for m in VerificationStatus} == {"single_source", "corroborated", "verified"}


def test_confidence_tokens():
    assert {m.value for m in Confidence} == {"low", "medium", "high"}


# ---------------------------------------------------------------------------
# Identifier validators (DATA_DICTIONARY §1, D-01/D-02, P-1b-1, P-2a-1)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("text", ["P00001", "P04321", "P99999"])
def test_player_id_accepts_valid(text):
    assert validate_player_id(text) == text


@pytest.mark.parametrize(
    "bad", ["p00001", "P0001", "P000001", "P1234A", " P00001", "N00001", "P" + "\u0660" * 4 + "\u0661", 100001, None]
)
def test_player_id_rejects_invalid(bad):
    with pytest.raises(ValueError):
        validate_player_id(bad)


@pytest.mark.parametrize("text", ["N00001", "N123456"])
def test_note_id_accepts_valid(text):
    assert validate_note_id(text) == text


@pytest.mark.parametrize(
    "bad", ["n00001", "N0001", "N1234A", " N00001", "P00001", "N" + "\u0660" * 4 + "\u0661", 100001, None]
)
def test_note_id_rejects_invalid(bad):
    with pytest.raises(ValueError):
        validate_note_id(bad)


@pytest.mark.parametrize("text", ["O00001", "O1234567"])
def test_observation_id_accepts_valid(text):
    assert validate_observation_id(text) == text


@pytest.mark.parametrize(
    "bad", ["o00001", "O1234", "O12345a", " O00001", "P00001", "O" + "\u0660" * 4 + "\u0661", 100001, None]
)
def test_observation_id_rejects_invalid(bad):
    with pytest.raises(ValueError):
        validate_observation_id(bad)


@pytest.mark.parametrize("text", ["1907-08", "2013-14", "1999-00", "2009-10"])
def test_season_id_accepts_valid(text):
    assert validate_season_id(text) == text


@pytest.mark.parametrize(
    "bad", ["1999-01", "2009-11", "1907-09", "1907/08", "1907-8", "1907", "\u0661\u0669\u0660\u0667-\u0660\u0668", 190708, None]
)
def test_season_id_rejects_invalid(bad):
    with pytest.raises(ValueError):
        validate_season_id(bad)


@pytest.mark.parametrize("text", ["FA_CUP", "FIRST_DIV", "X2_Y", "A" + "B" * 39])
def test_competition_code_accepts_valid(text):
    assert validate_competition_code(text) == text


@pytest.mark.parametrize(
    "bad", ["AB", "fa_cup", "FA-CUP", "1ABC", "A" + "B" * 40, None]
)
def test_competition_code_rejects_invalid(bad):
    with pytest.raises(ValueError):
        validate_competition_code(bad)


@pytest.mark.parametrize("text", ["ENG", "NIR", "ENGLAND"])
def test_nation_code_accepts_valid(text):
    assert validate_nation_code(text) == text


@pytest.mark.parametrize("bad", ["", " ", "EN G", 7, None])
def test_nation_code_rejects_invalid(bad):
    with pytest.raises(ValueError):
        validate_nation_code(bad)


# ---------------------------------------------------------------------------
# Partial dates
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "year", "month", "day", "normalized"),
    [
        ("1896-02-29", 1896, 2, 29, "1896-02-29"),  # leap year (divisible by 4)
        ("2000-02-29", 2000, 2, 29, "2000-02-29"),  # leap century (divisible by 400)
        ("1897-05", 1897, 5, None, "1897-05"),
        ("1897", 1897, None, None, "1897"),
    ],
)
def test_parse_partial_date_valid(raw, year, month, day, normalized):
    parsed = parse_partial_date(raw)
    assert (parsed.year, parsed.month, parsed.day) == (year, month, day)
    assert str(parsed) == normalized


@pytest.mark.parametrize(
    "raw",
    ["1897-02-29", "1900-02-29", "1897-13", "1897-04-31", "1897/05", "97", "1897-5", "", "\u0661\u0668\u0669\u0667", None],
)
def test_parse_partial_date_invalid(raw):
    with pytest.raises(ValueError):
        parse_partial_date(raw)


def test_str_normalizes_month_padding():
    assert str(PartialDate(year=1897, month=5)) == "1897-05"


def test_partial_date_rejects_impossible_day():
    with pytest.raises(ValueError):
        PartialDate(year=1897, month=2, day=29)


def test_partial_date_requires_month_with_day():
    with pytest.raises(ValueError):
        PartialDate(year=1897, day=3)


# ---------------------------------------------------------------------------
# validate_metric: every ValueStatus x {None, 0, positive int, negative int, float, bool}
# (DATA_DICTIONARY §2 canonical rules; D-05; U-25)
# ---------------------------------------------------------------------------

_METRIC_CASES = [
    # unknown / not_tracked / not_applicable: NULL in, no precision, any value rejected.
    ("unknown", None, (None, "unknown", None)),
    ("unknown", 0, _ERR),
    ("unknown", 5, _ERR),
    ("unknown", -3, _ERR),
    ("unknown", 2.5, _ERR),
    ("unknown", True, _ERR),
    ("not_tracked", None, (None, "not_tracked", None)),
    ("not_tracked", 0, _ERR),
    ("not_tracked", 5, _ERR),
    ("not_tracked", -3, _ERR),
    ("not_tracked", 2.5, _ERR),
    ("not_tracked", True, _ERR),
    ("not_applicable", None, (None, "not_applicable", None)),
    ("not_applicable", 0, _ERR),
    ("not_applicable", 5, _ERR),
    ("not_applicable", -3, _ERR),
    ("not_applicable", 2.5, _ERR),
    ("not_applicable", True, _ERR),
    # zero: exactly int 0; bool/float/negative rejected.
    ("zero", None, _ERR),
    ("zero", 0, (0, "zero", "exact")),
    ("zero", 5, _ERR),
    ("zero", -3, _ERR),
    ("zero", 2.5, _ERR),
    ("zero", True, _ERR),
    # observed: strictly positive int; bare 0 is the `zero` state.
    ("observed", None, _ERR),
    ("observed", 0, _ERR),
    ("observed", 5, (5, "observed", "exact")),
    ("observed", -3, _ERR),
    ("observed", 2.5, _ERR),
    ("observed", True, _ERR),
    # calculated: non-negative int including 0 (U-25).
    ("calculated", None, _ERR),
    ("calculated", 0, (0, "calculated", "exact")),
    ("calculated", 5, (5, "calculated", "exact")),
    ("calculated", -3, _ERR),
    ("calculated", 2.5, _ERR),
    ("calculated", True, _ERR),
    # disputed: NULL or non-negative int; valueless carries no precision.
    ("disputed", None, (None, "disputed", None)),
    ("disputed", 0, (0, "disputed", "exact")),
    ("disputed", 5, (5, "disputed", "exact")),
    ("disputed", -3, _ERR),
    ("disputed", 2.5, _ERR),
    ("disputed", True, _ERR),
]


@pytest.mark.parametrize("status,value,expected", _METRIC_CASES)
def test_validate_metric_table(status, value, expected):
    if expected is _ERR:
        with pytest.raises(ValueError):
            validate_metric(value, status, None)
        return
    value_out, status_out, precision_out = validate_metric(value, status, None)
    assert value_out == expected[0]
    assert isinstance(status_out, ValueStatus) and status_out.value == expected[1]
    if expected[2] is None:
        assert precision_out is None
    else:
        assert isinstance(precision_out, Precision) and precision_out.value == expected[2]


@pytest.mark.parametrize(
    ("status", "value", "precision_in"),
    [
        ("zero", 0, "at_least"),
        ("zero", 0, "partial"),
        ("unknown", None, "exact"),
        ("disputed", None, "exact"),
    ],
)
def test_validate_metric_rejects_bad_precision(status, value, precision_in):
    with pytest.raises(ValueError):
        validate_metric(value, status, precision_in)


@pytest.mark.parametrize(
    ("status", "value", "precision_in", "expected_status", "expected_precision"),
    [
        ("zero", 0, None, "zero", "exact"),                 # missing precision -> exact
        ("observed", 5, None, "observed", "exact"),         # missing precision -> exact
        ("disputed", 4, "partial", "disputed", "partial"),  # given precision kept
    ],
)
def test_validate_metric_precision_normalization(
    status, value, precision_in, expected_status, expected_precision
):
    value_out, status_out, precision_out = validate_metric(value, status, precision_in)
    assert value_out == value
    assert status_out.value == expected_status
    assert precision_out is not None and precision_out.value == expected_precision


def test_validate_metric_accepts_enum_members():
    result = validate_metric(5, ValueStatus.OBSERVED, Precision.EXACT)
    assert result == (5, ValueStatus.OBSERVED, Precision.EXACT)


@pytest.mark.parametrize("args", [(5, "bogus", None), (5, None, None)])
def test_validate_metric_rejects_bad_status(args):
    with pytest.raises(ValueError):
        validate_metric(*args)


def test_validate_metric_rejects_bad_precision_token():
    with pytest.raises(ValueError):
        validate_metric(5, "observed", "vague")


# ---------------------------------------------------------------------------
# Metric model (frozen; D-03 value+status pair with D-05 precision qualifier)
# ---------------------------------------------------------------------------


def test_metric_normalizes_on_construction():
    m = Metric(value=7, status="observed")
    assert m.value == 7
    assert m.status is ValueStatus.OBSERVED
    assert m.precision is Precision.EXACT


def test_metric_no_value_state_round_trip():
    m = Metric(status="not_tracked")
    assert (m.value, m.status, m.precision) == (None, ValueStatus.NOT_TRACKED, None)


def test_metric_instance_revalidation_round_trip():
    original = Metric(value=0, status="zero")
    clone = Metric.model_validate(original)
    assert (clone.value, clone.status, clone.precision) == (0, ValueStatus.ZERO, Precision.EXACT)


def test_metric_is_frozen():
    m = Metric(value=7, status="observed")
    with pytest.raises(ValueError):
        m.value = 8


def test_metric_rejects_unknown_keys():
    with pytest.raises(ValueError):
        Metric(value=7, status="observed", minutes=90)


@pytest.mark.parametrize(
    ("value", "status"), [(True, "zero"), (2.5, "observed"), (0, "observed"), (-1, "calculated")]
)
def test_metric_rejects_bad_values(value, status):
    with pytest.raises(ValueError):
        Metric(value=value, status=status)


def test_metric_requires_status():
    with pytest.raises(ValueError):
        Metric(value=5)


# ---------------------------------------------------------------------------
# validate_value_state (DATA_DICTIONARY §2) — Part 1B-2 helper
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "status"),
    [
        (23, "observed"),
        ("1897", "observed"),
        (500, "calculated"),
        (0, "zero"),
        (0.0, "zero"),
        (None, "unknown"),
        (None, "not_tracked"),
        (None, "not_applicable"),
        (None, "disputed"),
        ("1897-05", "disputed"),
        (23, "disputed"),
    ],
)
def test_validate_value_state_accepts_valid_pairs(value, status):
    assert validate_value_state(value, status) is None


@pytest.mark.parametrize(
    ("value", "status"),
    [
        (None, "observed"),
        ("", "observed"),
        (None, "calculated"),
        ("", "calculated"),
        (True, "zero"),
        (False, "zero"),
        (1, "zero"),
        (-1, "zero"),
        ("0", "zero"),
        (None, "zero"),
        (5, "unknown"),
        ("x", "not_tracked"),
        (0.0, "not_applicable"),
        ("", "disputed"),
    ],
)
def test_validate_value_state_rejects_invalid_pairs(value, status):
    with pytest.raises(ValueError):
        validate_value_state(value, status)


def test_validate_value_state_accepts_enum_status():
    assert validate_value_state(23, ValueStatus.OBSERVED) is None


def test_validate_value_state_rejects_unknown_token():
    with pytest.raises(ValueError, match="unknown value status"):
        validate_value_state(23, "vague")


# ---------------------------------------------------------------------------
# partial_date_leq: shared ordering helper for reduced-precision dates (Part 1B-4a)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("a_text", "b_text"),
    [
        # Required pairs.
        ("1890-12-05", "1891-01-10"),   # a strictly earlier, full precision both sides
        ("1890", "1891-03"),            # year-only a vs reduced b; shared year decides
        # Equal dates at every precision.
        ("1897-05-14", "1897-05-14"),
        ("1897-05", "1897-05"),
        ("1897", "1897"),
        # Mixed precision: a missing component on either side ends the comparison as True.
        ("1890", "1890-06"),            # b carries a finer month; shared year equal -> True
        ("1890-07", "1890"),            # a carries a finer month; shared year equal -> True
        ("1897-05", "1897-05-14"),      # b carries a finer day; shared year+month equal -> True
        # An earlier shared component decides before the missing one.
        ("1890-05", "1890-06-01"),
    ],
)
def test_partial_date_leq_true(a_text, b_text):
    assert partial_date_leq(a_text, b_text) is True


@pytest.mark.parametrize(
    ("a_text", "b_text"),
    [
        # Required reversed pairs.
        ("1891-01-10", "1890-12-05"),   # a strictly later, full precision both sides
        ("1891", "1890-12"),            # year-only a vs reduced b; shared year decides
        # A later shared component decides even when the other side has finer parts.
        ("1890-07", "1890-06-30"),      # month 07 > 06 -> False despite b's day part
        ("1897-05-15", "1897-05-14"),   # day decides at full precision
    ],
)
def test_partial_date_leq_false(a_text, b_text):
    assert partial_date_leq(a_text, b_text) is False


@pytest.mark.parametrize(
    ("a_text", "b_text"),
    [
        (None, "1897-05-14"),           # non-string input -> parse_partial_date ValueError
        ("1897-05-14", None),
        ("1897/05", "1897-05-14"),      # wrong separator
        ("1897-5", "1897-05-14"),       # single-digit month part
        ("1900-02-29", "1897-05-14"),   # impossible calendar date (century non-leap)
        ("", "1897-05-14"),             # empty string
    ],
)
def test_partial_date_leq_rejects_invalid_input(a_text, b_text):
    with pytest.raises(ValueError):
        partial_date_leq(a_text, b_text)
