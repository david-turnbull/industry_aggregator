# -*- coding: utf-8 -*-
"""
Created on Fri Aug 15 14:12:38 2025

@author: david
"""
"""Compute ``LimitTechInputSplitAnnual`` (TIS) from NRCan tables.

This stage converts provincial energy-use shares by commodity into
normalized inputs per technology. Unknown values are evenly imputed;
if totals exceed 100%, the smallest known share is trimmed to fit.
"""

from typing import Dict, List
import pandas as pd

# Map sectors to NRCan table numbers and commodities to column indices
SECTOR_TABLE_MAP = {
    "CON": 3, "PULP": 4, "SMELT": 5, "REFINING": 6, "CEMENT": 7,
    "CHEM": 8, "STEEL": 9, "OTH_MAN": 10, "FOR": 11, "MINING": 12,
}

COMMODITY_COL_MAP = {
    "elc": 13, "ng": 14, "dsl": 15, "hfo": 16, "pcoke": 17,
    "ngl": 18, "coal": 19, "coke": 20, "wood": 21, "oth": 22,
}


def _normalize_tis(values: List[float | str]) -> List[float]:
    """Normalize share list to sum to 1.0 with NA handling.

    Parameters
    ----------
    values
        List of floats or the literal string ``"na"`` for missing shares.

    Returns
    -------
    list of float
        Normalized shares that exactly (or very nearly) sum to 1.0.
    """
    floats = [v for v in values if isinstance(v, float)]
    na_count = sum(v in {"na"} for v in values)
    total_known = sum(floats)

    # Clamp sums > 1.0 by trimming the smallest known share
    if total_known > 1.0 and floats:
        excess = round(total_known - 1.0, 6)
        min_val = min(floats)
        min_idx = values.index(min_val)
        values[min_idx] = max(0.0, round(min_val - excess, 6))
        floats = [v for v in values if isinstance(v, float)]
        total_known = sum(floats)

    # Evenly distribute remainder over NA buckets
    if na_count:
        missing = max(0.0, 1.0 - total_known)
        fill = round(missing / na_count, 6)
        values = [fill if v == "na" else v for v in values]

    return [float(v) for v in values]


def build_limit_tech_input_split_annual(
    comb_dict: Dict[str, pd.DataFrame],
    *,
    loaded_df: Dict[str, Dict[int, pd.DataFrame]],
    province_list: List[str],
    sector_list: List[str],
    sector_abv: str,
    periods: List[int],
    id_dict: Dict[str, str],
) -> Dict[str, pd.DataFrame]:
    """Append normalized input splits per tech/period/province.

    Parameters
    ----------
    comb_dict
        Output registry to mutate.
    loaded_df
        Nested mapping from :func:`data_scraper.build_loaded_df`.
    province_list, sector_list, sector_abv, periods, id_dict
        Domain parameters and metadata.

    Returns
    -------
    dict
        Updated ``comb_dict`` with appended TIS rows.
    """
    rows = []

    for province in province_list:
        for period in periods:
            for sec in sector_list:
                table_no = SECTOR_TABLE_MAP.get(sec)
                if table_no is None:
                    continue
                if province == 'BC':
                    df = loaded_df['BCT'][table_no]
                else:
                    df = loaded_df[province][table_no]

                # Extract raw values by commodity for column '2022' (fallback to last column)
                raw_vals = []
                coms = []
                for com, col_idx in COMMODITY_COL_MAP.items():
                    val = df.loc[:, "2022"].iloc[col_idx - 1] if "2022" in df.columns else df.iloc[col_idx - 1, -1]
                    if val in ("n.a.", "X"):
                        raw_vals.append("na")
                    elif val == "0.0":
                        # Skip explicit zeros entirely
                        continue
                    else:
                        try:
                            raw_vals.append(round(float(val) / 100.0, 6))
                        except Exception:
                            raw_vals.append("na")
                    coms.append(com)

                if not raw_vals:
                    # No usable data for this tech
                    continue

                norm_vals = _normalize_tis(raw_vals)

                for com, final_val in zip(coms, norm_vals):
                    rows.append([
                        province,                 # region
                        period,                   # period
                        com,                      # input_comm
                        sector_abv + sec,         # tech
                        "e",                      # mode
                        final_val,                # value
                        (
                            "Calculated from NRCan comprehensive DB; 'n.a.' split evenly; "
                            "if total > 100%, smallest share trimmed."
                        ),
                        "[I1]",                   # data_source
                        2, 1, 2, 3, 3,            # data quality
                        id_dict[province],        # data_id
                    ])

    tis_df = pd.DataFrame(rows, columns=comb_dict["LimitTechInputSplitAnnual"].columns)
    comb_dict["LimitTechInputSplitAnnual"] = pd.concat([comb_dict["LimitTechInputSplitAnnual"], tis_df], ignore_index=True)
    return comb_dict