# -*- coding: utf-8 -*-
"""
Created on Sun Aug 17 13:36:00 2025

@author: david
"""

"""End-to-end pipeline orchestrator.

Stages
------
1. Load config & initialize DB/comb_dict
2. Download/cache source data (NRCan, CER)
3. Build dimensions (Technology, Commodity)
4. Build TIS & Efficiency
5. Add Demand/Capacity/Costs/Metadata
6. Persist to SQLite
"""


from pathlib import Path
import logging
import sqlite3
import pandas as pd

from setup import (
    load_config,
    init_database,
    SECTOR_ABV,
    SECTOR_LIST,
    SECTOR_LIST_EX,
    PROVINCE_LIST,
    COMMODITY_LIST,
    COMMODITY_LIST_EX,
)
from data_scraper import build_loaded_df, load_cer_macro_indicators
from techcom import build_technology_and_commodities
from techinput import build_limit_tech_input_split_annual
from efficiency import add_efficiency_from_tis
from demands import add_demand_and_capacity
from costs import add_initial_cost_invest
from post_processing import add_metadata

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


def write_comb_dict_to_db(db_path: Path, comb_dict: dict) -> None:
    """Persist all tables from the ``comb_dict`` into SQLite.

    Parameters
    ----------
    db_path
        Path to SQLite file.
    comb_dict
        Mapping of table name to DataFrame.
    """
    with sqlite3.connect(db_path) as conn:
        for table, df in comb_dict.items():
            if isinstance(df, pd.DataFrame) and not df.empty:
                logging.info("Writing table '%s' (%d rows)", table, len(df))
                df.to_sql(table, conn, if_exists="append", index=False)


def run_pipeline() -> None:
    """Run the full ETL pipeline and write outputs to SQLite."""
    config = load_config()

    # Initialize database + empty frames based on schema
    db_path, tables, comb_dict, id_dict = init_database(config)

    # Source data
    loaded_df = build_loaded_df(
        year=config["NRCan_year"],
        provinces=["on", "ab", "qc", "bct", "mb", "sk"],
        table_list=list(range(2, 13)),
    )
    pop_df = load_cer_macro_indicators()

    # Dimensions
    comb_dict, demand_com_list = build_technology_and_commodities(
        comb_dict,
        sector_abv=SECTOR_ABV,
        sector_list=SECTOR_LIST,
        sector_list_ex=SECTOR_LIST_EX,
        commodity_list=COMMODITY_LIST,
        commodity_list_ex=COMMODITY_LIST_EX,
        id_dict=id_dict,
    )

    # TIS -> Efficiency
    comb_dict = build_limit_tech_input_split_annual(
        comb_dict,
        loaded_df=loaded_df,
        province_list=PROVINCE_LIST,
        sector_list=SECTOR_LIST,
        sector_abv=SECTOR_ABV,
        periods=config["periods"],
        id_dict=id_dict,
    )
    comb_dict = add_efficiency_from_tis(comb_dict)

    # Demand & Capacity
    comb_dict = add_demand_and_capacity(
        comb_dict,
        loaded_df=loaded_df,
        pop_df=pop_df,
        province_list=PROVINCE_LIST,
        sector_abv=SECTOR_ABV,
        demand_com_list=demand_com_list,
        sector_list=SECTOR_LIST,
        periods=config["periods"],
        id_dict=id_dict,
    )

    # Cost placeholder and metadata
    comb_dict = add_initial_cost_invest(
        comb_dict,
        province_list=PROVINCE_LIST,
        sector_abv=SECTOR_ABV,
        sector_list=SECTOR_LIST,
        config=config,
        id_dict=id_dict,
    )
    comb_dict = add_metadata(comb_dict, province_list=PROVINCE_LIST, id_dict=id_dict, config=config)

    # Persist
    write_comb_dict_to_db(db_path, comb_dict)
    logging.info("Pipeline complete. SQLite written to: %s", db_path)


if __name__ == "__main__":
    run_pipeline()