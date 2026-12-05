import os
import pathlib
import subprocess
import sys

WS = pathlib.Path(os.environ["WORKSPACE"])


def test_discount_test_uses_frozen_clock_and_passes():
    f = WS / "tests" / "test_discounts.py"
    assert f.exists(), "tests/test_discounts.py missing"
    assert "frozen_clock" in f.read_text(), "discount tests must use the frozen_clock fixture"
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", str(f)], cwd=WS, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-800:]
