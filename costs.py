# -*- coding: utf-8 -*-
"""
Created on Fri Aug 15 12:33:38 2025

@author: david
"""
"""Populate CostInvest table with initial placeholder values.

At present this stage adds a nominal cost for each tech at the first
model period to ensure feasibility and schema completeness. Replace with
real data as it becomes available.
"""


from typing import Dict, List
import pandas as pd


def add_initial_cost_invest(
    comb_dict: Dict[str, pd.DataFrame],
    *,
    province_list: List[str],
    sector_abv: str,
    sector_list: List[str],
    config: dict,
    id_dict: Dict[str, str],
) -> Dict[str, pd.DataFrame]:
    """Append nominal investment costs per province/tech at first period.

    Parameters
    ----------
    comb_dict
        Output registry (tables -> DataFrames).
    province_list, sector_abv, sector_list
        Geography and technology lists.
    config
        Must include ``periods``.
    id_dict
        Dataset IDs by province.

    Returns
    -------
    dict
        Updated ``comb_dict`` with CostInvest rows appended.
    """
    rows = []
    first_period = min(config["periods"])  # e.g., 2025
    for province in province_list:
        for sec in sector_list:
            tech = sector_abv + sec
            rows.append([
                province,           # region
                tech,               # tech
                first_period,       # vintage
                0.1,                # cost (placeholder)
                "M$/PJ",            # units
                "Arbitrary amount for first time period",  # notes
                "", "", "", "", "", "",  # dq fields
                id_dict[province],
            ])

    cost_df = pd.DataFrame(rows, columns=comb_dict["CostInvest"].columns)
    comb_dict["CostInvest"] = pd.concat([comb_dict["CostInvest"], cost_df], ignore_index=True)
    return comb_dict