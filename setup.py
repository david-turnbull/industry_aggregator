# -*- coding: utf-8 -*-
"""
Created on Thu Aug 14 19:26:36 2025

@author: david
"""

"""
Setup utilities: load config, initialize SQLite schema, and build empty
in-memory DataFrame registry (``comb_dict``) based on the DB schema.

This module centralizes constants shared by the pipeline, and provides
helpers to create a fresh SQLite database from a schema file declared in
``input/params.yaml``.

Notes
-----
- Uses ``pathlib.Path`` for safe path handling.
- Avoids side effects at import time.

Functions
---------
load_config
    Load YAML configuration into a Python ``dict``.
init_database
    Create (or recreate) the SQLite DB and return DB path, table names,
    an empty ``comb_dict`` (one empty DataFrame per table), and ``id_dict``.
"""


from pathlib import Path
import logging
import sqlite3
from typing import Dict, List, Tuple
import yaml
import pandas as pd

# --- Shared constants (used across modules) ---
SECTOR_ABV = "I_"
SECTOR_LIST = [
    "CON", "PULP", "SMELT", "REFINING", "CEMENT",
    "CHEM", "STEEL", "OTH_MAN", "FOR", "MINING"
]
SECTOR_LIST_EX = [
    "Construction", "Pulp and paper", "Smelting", "Petroleum refining",
    "Cement", "Chemical", "Iron and Steel", "Other manufacturing",
    "Forestry", "Mining and Oil & Gas extraction"
]
PROVINCE_LIST = ["AB", "ON", "BC", "MB", "SK", "QC"]
COMMODITY_LIST = ["elc", "ng", "dsl", "hfo", "pcoke", "ngl", "coal", "coke", "wood", "oth"]
COMMODITY_LIST_EX = [
    "Electricity", "Natural Gas", " Diesel", "Heavy Fuel Oil", "Petroleum Coke",
    "Natural Gas Liquids", " Coal", "Coke", "Wood", "Other"
]
SECTOR_LABEL = "Industry"

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


def load_config(path: str | Path = "input/params.yaml") -> dict:
    """Load YAML configuration file.

    Parameters
    ----------
    path
        Path to the YAML config file.

    Returns
    -------
    dict
        Parsed configuration.
    """
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg


def _read_schema(config: dict, input_dir: str | Path = "input") -> str:
    """Return SQL schema text according to ``config['schema_version']``.

    Parameters
    ----------
    config
        Configuration dictionary.
    input_dir
        Directory where schema files live.

    Returns
    -------
    str
        SQL text to initialize the database.
    """
    input_dir = Path(input_dir)
    version = config.get("schema_version", [None])[0]
    if version != 31:
        schema_file = input_dir / f"schema_{version}.sql"
    else:
        schema_file = input_dir / "schema_3_1.sql"
    with schema_file.open("r", encoding="utf-8") as f:
        return f.read()


def init_database(
    config: dict,
    output_dir: str | Path = "outputs",
    db_name: str = "CAN_industry.sqlite",
) -> Tuple[Path, List[str], Dict[str, pd.DataFrame], Dict[str, str]]:
    """Initialize database from schema and create empty DataFrames for each table.

    Parameters
    ----------
    config
        Configuration dictionary (must include ``schema_version`` and ``version``).
    output_dir
        Folder to write the SQLite database.
    db_name
        The filename for the SQLite database.

    Returns
    -------
    tuple
        ``(db_path, tables, comb_dict, id_dict)`` where
        
        - ``db_path`` (Path): Full path to the database.
        - ``tables`` (list[str]): List of created table names.
        - ``comb_dict`` (dict[str, DataFrame]): Empty frames keyed by table.
        - ``id_dict`` (dict[str, str]): Dataset IDs per province + CAN.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    db_path = output_dir / db_name

    schema_sql = _read_schema(config)

    # Recreate DB for a clean run
    if db_path.exists():
        logging.info("Removing existing database: %s", db_path)
        db_path.unlink()

    # Execute schema and discover tables/columns
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.executescript(schema_sql)
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]

        comb_dict: Dict[str, pd.DataFrame] = {}
        for table in tables:
            cursor.execute(f"PRAGMA table_info('{table}');")
            cols = [row[1] for row in cursor.fetchall()]
            comb_dict[table] = pd.DataFrame(columns=cols)

    # Build id_dict based on version
    version = config.get("version")
    id_dict = {p: f"{p}GENINDHR{version}" for p in PROVINCE_LIST}
    id_dict["CAN"] = f"GENINDHR{version}"

    return db_path, tables, comb_dict, id_dict