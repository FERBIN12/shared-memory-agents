import warnings

import pytest

from shop.models import Customer


def test_full_name_and_deprecated_alias():
    c = Customer(1, "Ada Lovelace")
    assert c.full_name == "Ada Lovelace"
    with pytest.warns(DeprecationWarning):
        assert c.name == "Ada Lovelace"
    assert c.to_dict()["full_name"] == "Ada Lovelace"


def test_alias_setter():
    c = Customer(1, "A")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c.name = "B"
    assert c.full_name == "B"
