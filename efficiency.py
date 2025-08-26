# -*- coding: utf-8 -*-
"""
Created on Fri Aug 15 16:02:06 2025

@author: david
"""
"""Derive Efficiency table based on TIS (identity efficiency=1 for now).

This step pairs each tech/input combination with a demand output and a
unit efficiency; it mainly wires the schema together for later detail.
"""

from typing import Dict
import pandas as pd


def _map_tech_to_demand(tech_val: str) -> str | None:
    """Map a technology code (e.g., ``I_CON``) to a demand commodity code.

    Returns
    -------
    str or None
        The corresponding demand commodity (e.g., ``I_d_con``) or ``None``
        if the input is malformed.
    """
    parts = tech_val.split("_", 1)
    if len(parts) == 2:
        prefix, name = parts
        return f"{prefix}_d_{name.lower()}"
    return None


def add_efficiency_from_tis(comb_dict: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Materialize Efficiency rows from LimitTechInputSplitAnnual.

    Parameters
    ----------
    comb_dict
        Registry with at least ``Efficiency`` and ``LimitTechInputSplitAnnual``.

    Returns
    -------
    dict
        Updated registry with a fully-populated ``Efficiency`` table.
    """
    eff_df = comb_dict["Efficiency"].copy()
    tis = comb_dict["LimitTechInputSplitAnnual"][["region", "input_comm", "tech", "period", "data_id"]].copy()

    # Column-wise assignment keeps order stable and avoids index surprises
    eff_df["region"] = tis["region"].values
    eff_df["input_comm"] = tis["input_comm"].values
    eff_df["tech"] = tis["tech"].values
    eff_df["vintage"] = tis["period"].values
    eff_df["output_comm"] = eff_df["tech"].map(_map_tech_to_demand)

    # Use identity efficiencies for now
    eff_df["efficiency"] = 1.0
    eff_df["notes"] = (
        "All technologies assumed to have unit efficiency; commodities from NRCan Comp DB"
    )
    eff_df["data_source"] = "[I1]"
    eff_df["data_id"] = tis["data_id"].values

    # Data-quality placeholders
    eff_df["dq_cred"] = ""
    eff_df["dq_geog"] = ""
    eff_df["dq_struc"] = ""
    eff_df["dq_tech"] = ""
    eff_df["dq_time"] = ""

    comb_dict["Efficiency"] = eff_df
    return comb_dict