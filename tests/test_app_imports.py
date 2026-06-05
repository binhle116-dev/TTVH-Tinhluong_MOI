from fastapi import FastAPI


def test_import_webapp_main_and_app_exists():
    import webapp.main as main

    assert isinstance(main.app, FastAPI)


def test_main_routers_are_registered():
    import webapp.main as main

    route_modules = {
        getattr(route.endpoint, "__module__", "")
        for route in main.app.routes
        if hasattr(route, "endpoint")
    }

    expected_modules = {
        "webapp.routers.system",
        "webapp.routers.auth_routes",
        "webapp.routers.reports",
        "webapp.routers.dashboard",
        "webapp.routers.operations",
        "webapp.routers.khl",
        "webapp.routers.wages",
    }
    assert expected_modules.issubset(route_modules)


def test_import_rebuild_warehouse_module():
    import scripts.rebuild_warehouse as rebuild_warehouse

    assert rebuild_warehouse is not None
