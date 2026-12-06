"""Research extracts: a leakage-free match modelling table and network edge lists.

Everything here is computed from the published tables only. Pre-match features
use information from strictly earlier dates, or facts fixed before kick-off
(competition, venue, opponent, ownership period, manager in charge, starting XI,
named captain). Outcome columns are kept, prefixed ``target_``, so the table can
be used directly; never use them as features.

Form, head-to-head and manager records count official matches only
(``counts_as_competitive`` = true), matching the project rule that only official
matches count toward records. Rest days and career appearance counts use every
played match, because fatigue and experience do not depend on a match's status.
"""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import date
from itertools import combinations

import pandas as pd

FORM_WINDOWS = (5, 10)
POINTS = {"win": 3, "draw": 1, "loss": 0}


def _parse_date(text: str) -> date | None:
    """ISO day dates parse; a bare year (one 1898 match) becomes 1 January, flagged by granularity."""
    if not text:
        return None
    if len(text) == 4 and text.isdigit():
        return date(int(text), 1, 1)
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def _mean(values):
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 3) if values else None


def _form(history: deque, n: int) -> dict:
    """Summary of the last n official results (most recent last)."""
    recent = list(history)[-n:]
    out = {f"form{n}_matches": len(recent)}
    if not recent:
        for key in ("wins", "draws", "losses", "ppg", "goals_for_avg", "goals_against_avg"):
            out[f"form{n}_{key}"] = None
        return out
    res = [r for r, _, _ in recent]
    gf = [g for _, g, _ in recent if g is not None]
    ga = [g for _, _, g in recent if g is not None]
    out[f"form{n}_wins"] = res.count("win")
    out[f"form{n}_draws"] = res.count("draw")
    out[f"form{n}_losses"] = res.count("loss")
    out[f"form{n}_ppg"] = round(sum(POINTS[r] for r in res) / len(res), 3)
    out[f"form{n}_goals_for_avg"] = round(sum(gf) / len(gf), 3) if gf else None
    out[f"form{n}_goals_against_avg"] = round(sum(ga) / len(ga), 3) if ga else None
    return out


def _int(text: str):
    return int(text) if text not in ("", None) and text.lstrip("-").isdigit() else None


