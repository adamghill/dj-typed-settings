import runpy
from pathlib import Path
from typing import get_type_hints

from django.conf import global_settings

from dj_typed_settings import defaults


def test_defaults_file_exists():
    """Test that defaults.py exists and can be imported."""
    defaults_path = Path(defaults.__file__)
    assert defaults_path.exists()
    assert defaults_path.name == "defaults.py"


def test_defaults_content():
    """Test that defaults.py contains expected settings and docstrings."""
    assert hasattr(defaults, "DEBUG")
    assert defaults.DEBUG is False

    assert hasattr(defaults, "SECRET_KEY")
    assert defaults.SECRET_KEY == ""  # Required setting default

    assert hasattr(defaults, "INSTALLED_APPS")
    assert isinstance(defaults.INSTALLED_APPS, list)

    # Check for docstrings (which are just comments in the file, but we can check if the file content has them)
    # Or just check that the variable is defined. Docstrings are not runtime accessible variables.
    pass


def test_defaults_match_installed_django():
    names = [name for name in dir(global_settings) if name.isupper() and hasattr(defaults, name)]

    assert len(names) > 100
    assert {name for name in names if getattr(defaults, name) != getattr(global_settings, name)} == set()
    assert defaults.CACHES is not global_settings.CACHES


def test_defaults_in_older_django(monkeypatch):
    monkeypatch.setattr(global_settings, "USE_TZ", False)
    monkeypatch.setattr(global_settings, "DEFAULT_FILE_STORAGE", "storage", raising=False)

    values = runpy.run_path(defaults.__file__)

    assert values["USE_TZ"] is False
    assert "STORAGES" not in values


def test_defaults_docstrings_in_file():
    """Test that defaults.py file content includes docstrings."""
    with open(defaults.__file__) as f:
        content = f.read()

    assert '"""' in content
    assert "A boolean that turns on/off debug mode." in content


def test_defaults_type_hints_resolvable():
    """Test that all type hints in defaults.py are resolvable."""

    hints = get_type_hints(defaults)

    assert "DEBUG" in hints
    assert hints["DEBUG"] is bool

    assert "DATABASES" in hints

    assert "DatabaseSchema" in str(hints["DATABASES"])
