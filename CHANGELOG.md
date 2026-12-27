# Changelog

## 0.5.0

- **Changed:** `dj_typed_settings.defaults` uses the default values of the installed version of Django. With Django 5.2 or older, `DEFAULT_AUTO_FIELD` is now `AutoField` instead of `BigAutoField`, so set it in your settings if your project relied on that. Otherwise, `makemigrations` can change primary keys.
- Fix `CACHE(TIMEOUT=None)`, which used the default timeout instead of never expiring.
- Update the settings to Django 6.1, e.g. `MAILERS`, and add settings without a default, e.g. `ROOT_URLCONF` and `SITE_ID`.
- Allow `None` for all settings where Django does, e.g. `FILE_UPLOAD_PERMISSIONS`, and a list for `LOCATION` in `CACHES`.
- Fix defaults which were different from Django's in `dj_typed_settings.defaults`: `CACHES`, `CSRF_COOKIE_AGE`, `PASSWORD_RESET_TIMEOUT`, `SESSION_COOKIE_AGE`, `STORAGES`, and `TASKS`.
- Remove deprecated settings, e.g. `EMAIL_HOST`, from `dj_typed_settings.defaults`, because Django 6.1 warns about them.
- Use the descriptions in Django's documentation for all settings.
- Fix deprecation warnings from the settings check on Django 6.1 for `EMAIL_*` settings that the project doesn't use.

## 0.4.0

- Warn about settings that look like a misspelled Django setting, e.g. `ALOWED_HOSTS`.
- Fix `parse_cache_url`, which raised an `AttributeError` when Django used the cache.

## 0.3.2

- Allow `DISABLE_SERVER_SIDE_CURSORS` in `DATABASES`.
- Allow `None` for `CONN_MAX_AGE` in `DATABASES`, which keeps connections open.
- Add documentation for more settings, e.g. cookies, CSRF, and `SECURE_*`, which is shown in the IDE.

## 0.3.1

- Allow `str` or `Path` for database `NAME` for sqlite.

## 0.3.0

- Add `load_env()` to load .env files.
- Add `parse_db_url()` and `parse_cache_url()` to parse database and cache URLs.
- Add schema for Task settings.
- Validate fields that are `str | int` are actually digits.
- Add Literal types for `TEMPLATE.BACKEND`, `DATABASE.ENGINE`, `CACHE.BACKEND`, and `AUTH_PASSWORD_VALIDATOR.NAME`.

## 0.2.0

- Better support for Python 3.10 and 3.11.

## 0.1.0

- Initial release.
- `fixup_types()` to automatically fix up setting variable types.
- Django system check to validate settings.
- `defaults` for IDE autocomplete.
- `DATABASE`, `CACHES`, `TEMPLATE`, and `AUTH_PASSWORD_VALIDATOR` to handle dictionary settings.
- `dj_typed_settings.conf.settings` for typed access to settings.
