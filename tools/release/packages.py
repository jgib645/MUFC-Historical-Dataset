"""Which published table goes in which themed package, with its primary key.

Every CSV in ``data/published/`` and ``data/review/`` must be listed here. The
build stops if a new CSV appears that is not, so a table added by another
build (for example new wartime player records) is never silently left out of
the release. Add it to the right package and rerun.

A primary key is checked for uniqueness at build time. An empty key means the
table has no single-row identity (it is a list of observations).
"""

PACKAGES = {
    "matches": {
        "title": "Matches and results",
        "description": "Every Newton Heath and Manchester United first-team match, with line-ups, "
        "staff in charge, captains, winning goals and assists.",
        "tables": {
            "mufc_matches": ["match_id"],
            "mufc_match_appearances": ["match_id", "canonical_player_id"],
            "mufc_match_staff": ["match_id", "staff_id", "role_code"],
            "mufc_match_captains": ["match_id"],
            "mufc_match_winning_goals": ["match_id"],
            "mufc_goal_assists": ["goal_assist_id"],
            "mufc_assist_coverage": ["season_id"],
            "mufc_wartime_scorers": [],
            "mufc_player_of_the_match": ["potm_record_id"],
            "mufc_opponents": ["opponent_name"],  # one row per name; opponent_id groups renamed clubs
        },
    },
    "players": {
        "title": "Players",
        "description": "Player identity, season and competition statistics, honours, finals, "
        "captaincy, international careers, transfers, wages and individual awards.",
        "tables": {
            "mufc_players": ["canonical_player_id"],
            "mufc_wartime_players": ["canonical_player_id"],
            "player_source_identities": [],
            "mufc_competition_stats": ["canonical_player_id", "season_id", "competition_code"],
            "mufc_seasonal_stats": ["canonical_player_id", "season_id"],
            "mufc_seasonal_breakdown": [
                "canonical_player_id", "season_id", "competition_scope", "competition_category"],
            "mufc_squad_membership": ["canonical_player_id", "season_id"],
            "mufc_seasonal_captaincy": ["canonical_player_id", "season_id"],
            "mufc_honors": ["canonical_player_id", "competition_code", "season_id"],
            "mufc_finals": ["canonical_player_id", "competition_code", "season_id", "final_match_marker"],
            "international_careers": ["canonical_player_id", "nation_code"],
            "mufc_historical_notes": ["note_id"],
            "mufc_player_transfers": ["transfer_id"],
            "mufc_player_wages": ["wage_record_id"],
            "mufc_player_winning_goals": [],
            "mufc_assist_totals_reported": ["claim_id"],
            "mufc_individual_awards": ["award_record_id"],
            "mufc_award_types": ["award_id"],
            "mufc_award_coverage": ["award_id", "season_id"],
            "external_player_season_stats": [],
            "early_season_player_totals": [],
        },
    },
    "staff": {
        "title": "Staff and management",
        "description": "Managers, coaches and executives, their roles and dated tenures.",
        "tables": {
            "mufc_staff": ["staff_id"],
            "mufc_staff_tenures": ["tenure_id"],
            "staff_roles": ["role_code"],
        },
    },
    "ownership_finance": {
        "title": "Ownership and finance",
        "description": "Owners, shareholdings, ownership periods, investment and debt events, "
        "annual debt figures, share listings, share capital, prices, market value, dividends "
        "and payouts to owners (GBP, nominal).",
        "tables": {
            "mufc_ownership_periods": ["ownership_period_id"],
            "mufc_owners": ["owner_id"],
            "mufc_ownership_stakes": ["stake_id"],
            "mufc_finance_events": ["event_id"],
            "mufc_club_finances": ["fiscal_year_id", "reporting_entity"],
            "mufc_share_listings": ["listing_id"],
            "mufc_share_capital": ["share_capital_id"],
            "mufc_share_prices": ["price_obs_id"],
            "mufc_market_value": ["market_value_id"],
            "mufc_dividends": ["dividend_id"],
            "mufc_share_transactions": ["share_txn_id"],
            "mufc_owner_payouts": ["payout_id"],
            "mufc_fiscal_year_equity": ["fiscal_year_id"],
        },
    },
    "club_history": {
        "title": "Club history",
        "description": "Club names, seasons, grounds, competition progress and dated club events.",
        "tables": {
            "mufc_seasons": ["season_id"],
            "mufc_competition_progress": ["season_id", "competition_code"],
            "mufc_club_identities": ["identity_code"],
            "mufc_club_events": ["event_id"],
            "mufc_club_event_players": ["event_id", "canonical_player_id", "involvement_code"],
            "grounds": ["ground_code"],
            "ground_names": [],
            "mufc_home_grounds": [],
        },
    },
    "reference": {
        "title": "Reference lists",
        "description": "Lookup tables for competition, nation and team codes.",
        "tables": {
            "competitions": ["competition_code"],
            "nations": ["nation_code"],
            "teams": ["team_code"],
        },
    },
    "provenance": {
        "title": "Provenance and review",
        "description": "Source observation register, cross-source comparisons and open review lists.",
        "tables": {
            "sources": ["observation_id"],
            "early_matches_overlap": ["match_id"],
            "wartime_matches_overlap": ["match_id"],
            # From data/review/
            "captaincy_conflicts": [],
            "death_date_conflicts": [],
            "match_date_conflicts": [],
            "wiki_comparison": [],
        },
    },
}

# Tables from builds still under review; skipped with a note when absent.
OPTIONAL_TABLES = {"mufc_wartime_players"}

# Tables built by tools/release/research.py (package "research").
RESEARCH_TABLES = {
    "match_model": ["match_id"],
    "player_coappearance_edges": ["player_id_a", "player_id_b"],
    "player_manager_edges": ["canonical_player_id", "staff_id"],
    "player_nodes": ["canonical_player_id"],
    "manager_nodes": ["staff_id"],
}

RESEARCH_PACKAGE = {
    "title": "Research extracts",
    "description": "Ready-made tables for modelling and network analysis, built from the packages above.",
}
