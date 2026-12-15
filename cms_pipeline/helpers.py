"""Shared constants and pure-Python helpers for the Bronze/Silver/Gold notebooks.

Nothing in this module needs a Spark session, so it can be unit tested in CI.
"""
import re
from collections import Counter

# (bronze column prefix, silver metric name) - single source of truth for the
# 13 groups of 12 monthly columns (<PREFIX>01 ... <PREFIX>12).
METRIC_GROUPS = [
    ("HMO_IND_",               "hmo_ind"),
    ("MDCR_STATUS_CODE_",      "mdcr_status_code"),
    ("MDCR_ENTLMT_BUYIN_IND_", "mdcr_buyin_ind"),
    ("DUAL_STUS_CD_",          "dual_status_code"),
    ("RDS_IND_",               "rds_ind"),
    ("CST_SHR_GRP_CD_",        "cost_share_group"),
    ("PTC_CNTRCT_ID_",         "ptc_contract_id"),
    ("PTC_PBP_ID_",            "ptc_pbp_id"),
    ("PTC_PLAN_TYPE_CD_",      "ptc_plan_type"),
    ("PTD_CNTRCT_ID_",         "ptd_contract_id"),
    ("PTD_PBP_ID_",            "ptd_pbp_id"),
    ("PTD_SGMT_ID_",           "ptd_segment_id"),
    ("STATE_CNTY_FIPS_CD_",    "state_county_fips"),
]
MONTHLY_PREFIXES = [p for p, _ in METRIC_GROUPS]
METRIC_NAMES = [m for _, m in METRIC_GROUPS]
MONTHS = range(1, 13)

INT_COLS = {
    "SEX_IDENT_CD", "BENE_RACE_CD",
    "ENTLMT_RSN_ORIG", "ENTLMT_RSN_CURR",
    "BENE_ENROLLMT_REF_YR",
    "BENE_HI_CVRAGE_TOT_MONS", "BENE_SMI_CVRAGE_TOT_MONS",
    "BENE_STATE_BUYIN_TOT_MONS", "BENE_HMO_CVRAGE_TOT_MONS",
    "RDS_CVRG_MONS", "DUAL_ELGBL_MONS", "PTD_PLAN_CVRG_MONS",
    "AGE_AT_END_REF_YR",
}
DATE_COLS = {"BENE_BIRTH_DT", "BENE_DEATH_DT", "COVSTART"}
DATE_FORMAT = "dd-MMM-yyyy"
META_COLS = {"_ingested_at", "_source_file", "_ref_year", "_corrupt_record"}

# Gold label dictionaries
SEX_MAP = {1: "Male", 2: "Female", 0: "Unknown"}
RACE_MAP = {
    1: "White",
    2: "Black",
    3: "Other",
    4: "Asian/Pacific Islander",
    5: "Hispanic",
    6: "American Indian/Alaska Native",
}

# Dual-status codes that mean "not dual / not applicable" (everything else is dual)
NON_DUAL_CODES = ("NA", "00")

# Monthly Part C / Part D contract IDs. A real contract is one letter or digit followed by
# four digits (H1234, R5826, S4802, 90091). The data dictionary fills months without a
# contract with one-character placeholders instead of NULL ("0" = not Medicare-enrolled
# that month, "N" = no contract, plus "*" / "X"), so a NOT NULL test counts everyone.
CONTRACT_ID_PATTERN = r"^[A-Z0-9][0-9]{4}$"

# HMO_IND_xx: "0" = not an HMO member, "4" = fee-for-service demonstration participant.
# 1, 2, A, B and C are the HMO (managed care) membership codes.
HMO_MEMBER_CODES = ("1", "2", "A", "B", "C")


def is_contract_id(value) -> bool:
    """True for a real contract ID such as H1234; False for placeholders, blanks and None."""
    return value is not None and re.fullmatch(CONTRACT_ID_PATTERN, str(value).strip()) is not None


def monthly_column(prefix: str, month: int) -> str:
    """HMO_IND_ + 3 -> HMO_IND_03"""
    return f"{prefix}{month:02d}"


def is_monthly(col: str) -> bool:
    """True for columns like HMO_IND_07 (known prefix + two-digit month suffix)."""
    return any(col.startswith(p) and col[-2:].isdigit() for p in MONTHLY_PREFIXES)


def assert_unique_columns(columns, name: str = "df"):
    """Raise if a list of column names (or a DataFrame's .columns) has duplicates."""
    dupes = [c for c, n in Counter(columns).items() if n > 1]
    if dupes:
        raise ValueError(f"{name} has duplicate columns: {dupes}")


def year_range(start: int, end: int) -> list:
    """Inclusive list of reference years; validates the bounds."""
    start, end = int(start), int(end)
    if start > end:
        raise ValueError(f"start_year {start} is after end_year {end}")
    return list(range(start, end + 1))
