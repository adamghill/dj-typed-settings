import logging

from dj_typed_settings.validator import validate_settings


def test_validate_settings_path_support(caplog, tmp_path):
    caplog.set_level(logging.DEBUG)

    base_dir = tmp_path

    settings_dict = {
        "SECRET_KEY": "my-secret-key",
        "BASE_DIR": base_dir,
        "STATICFILES_DIRS": [
            base_dir / "static",
        ],
        "TEMPLATES": [
            {
                "BACKEND": "django.template.backends.django.DjangoTemplates",
                "DIRS": [base_dir / "templates"],
            }
        ],
    }

    validate_settings(settings_dict)

    assert "Validating Settings..." in caplog.text
    assert "✅ Settings are valid." in caplog.text


def test_validate_settings_union_error_clausality(caplog):
    """Verify that Union error messages are specific when a base type matches."""
    caplog.set_level(logging.DEBUG)

    settings_dict = {
        "SECRET_KEY": "my-secret-key",
        "STATICFILES_DIRS": [
            123,  # Should be str or Path
        ],
    }

    validate_settings(settings_dict)

    assert "Validating Settings..." in caplog.text
    assert "❌ INVALID SETTINGS" in caplog.text
    # It should say it must be a str or Path, not generic "must be list or tuple"
    assert "If 'STATICFILES_DIRS[0]' is specified, it must be a str or Path, but got int" in caplog.text


def test_validate_settings_dj_database_url(caplog):
    """`dj-database-url` always includes `DISABLE_SERVER_SIDE_CURSORS`."""
    caplog.set_level(logging.DEBUG)

    settings_dict = {
        "SECRET_KEY": "my-secret-key",
        "DATABASES": {
            "default": {
                "NAME": "foo",
                "USER": "postgres",
                "PASSWORD": "",
                "HOST": "localhost",
                "PORT": "",
                "CONN_MAX_AGE": 0,
                "CONN_HEALTH_CHECKS": False,
                "DISABLE_SERVER_SIDE_CURSORS": False,
                "ENGINE": "django.db.backends.postgresql",
            }
        },
    }

    validate_settings(settings_dict)

    assert "✅ Settings are valid." in caplog.text


def test_validate_settings_conn_max_age_none(caplog):
    caplog.set_level(logging.DEBUG)

    settings_dict = {
        "SECRET_KEY": "my-secret-key",
        "DATABASES": {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": "db", "CONN_MAX_AGE": None}},
    }

    validate_settings(settings_dict)

    assert "✅ Settings are valid." in caplog.text
