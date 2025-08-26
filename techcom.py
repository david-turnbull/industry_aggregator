# -*- coding: utf-8 -*-
"""
Created on Fri Aug 15 08:34:22 2025

@author: david
"""

"""Construct Technology and Commodity dimension tables.

This module turns static lists into dimension rows and returns the
``demand_com_list`` used by other stages.
"""

from typing import Dict, List, Tuple
import pandas as pd


def build_technology_and_commodities(
    comb_dict: Dict[str, pd.DataFrame],
    *,
    sector_abv: str,
    sector_list: List[str],
    sector_list_ex: List[str],
    commodity_list: List[str],
    commodity_list_ex: List[str],
    id_dict: Dict[str, str],
) -> Tuple[Dict[str, pd.DataFrame], List[str]]:
    """Populate Technology and Commodity tables and return demand list.

    Parameters
    ----------
    comb_dict
        Registry of output DataFrames keyed by table name.
    sector_abv, sector_list, sector_list_ex
        Sector codes and human-readable titles.
    commodity_list, commodity_list_ex
        Commodity codes and titles.
    id_dict
        Dataset IDs by province and 'CAN'.

    Returns
    -------
    tuple
        Updated ``comb_dict`` and ``demand_com_list``.
    """
    # Technology table rows
    tech_rows = []
    for i, sec in enumerate(sector_list):
        tech = sector_abv + sec
        desc = f"Generic technology representing {sector_list_ex[i]} industry"
        tech_rows.append([tech, "p", "industrial", "", "", 0, 1, 0, 0, 0, 0, 0, 0, desc, id_dict["CAN"]])

    tech_df = pd.DataFrame(tech_rows, columns=comb_dict["Technology"].columns)
    comb_dict["Technology"] = pd.concat([comb_dict["Technology"], tech_df], ignore_index=True)

    # Commodities (activity + demands)
    demand_com_list = ["D_" + sec for sec in sector_list]
    com_list = commodity_list + demand_com_list
    desc_list = commodity_list_ex + sector_list_ex

    com_rows = []
    for i, name in enumerate(com_list):
        com = sector_abv + name.lower()
        if name.lower().startswith("d_"):
            flag = "d"
            desc = f"Demand for the {desc_list[i]} sector"
        else:
            flag = "a"
            desc = f"Represents {desc_list[i]} in the industrial sector"
        com_rows.append([com, flag, desc, id_dict["CAN"]])

    com_df = pd.DataFrame(com_rows, columns=comb_dict["Commodity"].columns)
    comb_dict["Commodity"] = pd.concat([comb_dict["Commodity"], com_df], ignore_index=True)

    return comb_dict, demand_com_list