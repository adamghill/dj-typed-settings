import logging
import warnings

import pytest
from django.test import override_settings

from dj_typed_settings import validator
from dj_typed_settings.validator import find_misspelled_settings, validate_settings, validate_settings_check


@pytest.mark.parametrize(
    "name, expected",
    [
        ("ALOWED_HOSTS", "ALLOWED_HOSTS"),
        ("DEBG", "DEBUG"),
        ("DATABSAES", "DATABASES"),
        ("SECRET_KEY_FALLBACK", "SECRET_KEY_FALLBACKS"),
    ],
)
def test_misspelled(name, expected):
    assert find_misspelled_settings([name]) == [f"Unknown setting '{name}'. Did you mean: {expected}?"]


@pytest.mark.parametrize("name", ["ALLOWED_HOSTS", "INTERNAL_APPS", "STRIPE_API_KEY", "_ALOWED_HOSTS", "alowed_hosts"])
def test_not_misspelled(name):
    assert find_misspelled_settings([name]) == []


@pytest.mark.parametrize(
    "names", [["ASGI_APPLICATION", "WSGI_APPLICATION"], ["DATABASE", "DATABASES"], ["ALLOWED_HOST", "ALLOWED_HOSTS"]]
)
def test_skipped_when_django_setting_is_set(names):
    assert find_misspelled_settings(names) == []


def test_ignore_errors():
    assert find_misspelled_settings(["LANGUAGE"], ["LANGUAGE"]) == []


def test_check():
    with override_settings(CSRF_TRUSTED_ORIGIN=["https://example.com"]):
        messages = validate_settings_check(None)

    assert [message.id for message in messages] == ["dj_typed_settings.W001"]
    assert messages[0].msg == "Unknown setting 'CSRF_TRUSTED_ORIGIN'. Did you mean: CSRF_TRUSTED_ORIGINS?"
    assert not messages[0].is_serious()


def test_check_ignore_errors():
    with override_settings(CSRF_TRUSTED_ORIGIN=[], TYPED_SETTINGS_IGNORE_ERRORS=["CSRF_TRUSTED_ORIGIN"]):
        assert validate_settings_check(None) == []


def test_validate_settings(caplog):
    with caplog.at_level(logging.WARNING):
        validate_settings({"SECRET_KEY": "key", "ALOWED_HOSTS": []})

    assert "Unknown setting 'ALOWED_HOSTS'. Did you mean: ALLOWED_HOSTS?" in caplog.text


def test_check_does_not_warn_about_deprecated_settings(monkeypatch):
    class Settings:
        @property
        def EMAIL_HOST(self):  # noqa: N802
            warnings.warn("The EMAIL_HOST setting is deprecated.", DeprecationWarning, stacklevel=2)
            return "localhost"

        def is_overridden(self, name):  # noqa: ARG002
            return False

    monkeypatch.setattr(validator, "settings", Settings())

    with warnings.catch_warnings(record=True) as messages:
        warnings.simplefilter("always")
        validate_settings_check(None)

    assert messages == []
