# -*- coding: utf-8 -*-
"""
Created on Fri Aug 15 14:21:58 2025

@author: david
"""
"""Compute Demand and ExistingCapacity using NRCan + CER GDP scaling.

Two phases:
1) Build year-over-year GDP scalers from CER EF macro indicators.
2) Apply scalers to NRCan baseline demand where applicable.
"""

from typing import Dict, List
import pandas as pd


def _gdp_scalers(pop_df: pd.DataFrame, periods: List[int]) -> Dict[int, float]:
    """Create GDP growth ratios for the requested periods.

    Parameters
    ----------
    pop_df
        CER macro indicators DataFrame.
    periods
        Model years in ascending order.

    Returns
    -------
    dict
        Mapping ``{year: scale}`` where first year maps to ``1.0`` and
        subsequent years map to ``value(year)/value(previous_year)``.
    """
    df = pop_df.copy()
    df = df[df["Year"].isin(periods)]
    df = df[df["Variable"] == "Real Gross Domestic Product ($2012 Millions)"]
    df = df[df["Scenario"] == "Global Net-zero"].reset_index(drop=True)

    scalers: Dict[int, float] = {}
    prev_val: float | None = None
    for year, val in zip(df["Year"], df["Value"]):
        if prev_val is None:
            scalers[year] = 1.0
        else:
            scalers[year] = float(val) / float(prev_val) if prev_val else 1.0
        prev_val = float(val)
    return scalers


def add_demand_and_capacity(
    comb_dict: Dict[str, pd.DataFrame],
    *,
    loaded_df: Dict[str, Dict[int, pd.DataFrame]],
    pop_df: pd.DataFrame,
    province_list: List[str],
    sector_abv: str,
    demand_com_list: List[str],
    sector_list: List[str],
    periods: List[int],
    id_dict: Dict[str, str],
) -> Dict[str, pd.DataFrame]:
    """Append rows to ``Demand`` and ``ExistingCapacity`` tables.

    Parameters
    ----------
    comb_dict
        Output registry (mutated in-place).
    loaded_df
        NRCan nested mapping from :func:`data_scraper.build_loaded_df`.
    province_list, sector_abv, demand_com_list, sector_list, periods, id_dict
        Domain parameters and metadata.

    Returns
    -------
    dict
        Updated registry with demand & capacity rows appended.
    """
    scalers = _gdp_scalers(pop_df, periods)

    # Helper to pull a vertical slice for a given year column
    def _extract_values(year_col: str) -> Dict[str, Dict[str, float]]:
        result: Dict[str, Dict[str, float]] = {p: {} for p in province_list}
        for prov in province_list:
            if prov != 'BC':
                df = loaded_df[prov][2]
            else: 
                df = loaded_df['BCT'][2]
            # Map demand_com_list order to rows starting at index 2 (as in original)
            for i, dem in enumerate(demand_com_list, start=2):
                try:
                    result[prov][dem] = df[year_col][i]
                except Exception:
                    result[prov][dem] = 0.0
        return result

    baseline_vals = _extract_values("2022")
    prev_vals = _extract_values("2021")

    # Demand table
    demand_rows = []
    for prov in province_list:
        for year in periods:
            for dem in demand_com_list:
                if year == min(periods) + 0:  # keep semantics explicit
                    val = baseline_vals[prov].get(dem, 0.0)
                    notes = "Value from NRCan Comprehensive Energy Database (latest available)"
                    src = "[I1]"
                else:
                    base = float(baseline_vals[prov].get(dem, 0.0))
                    val = base * float(scalers.get(year, 1.0))
                    notes = "Scaled by GDP growth from CER CEF"
                    src = "[I1][I2]"
                demand_rows.append([
                    prov,
                    year,
                    (sector_abv + dem.lower()),
                    val,
                    "PJ",
                    notes,
                    src,
                    1, 1, 2, 3, 2,
                    id_dict[prov],
                ])

    demand_df = pd.DataFrame(demand_rows, columns=comb_dict["Demand"].columns)
    comb_dict["Demand"] = pd.concat([comb_dict["Demand"], demand_df], ignore_index=True)

    # ExistingCapacity from previous period (e.g., 2021)
    cap_rows = []
    for prov in province_list:
        for sec in sector_list:
            dem_key = "D_" + sec
            val = prev_vals[prov].get(dem_key, 0.0)
            cap_rows.append([
                prov,
                sector_abv + sec,
                periods[0] - 4,  # 2021 in your original data; keep explicit offset
                val,
                "PJ",
                "Existing capacity from NRCan, previous period",
                "[I1]",
                1, 1, 2, 3, 2,
                id_dict[prov],
            ])

    cap_df = pd.DataFrame(cap_rows, columns=comb_dict["ExistingCapacity"].columns)
    comb_dict["ExistingCapacity"] = pd.concat([comb_dict["ExistingCapacity"], cap_df], ignore_index=True)

    return comb_dict