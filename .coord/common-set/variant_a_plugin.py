"""pytest plugin: chay test duoi bien the A (xem variant_a.py).  pytest -p variant_a_plugin (PYTHONPATH=.coord/common-set).
Import tre (sau khi conftest dat DB tam) de khong chay vao cong bao ve DB."""


def pytest_collection_finish(session):
    import variant_a
    variant_a.apply("A")
