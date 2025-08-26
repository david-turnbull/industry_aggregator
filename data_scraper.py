# -*- coding: utf-8 -*-
"""
Created on Wed Aug 13 10:50:43 2025

@author: david
"""
"""Download and cache source tables from NRCan and CER.

The functions in this module are **pure** and do not run at import time.

Notes
-----
- NRCan HTML pages are parsed using :func:`pandas.read_html`.
- Results are cached via pickle in the local ``cache/`` directory.
"""


from pathlib import Path
import logging
import pickle
from typing import Dict, List
import requests
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

NR_CAN_URL = "https://oee.nrcan.gc.ca/corporate/statistics/neud/dpa/showTable.cfm"
CER_POP_URL = "https://www.cer-rec.gc.ca/open/energy/energyfutures2023/macro-indicators-2023.csv"


def fetch_nr_can_table(year: int, province_code: str, rn: int, timeout: int = 30) -> pd.DataFrame:
    """Fetch a single NRCan HTML table and return the first parsed DataFrame.

    Parameters
    ----------
    year
        NRCan query year (e.g., 2022).
    province_code
        Lowercase jurisdiction code accepted by NRCan (e.g., ``"ab"``).
    rn
        Table index (``rn``) as used by the NRCan query.
    timeout
        HTTP timeout in seconds.

    Returns
    -------
    pandas.DataFrame
        First table parsed from the response HTML.
    """
    params = {
        "type": "CP",
        "sector": "agg",
        "juris": province_code,
        "year": year,
        "rn": rn,
        "page": "0",
    }
    resp = requests.get(NR_CAN_URL, params=params, timeout=timeout)
    resp.raise_for_status()
    tables = pd.read_html(resp.text)
    if not tables:
        raise ValueError(f"No tables found at NRCan for params={params}")
    return tables[0]


def build_loaded_df(
    *,
    year: int,
    provinces: List[str],
    table_list: List[int],
    cache_dir: str | Path = "cache",
    cache_name: str = "dataframes.pkl",
) -> Dict[str, Dict[int, pd.DataFrame]]:
    """Build nested mapping of province -> table_number -> DataFrame.

    Parameters
    ----------
    year, provinces, table_list
        Query parameters forwarded to :func:`fetch_nr_can_table`.
    cache_dir, cache_name
        Where to store/retrieve cached pickle.

    Returns
    -------
    dict
        Mapping ``{PROV: {table_no: DataFrame}}``.
    """
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / cache_name

    if cache_path.exists():
        logging.info("Loading NRCan tables from cache: %s", cache_path)
        with cache_path.open("rb") as f:
            return pickle.load(f)

    logging.info("Downloading NRCan tables...")
    out: Dict[str, Dict[int, pd.DataFrame]] = {}
    for prov in provinces:
        out[prov.upper()] = {}
        for rn in table_list:
            # NRCan expects lowercase provincial keys
            out[prov.upper()][rn] = fetch_nr_can_table(year, prov.lower(), rn)

    with cache_path.open("wb") as f:
        pickle.dump(out, f)
    return out


def load_cer_macro_indicators(
    cache_dir: str | Path = "cache",
    cache_name: str = "pop_df.pkl",
) -> pd.DataFrame:
    """Download (or load cached) CER macro indicators CSV.

    Parameters
    ----------
    cache_dir, cache_name
        Where to store/retrieve cached pickle.

    Returns
    -------
    pandas.DataFrame
        Macro indicators as published by CER EF 2023.
    """
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / cache_name

    if cache_path.exists():
        logging.info("Loading CER macro indicators from cache: %s", cache_path)
        with cache_path.open("rb") as f:
            return pickle.load(f)

    logging.info("Downloading CER macro indicators CSV...")
    pop_df = pd.read_csv(CER_POP_URL)

    with cache_path.open("wb") as f:
        pickle.dump(pop_df, f)
    return pop_df