def build(t: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    matches = t["mufc_matches"].copy()
    apps = t["mufc_match_appearances"]
    staff_links = t["mufc_match_staff"]
    captains = t["mufc_match_captains"].set_index("match_id")
    comps = t["competitions"].set_index("competition_code")
    opps = t["mufc_opponents"].drop_duplicates("opponent_id").set_index("opponent_id")
    periods = t["mufc_ownership_periods"].set_index("ownership_period_id")
    players = t["mufc_players"].set_index("canonical_player_id")
    staff = t["mufc_staff"].set_index("staff_id")

    matches["mdate"] = matches["match_date"].map(_parse_date)
    matches = matches.sort_values(["mdate", "match_id"], kind="stable").reset_index(drop=True)
    match_date = dict(zip(matches.match_id, matches.mdate))
    official = dict(zip(matches.match_id, matches.counts_as_competitive == "true"))
    season_of = dict(zip(matches.match_id, matches.season_id))

    in_charge = staff_links[staff_links.in_charge_of_team == "true"]
    manager_of = {
        r.match_id: (r.staff_id, r.role_code, r.link_basis) for r in in_charge.itertuples(index=False)
    }

    dob = {}
    for pid, text in players["date_of_birth"].items():
        d = _parse_date(text) if len(text) == 10 else None
        if d:
            dob[pid] = d

    starters = defaultdict(list)
    lineup = defaultdict(list)
    for r in apps.itertuples(index=False):
        lineup[r.match_id].append((r.canonical_player_id, r.role, _int(r.goals) or 0))
        if r.role == "starter":
            starters[r.match_id].append(r.canonical_player_id)

    # Running state, updated only after every match on a date has been featurised.
    form_hist: deque = deque(maxlen=max(FORM_WINDOWS))
    season_hist = defaultdict(list)          # season -> [(result, gf, ga)] official
    h2h = defaultdict(list)                  # opponent_id -> [(date, result)] official
    mgr_hist = defaultdict(list)             # staff_id -> [result] official
    mgr_all = defaultdict(int)               # staff_id -> matches in charge, any category
    last_played: date | None = None
    last_official: date | None = None
    p_apps = defaultdict(int)
    p_goals = defaultdict(int)

    rows = []
    for _, group in matches.groupby("mdate", sort=True, dropna=False):
        day_rows = []
        for m in group.itertuples(index=False):
            d = m.mdate
            opp = m.opponent_id
            comp = comps.loc[m.competition_code] if m.competition_code in comps.index else None
            period = periods.loc[m.ownership_period_id] if m.ownership_period_id in periods.index else None
            mgr = manager_of.get(m.match_id)
            cap = captains.loc[m.match_id] if m.match_id in captains.index else None
            xi = starters.get(m.match_id, [])
            ages = [(d - dob[p]).days / 365.25 for p in xi if p in dob and d]
            prior = [p_apps[p] for p in xi]
            meet = h2h.get(opp, [])
            row = {
                "match_id": m.match_id,
                "match_date": m.match_date,
                "match_date_granularity": m.match_date_granularity,
                "season_id": m.season_id,
                "year": d.year if d else None,
                "month": d.month if d and m.match_date_granularity == "day" else None,
                "day_of_week": d.isoweekday() if d and m.match_date_granularity == "day" else None,
                "match_category": m.match_category,
                "counts_as_competitive": m.counts_as_competitive,
                "match_status": m.match_status,
                "competition_code": m.competition_code,
                "competition_category": comp["competition_category"] if comp is not None else None,
                "competition_scope": comp["competition_scope"] if comp is not None else None,
                "raw_round_name": m.raw_round_name,
                "club_name_at_time": m.club_name_at_time,
                "venue_type": m.venue_type,
                "ground_name": m.ground_name,
                "opponent_id": opp,
                "opponent_country": opps.loc[opp, "country"] if opp in opps.index else None,
                "opponent_team_level": opps.loc[opp, "team_level"] if opp in opps.index else None,
                "ownership_period_id": m.ownership_period_id,
                "ownership_era": period["ownership_era"] if period is not None else None,
                "ownership_structure": period["ownership_structure"] if period is not None else None,
                "manager_staff_id": mgr[0] if mgr else None,
                "manager_role_code": mgr[1] if mgr else None,
                "manager_link_basis": mgr[2] if mgr else None,
                "manager_prior_matches": mgr_all[mgr[0]] if mgr else None,
                "manager_prior_official_matches": len(mgr_hist[mgr[0]]) if mgr else None,
                "manager_prior_official_ppg": (
                    round(sum(POINTS[r] for r in mgr_hist[mgr[0]]) / len(mgr_hist[mgr[0]]), 3)
                    if mgr and mgr_hist[mgr[0]] else None),
                "days_since_last_match": (d - last_played).days if d and last_played else None,
                "days_since_last_official_match": (d - last_official).days if d and last_official else None,
                "season_prior_official_matches": len(season_hist[m.season_id]),
                "season_prior_official_ppg": (
                    round(sum(POINTS[r] for r, _, _ in season_hist[m.season_id])
                          / len(season_hist[m.season_id]), 3) if season_hist[m.season_id] else None),
                "season_prior_goal_difference": (
                    sum((gf or 0) - (ga or 0) for _, gf, ga in season_hist[m.season_id])
                    if season_hist[m.season_id] else None),
            }
            for n in FORM_WINDOWS:
                row.update(_form(form_hist, n))
            row.update({
                "h2h_prior_official_matches": len(meet),
                "h2h_prior_wins": sum(r == "win" for _, r in meet) if meet else None,
                "h2h_prior_draws": sum(r == "draw" for _, r in meet) if meet else None,
                "h2h_prior_losses": sum(r == "loss" for _, r in meet) if meet else None,
                "h2h_last_result": meet[-1][1] if meet else None,
                "h2h_days_since_last_meeting": (d - meet[-1][0]).days if meet and d else None,
                "lineup_available": bool(xi),
                "starters_listed": len(xi) if xi else None,
                "starters_with_birth_date": len(ages) if xi else None,
                "starters_mean_age_years": round(sum(ages) / len(ages), 2) if ages else None,
                "starters_mean_prior_appearances": _mean(prior) if xi else None,
                "starters_total_prior_appearances": sum(prior) if xi else None,
                "starters_debutants": sum(1 for p in prior if p == 0) if xi else None,
                "starters_total_prior_goals": sum(p_goals[p] for p in xi) if xi else None,
                "captain_player_id": (cap["captain_player_id"] or None) if cap is not None else None,
                "captain_status": cap["captain_status"] if cap is not None else None,
                "season_captain_in_xi_player_id": (
                    cap["derived_captain_player_id"] or None
                    if cap is not None and cap["derived_captain_basis"] == "season_captain_started"
                    else None),
                # Outcomes: never use as features.
                "target_result": m.result or None,
                "target_points_3pt": POINTS.get(m.result),
                "target_mufc_goals": _int(m.mufc_goals),
                "target_opponent_goals": _int(m.opponent_goals),
                "target_goal_difference": (
                    _int(m.mufc_goals) - _int(m.opponent_goals)
                    if _int(m.mufc_goals) is not None and _int(m.opponent_goals) is not None else None),
                "target_decided_by": m.decided_by or None,
            })
            day_rows.append(row)
        rows.extend(day_rows)

        # Update state with this date's matches.
        for m in group.itertuples(index=False):
            if m.match_status != "played" or m.result == "":
                continue
            d = m.mdate
            gf, ga = _int(m.mufc_goals), _int(m.opponent_goals)
            mgr = manager_of.get(m.match_id)
            if m.match_date_granularity == "day":
                last_played = d
            if mgr:
                mgr_all[mgr[0]] += 1
            if official[m.match_id]:
                form_hist.append((m.result, gf, ga))
                season_hist[m.season_id].append((m.result, gf, ga))
                h2h[m.opponent_id].append((d, m.result))
                if mgr:
                    mgr_hist[mgr[0]].append(m.result)
                if m.match_date_granularity == "day":
                    last_official = d
            for pid, _, goals in lineup.get(m.match_id, []):
                p_apps[pid] += 1
                p_goals[pid] += goals

    model = pd.DataFrame(rows)

    # Player co-appearance edges (undirected, player_id_a < player_id_b).
    edges = {}
    for mid, members in lineup.items():
        ids = sorted({p for p, _, _ in members})
        started = {p for p, role, _ in members if role == "starter"}
        d = match_date.get(mid)
        for a, b in combinations(ids, 2):
            e = edges.get((a, b))
            if e is None:
                e = edges[(a, b)] = {"n": 0, "starts": 0, "official": 0, "first": d, "last": d, "seasons": set()}
            e["n"] += 1
            e["starts"] += a in started and b in started
            e["official"] += official.get(mid, False)
            e["seasons"].add(season_of.get(mid))
            if d and (e["first"] is None or d < e["first"]):
                e["first"] = d
            if d and (e["last"] is None or d > e["last"]):
                e["last"] = d
    co = pd.DataFrame([
        {"player_id_a": a, "player_id_b": b, "matches_together": e["n"],
         "official_matches_together": e["official"], "both_started": e["starts"],
         "seasons_together": len(e["seasons"]),
         "first_match_date": e["first"].isoformat() if e["first"] else None,
         "last_match_date": e["last"].isoformat() if e["last"] else None}
        for (a, b), e in sorted(edges.items())
    ])

    # Player-manager edges: a player appeared in a match where that person was in charge.
    pm = {}
    for mid, members in lineup.items():
        mgr = manager_of.get(mid)
        if not mgr:
            continue
        d = match_date.get(mid)
        for pid, role, goals in members:
            e = pm.get((pid, mgr[0]))
            if e is None:
                e = pm[(pid, mgr[0])] = {"n": 0, "starts": 0, "goals": 0, "official": 0, "first": d, "last": d}
            e["n"] += 1
            e["starts"] += role == "starter"
            e["goals"] += goals
            e["official"] += official.get(mid, False)
            if d and d < e["first"]:
                e["first"] = d
            if d and d > e["last"]:
                e["last"] = d
    pmdf = pd.DataFrame([
        {"canonical_player_id": p, "staff_id": s, "appearances": e["n"],
         "official_appearances": e["official"], "starts": e["starts"], "goals": e["goals"],
         "first_match_date": e["first"].isoformat() if e["first"] else None,
         "last_match_date": e["last"].isoformat() if e["last"] else None}
        for (p, s), e in sorted(pm.items())
    ])

    # Node tables.
    app_count = apps.groupby("canonical_player_id").size()
    node_cols = [
        "canonical_player_id", "display_name", "player_scope", "position_group", "primary_position",
        "nationality", "date_of_birth", "mufc_first_season", "mufc_last_season",
        "mufc_academy_graduate", "player_record_status"]
    # player_scope (official / wartime_only) arrives with the wartime guest-player build.
    pnodes = t["mufc_players"][[c for c in node_cols if c in t["mufc_players"].columns]].copy()
    pnodes["match_appearances_in_line_ups"] = (
        pnodes.canonical_player_id.map(app_count).fillna(0).astype(int))
    mcount = in_charge.groupby("staff_id").size()
    mnodes = staff.loc[sorted(set(in_charge.staff_id))].reset_index()[
        ["staff_id", "full_name", "known_as", "canonical_player_id"]].copy()
    mnodes["matches_in_charge"] = mnodes.staff_id.map(mcount).astype(int)
    first_last = (in_charge.assign(d=in_charge.match_id.map(match_date))
                  .groupby("staff_id").d.agg(["min", "max"]))
    mnodes["first_match_date"] = mnodes.staff_id.map(first_last["min"]).map(lambda x: x.isoformat())
    mnodes["last_match_date"] = mnodes.staff_id.map(first_last["max"]).map(lambda x: x.isoformat())

    # Counts stay integers even where some rows are blank; only rates and means are decimals.
    for df in (model, co, pmdf):
        for c in df.columns:
            if df[c].dtype.kind == "f" and not any(k in c for k in ("ppg", "avg", "mean")):
                df[c] = df[c].astype("Int64")

    return {
        "match_model": model,
        "player_coappearance_edges": co,
        "player_manager_edges": pmdf,
        "player_nodes": pnodes,
        "manager_nodes": mnodes,
    }
