import pandas as pd

from webapp.utils import dataframe as dataframe_utils


def test_dataframe_utils_import_and_text_helpers():
    assert dataframe_utils.clean_cell_text("  A  ") == "A"
    assert dataframe_utils.clean_code_text("530100.0") == "530100"
    assert dataframe_utils.normalize_text("Bưu cục Đà Nẵng") == "buu cuc da nang"


def test_dataframe_utils_numeric_helpers():
    series = pd.Series(["1", None, "bad", "2.5"])

    int_values = dataframe_utils.to_int_series(series)
    float_values = dataframe_utils.to_float_series(series)

    assert int_values.tolist() == [1, 0, 0, 2]
    assert float_values.tolist() == [1.0, 0.0, 0.0, 2.5]


def test_dataframe_utils_phone_and_safe_float_helpers():
    assert dataframe_utils.clean_phone_text("84 912345678") == "0912345678"
    assert dataframe_utils.clean_phone_text("912345678") == "0912345678"
    assert dataframe_utils.safe_float("12.5") == 12.5
    assert dataframe_utils.safe_float("bad") == 0.0
