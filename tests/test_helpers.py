import pytest
from cms_pipeline import helpers as h


def test_is_monthly_detects_known_prefixes():
    assert h.is_monthly("HMO_IND_01")
    assert h.is_monthly("STATE_CNTY_FIPS_CD_12")
    assert h.is_monthly("PTD_SGMT_ID_07")


def test_is_monthly_rejects_scalars_and_bad_suffix():
    assert not h.is_monthly("BENE_ID")
    assert not h.is_monthly("HMO_IND_")        # no month suffix
    assert not h.is_monthly("HMO_IND_AB")      # non-numeric suffix
    assert not h.is_monthly("BENE_HMO_CVRAGE_TOT_MONS")


def test_every_group_has_twelve_months_and_unique_names():
    assert len(h.METRIC_GROUPS) == 13
    assert len(set(h.METRIC_NAMES)) == 13
    assert len(set(h.MONTHLY_PREFIXES)) == 13
    cols = [h.monthly_column(p, m) for p in h.MONTHLY_PREFIXES for m in h.MONTHS]
    assert len(cols) == 156 and len(set(cols)) == 156
    assert all(h.is_monthly(c) for c in cols)


def test_monthly_column_zero_pads():
    assert h.monthly_column("HMO_IND_", 3) == "HMO_IND_03"
    assert h.monthly_column("HMO_IND_", 12) == "HMO_IND_12"


def test_assert_unique_columns():
    h.assert_unique_columns(["a", "b"], "ok")
    with pytest.raises(ValueError, match="duplicate columns"):
        h.assert_unique_columns(["a", "b", "a"], "bad")


def test_year_range():
    assert h.year_range(2015, 2017) == [2015, 2016, 2017]
    assert h.year_range("2020", "2020") == [2020]
    with pytest.raises(ValueError):
        h.year_range(2025, 2015)


def test_scalar_and_meta_columns_do_not_collide_with_monthly():
    assert not any(h.is_monthly(c) for c in h.INT_COLS | h.DATE_COLS | h.META_COLS)


@pytest.mark.parametrize("value", ["H1234", "R5826", "S4802", "E0654", "90091", " H1234 "])
def test_is_contract_id_accepts_real_contracts(value):
    assert h.is_contract_id(value)


@pytest.mark.parametrize("value", [None, "", "0", "N", "*", "X", "H123", "H12345", "h1234"])
def test_is_contract_id_rejects_placeholders(value):
    assert not h.is_contract_id(value)


def test_hmo_member_codes_exclude_non_members():
    assert "0" not in h.HMO_MEMBER_CODES and "4" not in h.HMO_MEMBER_CODES
    assert "Y" not in h.HMO_MEMBER_CODES
