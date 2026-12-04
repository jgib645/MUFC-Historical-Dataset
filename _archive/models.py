from __future__ import annotations

import datetime as _dt
import re
import logging
import enum
from typing import Any, Dict, Optional, List, Union

from pydantic import BaseModel, Field, model_validator

# Configure logger for validation issues
logger = logging.getLogger("schema_validation")
logger.setLevel(logging.INFO)

# Enums
class DataStatus(str, enum.Enum):
    KNOWN_ZERO = "known_zero"
    UNKNOWN = "unknown"
    NOT_TRACKED = "not_tracked"
    NOT_APPLICABLE = "not_applicable"
    DERIVED = "derived"
    DISPUTED = "disputed"

class Precision(str, enum.Enum):
    EXACT = "exact"
    APPROXIMATE = "approximate"
    LOWER_BOUND = "lower_bound"

class CoverageStatus(str, enum.Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    UNKNOWN = "unknown"

# Provenance base
class Provenance(BaseModel):
    source_id: str
    source_url: Optional[str] = None
    captured_at: Optional[_dt.datetime] = None

# Stat value wrapper
class StatValue(BaseModel):
    value: Optional[int] = None
    status: DataStatus = Field(default=DataStatus.UNKNOWN)

# Domain models
class PlayerProfile(Provenance):
    canonical_player_id: str
    display_name: str
    full_name: Optional[str] = None
    date_of_birth: Optional[_dt.date] = None
    place_of_birth: Optional[str] = None
    nationality: List[str] = Field(default_factory=list)
    primary_position: str
    secondary_positions: List[str] = Field(default_factory=list)
    preferred_foot: Optional[str] = None
    height_cm: Optional[float] = None
    mufc_debut_date: Optional[_dt.date] = None
    mufc_last_appearance_date: Optional[_dt.date] = None
    mufc_first_season: Optional[str] = None
    mufc_last_season: Optional[str] = None
    mufc_academy_graduate: Optional[bool] = None
    identity_verification_status: Optional[str] = None
    notes: Optional[str] = None

class SeasonStatRecord(Provenance):
    canonical_player_id: str
    season_id: str
    source_values: Dict[str, Any] = Field(default_factory=dict)

    appearances: StatValue = Field(default_factory=StatValue)
    starts: StatValue = Field(default_factory=StatValue)
    substitute_in: StatValue = Field(default_factory=StatValue)
    substitute_out: StatValue = Field(default_factory=StatValue)

    minutes_raw: Optional[Union[int, str]] = None
    minutes_parsed: StatValue = Field(default_factory=StatValue)
    minutes_precision: Optional[Precision] = None

    yellow_cards: StatValue = Field(default_factory=StatValue)
    second_yellow_dismissals: StatValue = Field(default_factory=StatValue)
    straight_red_cards: StatValue = Field(default_factory=StatValue)
    total_red_cards: StatValue = Field(default_factory=StatValue)

    @model_validator(mode="after")
    def _process_minutes_and_cards(self) -> "SeasonStatRecord":
        # Minutes parsing
        raw = self.minutes_raw
        if raw is None:
            self.minutes_parsed.value = None
            self.minutes_parsed.status = DataStatus.UNKNOWN
            self.minutes_precision = None
        else:
            s = str(raw).strip()
            if re.fullmatch(r"\d+", s):  # exact integer
                val = int(s)
                self.minutes_parsed.value = val
                self.minutes_parsed.status = DataStatus.DERIVED
                self.minutes_precision = Precision.EXACT
            elif s == "0":
                self.minutes_parsed.value = 0
                self.minutes_parsed.status = DataStatus.KNOWN_ZERO
                self.minutes_precision = Precision.EXACT
            elif re.fullmatch(r"\d+\+", s):  # e.g., 90+
                val = int(s.rstrip("+"))
                self.minutes_parsed.value = val
                self.minutes_parsed.status = DataStatus.DERIVED
                self.minutes_precision = Precision.LOWER_BOUND
            elif re.fullmatch(r"\d+h\s*\d+m", s) or re.fullmatch(r"\d+h", s) or re.fullmatch(r"\d+m", s):
                # parse h and m
                hours = 0
                mins = 0
                h_match = re.search(r"(\d+)h", s)
                if h_match:
                    hours = int(h_match.group(1))
                m_match = re.search(r"(\d+)m", s)
                if m_match:
                    mins = int(m_match.group(1))
                total_min = hours * 60 + mins
                self.minutes_parsed.value = total_min
                self.minutes_parsed.status = DataStatus.DERIVED
                self.minutes_precision = Precision.EXACT
            else:
                # invalid string
                logger.info(f"Malformed minutes value: {s}")
                self.minutes_parsed.value = None
                self.minutes_parsed.status = DataStatus.DISPUTED
                self.minutes_precision = None
        # Card aggregation
        if (self.second_yellow_dismissals.value is not None and
            self.straight_red_cards.value is not None):
            total = self.second_yellow_dismissals.value + self.straight_red_cards.value
            self.total_red_cards.value = total
            self.total_red_cards.status = DataStatus.DERIVED
        else:
            self.total_red_cards.value = None
            self.total_red_cards.status = DataStatus.UNKNOWN
        return self

class CareerSummary(Provenance):
    canonical_player_id: str
    total_appearances: StatValue = Field(default_factory=StatValue)
    total_starts: StatValue = Field(default_factory=StatValue)
    total_substitutions_in: StatValue = Field(default_factory=StatValue)
    total_minutes_played: StatValue = Field(default_factory=StatValue)
    total_goals: StatValue = Field(default_factory=StatValue)
    total_assists: StatValue = Field(default_factory=StatValue)
    total_yellow_cards: StatValue = Field(default_factory=StatValue)
    total_red_cards: StatValue = Field(default_factory=StatValue)
    coverage_status: CoverageStatus = Field(default=CoverageStatus.UNKNOWN)

# Minimal support models
class SourceRecord(Provenance):
    raw_payload: Dict[str, Any] = Field(default_factory=dict)

class ConflictRecord(Provenance):
    description: str
    involved_fields: List[str]
    resolution_strategy: Optional[str] = None

class CompetitionStatRecord(Provenance):
    canonical_player_id: str
    season_id: str
    competition_name: str
    appearances: StatValue = Field(default_factory=StatValue)
    goals: StatValue = Field(default_factory=StatValue)

# Additional placeholder models omitted for brevity

