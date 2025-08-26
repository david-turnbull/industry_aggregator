# -*- coding: utf-8 -*-
"""
Created on Sun Aug 17 13:04:16 2025

@author: david
"""
"""Add DataSet and DataSource metadata tables.

Centralizes final metadata population so downstream consumers can rely on
consistent provenance and status details.
"""

from typing import Dict, List
import pandas as pd


def add_metadata(
    comb_dict: Dict[str, pd.DataFrame],
    *,
    province_list: List[str],
    id_dict: Dict[str, str],
    config: dict,
) -> Dict[str, pd.DataFrame]:
    """Append dataset and datasource rows.

    Parameters
    ----------
    comb_dict
        Output registry.
    province_list, id_dict, config
        Domain metadata and versioning.

    Returns
    -------
    dict
        Updated registry with ``DataSet`` and ``DataSource`` rows.
    """
    # DataSet
    ds_rows = []
    for prov in province_list:
        ds_rows.append([
            id_dict[prov],
            f"{prov} - industry - high resolution",
            f"v{config['version']}",
            "2025 annual update",
            "active",
            "David Turnbull - david.turnbull1@ucalgary.ca",
            "08-2025",
            "",
            "Original sector design",
            "",
        ])

    ds_df = pd.DataFrame(ds_rows, columns=comb_dict["DataSet"].columns)
    comb_dict["DataSet"] = pd.concat([comb_dict["DataSet"], ds_df], ignore_index=True)

    # DataSource
    src_rows = [
        ["[I1]", "NRCan Comprehensive Database", "Used appropriate tables for each sector and province", id_dict["CAN"]],
        ["[I2]", "Canada Energy Regulator Canada Energy Futures report", "Global net zero scenario macro indicators", id_dict["CAN"]],
    ]
    src_df = pd.DataFrame(src_rows, columns=comb_dict["DataSource"].columns)
    comb_dict["DataSource"] = pd.concat([comb_dict["DataSource"], src_df], ignore_index=True)

    return comb_dict
