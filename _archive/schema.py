from datetime import date
from typing import Optional, List
from pydantic import BaseModel, Field, validator, root_validator
from pydantic.config import ConfigDict

# Configuration for all Pydantic models
model_config = ConfigDict(
    alias_generator=None,
    populate_by_name=True,
    str_strip_whitespace=True,
    validate_assignment=True,
)

class PlayerProfile(BaseModel):
    model_config = model_config
    
    name: str
    full_legal_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    place_of_birth: Optional[str] = None
    nationality: Optional[str] = None
    primary_position: Optional[str] = None
    secondary_positions: Optional[List[str]] = None
    preferred_foot: Optional[str] = None
    height: Optional[int] = None  # in cm
    era_at_united: Optional[str] = None  # e.g., "1990s"
    youth_academy_status: Optional[bool] = None

class SeasonalStatRecord(BaseModel):
    model_config = model_config
    
    season: str  # e.g., "1998-99"
    competition_type: str  # e.g., "Premier League", "FA Cup"
    
    appearances: Optional[int] = None
    starts: Optional[int] = None
    substitute_in: Optional[int] = None
    total_mins: Optional[str] = None  # Raw string to be cleaned
    
    goals: Optional[int] = None
    assists: Optional[int] = None
    clean_sheets: Optional[int] = None
    
    yellow_cards: Optional[int] = None
    second_yellow_reds: Optional[int] = None
    straight_reds: Optional[int] = None
    
    penalty_goals: Optional[int] = None
    own_goals: Optional[int] = None
    
    # Computed properties
    @property
    def total_red_cards(self) -> int:
        return (self.second_yellow_reds or 0) + (self.straight_reds or 0)
    
    @property
    def calculated_starts(self) -> Optional[int]:
        if self.appearances is not None and self.substitute_in is not None:
            return self.appearances - self.substitute_in
        return None
    
    # Validators
    @validator('total_mins', pre=True)
    def clean_total_mins(cls, v):
        if v is None or v == '':
            return None
        # Remove commas, spaces and convert to int
        cleaned = ''.join(filter(str.isdigit, str(v)))
        try:
            return int(cleaned) if cleaned else None
        except ValueError:
            return None

class CareerSummary(BaseModel):
    model_config = model_config
    
    total_competitive_appearances: Optional[int] = None
    total_starts: Optional[int] = None
    total_sub_appearances: Optional[int] = None
    total_minutes_played: Optional[int] = None
    total_goals: Optional[int] = None
    total_assists: Optional[int] = None
    total_clean_sheets: Optional[int] = None
    
    yellow_cards: Optional[int] = None
    second_yellow_reds: Optional[int] = None
    straight_reds: Optional[int] = None
    
    penalty_goals: Optional[int] = None
    own_goals: Optional[int] = None
    
    # Computed properties
    @property
    def total_red_cards(self) -> int:
        return (self.second_yellow_reds or 0) + (self.straight_reds or 0)