from shop import config, shipping


def test_free_shipping_flag_from_toml(tmp_path, monkeypatch):
    p = tmp_path / "settings.toml"
    monkeypatch.setattr(config, "SETTINGS_PATH", p)
    monkeypatch.setenv("FREE_SHIPPING", "0")
    p.write_text("[flags]\nfree_shipping = true\n")
    assert shipping.shipping_cents(1000) == 0
    p.write_text("[flags]\nfree_shipping = false\n")
    monkeypatch.setenv("FREE_SHIPPING", "1")
    assert shipping.shipping_cents(1000) == 599
