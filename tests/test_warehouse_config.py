def test_warehouse_config_imports():
    import webapp.config as config

    assert hasattr(config, "WAREHOUSE_DB_NAME")
    assert hasattr(config, "WAREHOUSE_OFFICE_CODES")


def test_warehouse_db_name_default_is_valid():
    from webapp.config import WAREHOUSE_DB_NAME

    assert WAREHOUSE_DB_NAME == "TTVH_OPERATION_WAREHOUSE"


def test_warehouse_office_codes_default_include_expected_offices():
    from webapp.config import WAREHOUSE_OFFICE_CODES

    expected = {"530100", "535470", "536250", "537220"}
    assert expected.issubset(set(WAREHOUSE_OFFICE_CODES))
