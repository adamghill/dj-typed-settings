# /// script
# requires-python = ">=3.12"
# dependencies = ["django", "ruff"]
# ///
# ruff: noqa: T201
"""
Generates schema.py and defaults.py from the newest version of Django:

    uv run --upgrade scripts/generate_schema.py

The names and default values are from Django's `global_settings.py`. The descriptions, the keys of settings with
dictionaries, e.g. `DATABASES`, and the built-in backends are from Django's documentation. The only thing to keep up to
date by hand is `TYPES`: what changed is printed, with the settings that need a type.
"""

import ast
import re
import subprocess
import sys
import textwrap
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

OUTPUT_DIR = Path(__file__).parent.parent / "src" / "dj_typed_settings"
SETTINGS_DOCS_URL = "https://raw.githubusercontent.com/django/django/{version}/docs/ref/settings.txt"

STR_LIST = "list[str] | tuple[str, ...]"
PATH_LIST = "list[str | Path] | tuple[str | Path, ...]"
PEOPLE = "list[tuple[str, str]] | tuple[tuple[str, str], ...]"

# The types which can't be found from the default value. `None` is added when it's the default, or when the
# documentation mentions it.
TYPES = {
    "ADMINS": PEOPLE,
    "AUTHENTICATION_BACKENDS": STR_LIST,
    "AUTH_PASSWORD_VALIDATORS": "list[AuthPasswordValidatorSchema] | tuple[AuthPasswordValidatorSchema, ...]",
    "CSRF_COOKIE_DOMAIN": "str",
    "EMAIL_FILE_PATH": "str | Path",
    "EMAIL_SSL_CERTFILE": "str",
    "EMAIL_SSL_KEYFILE": "str",
    "EMAIL_TIMEOUT": "int",
    "FILE_UPLOAD_DIRECTORY_PERMISSIONS": "int",
    "FILE_UPLOAD_TEMP_DIR": "str | Path",
    "FIXTURE_DIRS": PATH_LIST,
    "FORCE_SCRIPT_NAME": "str",
    "FORMAT_MODULE_PATH": "str",
    "INSTALLED_APPS": STR_LIST,
    "LANGUAGE_COOKIE_AGE": "int",
    "LANGUAGE_COOKIE_DOMAIN": "str",
    "LANGUAGE_COOKIE_SAMESITE": "str",
    "LOCALE_PATHS": PATH_LIST,
    "LOGOUT_REDIRECT_URL": "str",
    "MANAGERS": PEOPLE,
    "MEDIA_ROOT": "str | Path",
    "MESSAGE_LEVEL": "int",
    "MESSAGE_TAGS": "dict",
    "MIDDLEWARE": STR_LIST,
    "ROOT_URLCONF": "str",
    "SECURE_PROXY_SSL_HEADER": "tuple | list",
    "SECURE_SSL_HOST": "str",
    "SERIALIZATION_MODULES": "dict",
    "SESSION_COOKIE_DOMAIN": "str",
    "SESSION_FILE_PATH": "str | Path",
    "SITE_ID": "int",
    "STATICFILES_DIRS": PATH_LIST,
    "STATIC_ROOT": "str | Path",
    "STATIC_URL": "str",
    "WSGI_APPLICATION": "str",
    "CACHES.KEY_FUNCTION": "str | Callable",
    "CACHES.KEY_PREFIX": "str",
    "CACHES.LOCATION": "str | Path | list[str] | tuple[str, ...]",
    "CACHES.OPTIONS": "dict[str, Any]",
    "DATABASES.HOST": "str",
    "DATABASES.NAME": "str | Path",
    "DATABASES.OPTIONS": "dict[str, Any]",
    "DATABASES.PASSWORD": "str",
    "DATABASES.PORT": "str | int",
    "DATABASES.TEST": "dict[str, Any]",
    "DATABASES.TIME_ZONE": "str",
    "DATABASES.USER": "str",
    "MAILERS.OPTIONS": "dict[str, Any]",
    "TASKS.OPTIONS": "dict[str, Any]",
    "TASKS.QUEUES": STR_LIST,
    "TEMPLATES.DIRS": "list[str | Path]",
    "TEMPLATES.NAME": "str",
    "TEMPLATES.OPTIONS": "dict[str, Any]",
}

# There is no useful default for these
REQUIRED = {
    "SECRET_KEY",
    "DATABASES.ENGINE",
    "DATABASES.NAME",
    "CACHES.BACKEND",
    "TASKS.BACKEND",
    "TEMPLATES.BACKEND",
}

# The documentation of this setting doesn't list its keys
AUTH_PASSWORD_VALIDATORS = '''
AuthPasswordValidatorNameType = Literal[
    "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    "django.contrib.auth.password_validation.MinimumLengthValidator",
    "django.contrib.auth.password_validation.CommonPasswordValidator",
    "django.contrib.auth.password_validation.NumericPasswordValidator",
]


@dataclass
class AuthPasswordValidatorSchema(BaseSchema):
    NAME: AuthPasswordValidatorNameType | str
    """
    The dotted path to the password validator class.
    """
    OPTIONS: dict[str, Any] = field(default_factory=dict)
    """
    Optional parameters for the password validator.
    """
'''

# Added to the end of defaults.py. The names start with an underscore to leave them out of `import *`.
INSTALLED_DEFAULTS = """
# Some defaults are different between versions of Django, so use the ones from the installed version. They are copied
# because a project can change them, e.g. `CACHES["default"]["TIMEOUT"] = 60`.
globals().update(
    {
        _name: _deepcopy(getattr(_global_settings, _name))
        for _name in list(globals())
        if _name.isupper() and hasattr(_global_settings, _name)
    }
)

# Django 4.2 doesn't allow `STORAGES` together with the settings it replaced
if hasattr(_global_settings, "DEFAULT_FILE_STORAGE"):
    del STORAGES
"""

BASE_SCHEMA = '''
class BaseSchema(MutableMapping):
    """
    Base schema class for all settings.

    Implements the MutableMapping interface so that schemas can be used for DJango dictionary
    settings.
    """

    def to_dict(self) -> dict[str, Any]:
        # Exclude None values, except where None means something other than the default
        keep_none = {f.name for f in fields(self) if f.metadata.get("keep_none")}

        return {k: v for k, v in asdict(self).items() if v is not None or k in keep_none}

    def copy(self) -> dict[str, Any]:
        # Django calls copy() on each item in CACHES
        return self.to_dict()

    def __getitem__(self, key: str) -> Any:
        # Allow dict-like access: settings.DATABASES['default']['ENGINE']
        if not hasattr(self, key):
            raise KeyError(key)

        return getattr(self, key)

    def __setitem__(self, key: str, value: Any) -> None:
        setattr(self, key, value)

    def __delitem__(self, key: str) -> None:
        # Check if attribute exists first
        if not hasattr(self, key):
            raise KeyError(key)

        # Check if it is a dataclass field
        is_field = any(f.name == key for f in fields(self))
        if is_field:
            setattr(self, key, None)
        else:
            try:
                delattr(self, key)
            except AttributeError:
                raise KeyError(key) from None

    def __iter__(self) -> Iterator[str]:
        seen = set()

        for f in fields(self):
            seen.add(f.name)

            # Include None values to behave like a proper dictionary where keys exist
            yield f.name

        # Handle ad-hoc attributes in __dict__
        for k in self.__dict__:
            if k not in seen and not k.startswith("_"):
                yield k

    def __len__(self) -> int:
        return sum(1 for _ in self)
'''

DOCS_URL = "https://docs.djangoproject.com/en/stable"

# The section titles of labels that are linked to without any text. Other labels are shown as words.
REF_TITLES = {
    "auth-custom-user": "Substituting a custom User model",
    "cross-origin-opener-policy": "Cross-Origin Opener Policy",
    "http-strict-transport-security": "HTTP Strict Transport Security",
    "middleware-ordering": "Middleware ordering",
    "referrer-policy": "Referrer Policy",
    "x-content-type-options": "X-Content-Type-Options: nosniff",
}


def clean_role(match: re.Match) -> str:
    """The plain text for an RST role, e.g. :setting:`DEBUG` or :doc:`/topics/cache`."""
    role, content = match.groups()

    # :role:`Text <target>` -> Text
    if with_text := re.fullmatch(r"(.+?)\s*<[^>]+>", content, re.DOTALL):
        return with_text.group(1)

    if role == "doc":
        return f"{DOCS_URL}{content}/"

    if role == "ref":
        return REF_TITLES.get(content, content.replace("-", " "))

    if role == "rfc":
        return f"RFC {content.split('#')[0]}"

    # :class:`~path.to.Class` -> Class
    if content.startswith("~"):
        return content.rpartition(".")[-1]

    # :meth:`python:ssl.SSLContext` -> ssl.SSLContext
    return content.removeprefix("python:")


def clean_rst(text: str) -> str:
    """Turn RST into text that is readable in an IDE."""
    # Comments, link targets, and the start of the next section
    text = re.sub(
        r"^\.\. (?:_.*(?:\n +http.*)?|setting::.*|code-block::.*|\w+Warning: .*)\n", "", text, flags=re.MULTILINE
    )
    # A backslash separates markup from the text after it, but is not shown
    text = re.sub(r"(?<=`)\\ ?", "", text)
    text = text.replace("’", "'")  # noqa: RUF001
    text = re.sub(r":([a-z]+):`([^`]+)`", clean_role, text)
    # ``content`` -> content
    text = re.sub(r"``([^`]+)``", r"\1", text)
    # `Text`_ -> Text
    text = re.sub(r"`([^`]+)`_", r"\1", text)
    # .. admonition:: Title -> Title, and .. warning:: -> Warning:
    text = re.sub(r"^\.\. admonition:: *", "", text, flags=re.MULTILINE)
    text = re.sub(
        r"^\.\. (?:version)?(added|changed|deprecated):: *(.+)$",
        lambda match: f"{match.group(1).capitalize()} in Django {match.group(2)}:",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(r"^\.\. (\w+)::$", lambda match: f"{match.group(1).capitalize()}:", text, flags=re.MULTILINE)

    # Example:: -> Example:
    return re.sub(r"::$", ":", text, flags=re.MULTILINE)


@dataclass
class Setting:
    """A setting, or a key of a setting with dictionaries, from Django's documentation."""

    name: str
    body: str
    keys: dict[str, "Setting"] = field(default_factory=dict)

    @property
    def default(self) -> Any:
        """The documented default, or `None` if it isn't a Python value."""
        match = re.search(r"^Default: ``(.+?)``", self.body, re.MULTILINE)

        try:
            return ast.literal_eval(match.group(1)) if match else None
        except (SyntaxError, ValueError):
            return None

    @property
    def description(self) -> str:
        # The default is one paragraph, or `Default::` and then an indented block
        default = r"^Default::\n\n(?:(?: +.*)?\n)+|^Default: (?:.+\n)+"
        text = re.sub(default, "", self.body, count=1, flags=re.MULTILINE)

        return re.sub(r"\n{3,}", "\n\n", clean_rst(text)).strip()

    @property
    def summary(self) -> str:
        """The first paragraph, without the introduction of a list."""
        text = " ".join(self.description.split("\n\n")[0].split())

        return re.sub(r"(?<=\.) [^.]*:$", "", text)

    @property
    def allows_none(self) -> bool:
        return "``None``" in re.sub(r"^Default.*$", "", self.body, flags=re.MULTILINE)

    @property
    def is_deprecated(self) -> bool:
        return ".. deprecated::" in self.body

    @property
    def backends(self) -> list[str]:
        return re.findall(r"^\* ``'(django\.[\w.]+)'``", self.body, re.MULTILINE)


def parse_docs(text: str) -> dict[str, Setting]:
    """Parse the settings in Django's `docs/ref/settings.txt`."""
    # The underline is `-` for settings, `~` for the keys of a setting, and `^` for the keys of a key
    heading = re.compile(r"^(\S.*)\n([=~^-])\2{2,}\n", re.MULTILINE)
    matches = list(heading.finditer(text))
    settings: dict[str, Setting] = {}
    parent = None

    for match, next_match in zip(matches, [*matches[1:], None], strict=True):
        name = match.group(1).strip("`") if match.group(1).startswith("``") else ""
        setting = Setting(name, text[match.end() : next_match.start() if next_match else None])

        if match.group(2) in "=-":
            parent = None

            if match.group(2) == "-" and name.isupper():
                parent = settings[name] = setting
        elif match.group(2) == "~" and parent and name.isupper():
            parent.keys[name] = setting

    return settings


def get_type(path: str, default: Any, *, allows_none: bool = False) -> str:
    """The type of a setting, e.g. `DEBUG`, or a key, e.g. `DATABASES.HOST`."""
    types = {list: "list | tuple", tuple: "tuple | list", type(None): "Any"}
    type_hint = TYPES.get(path) or types.get(type(default), type(default).__name__)

    if (default is None or allows_none) and type_hint != "Any" and path not in REQUIRED:
        type_hint += " | None"

    return type_hint


def get_field(path: str, default: Any, description: str, *, allows_none: bool) -> str:
    """The source code for a field of a schema."""
    type_hint = get_type(path, default, allows_none=allows_none)
    code = f"{path.rsplit('.', maxsplit=1)[-1]}: {type_hint}"

    if path not in REQUIRED:
        if isinstance(default, list | tuple | dict):
            factory = type(default).__name__ if not default or "." not in path else f"lambda: {default!r}"
            code += f" = field(default_factory={factory.replace('tuple', 'list')})"
        elif default is not None and "None" in type_hint:
            # `None` has another meaning than the default, so `to_dict()` needs to keep it
            code += f' = field(default={default!r}, metadata={{"keep_none": True}})'
        else:
            code += f" = {default!r}"

    lines = [
        wrapped
        for line in description.splitlines()
        # Keep URLs in one piece
        for wrapped in textwrap.wrap(line, width=100, break_long_words=False, break_on_hyphens=False) or [""]
    ]

    return textwrap.indent("\n".join([code, 'r"""', *lines, '"""']), "    ")


def singular(name: str) -> str:
    return name.removesuffix("S").title()


def get_key_schema(setting: Setting) -> str:
    """The source code for the schema of a setting with dictionaries, e.g. `DatabaseSchema` for `DATABASES`."""
    code = ""
    fields = []

    for key in sorted(setting.keys.values(), key=lambda key: f"{setting.name}.{key.name}" not in REQUIRED):
        path = f"{setting.name}.{key.name}"
        # An empty string is the same as a missing key, so leave it out of `to_dict()`
        default = key.default if key.default != "" else None

        if default is None and TYPES.get(path) == "dict[str, Any]":
            default = {}

        if key.backends:
            name = f"{singular(setting.name)}{key.name.title()}Type"
            code += f"{name} = Literal[{', '.join(map(repr, key.backends))}]\n\n"
            TYPES[path] = f"{name} | str"
        elif default is None and path not in TYPES:
            print(f"Needs a type: {path}")

        fields.append(get_field(path, default, key.summary, allows_none=key.allows_none))

    return f"{code}\n@dataclass\nclass {singular(setting.name)}Schema(BaseSchema):\n" + "\n".join(fields)


def generate(docs: dict[str, Setting], values: dict[str, Any], version: str) -> tuple[str, str]:
    """The source code for schema.py and defaults.py."""
    key_schemas = []
    fields = []
    defaults = []

    for name, setting in docs.items():
        if setting.keys:
            schema = f"{singular(name)}Schema"
            is_list = isinstance(setting.default, list)
            TYPES[name] = f"list[{schema}] | tuple[{schema}, ...]" if is_list else f"dict[str, {schema}]"
            key_schemas.append(get_key_schema(setting))

    # Some settings are only in the documentation, because they have no default
    for name in [*values, *(name for name in docs if name not in values)]:
        setting = docs.get(name) or Setting(name, "")
        value = values.get(name)

        if value is None and name not in TYPES:
            print(f"Needs a type: {name}")

        fields.append((name, get_field(name, value, setting.description, allows_none=setting.allows_none)))

        # Django warns about deprecated settings, even with the default value
        if name in values and not setting.is_deprecated:
            type_hint = get_type(name, value).removesuffix(" | None")
            defaults.append(f'{name}: {type_hint} = {value!r}\nr"""\n{setting.description}\n"""\n')

    fields.sort(key=lambda item: item[0] not in REQUIRED)
    header = f"Generated by scripts/generate_schema.py from Django {version}. Do not edit this file."
    schema_names = [
        "AuthPasswordValidatorSchema",
        *(f"{singular(name)}Schema" for name in values if name in docs and docs[name].keys),
    ]

    schema = [
        f'"""\n{header}\n"""\n',
        "from collections.abc import Callable, Iterator, MutableMapping",
        "from dataclasses import asdict, dataclass, field, fields",
        "from pathlib import Path",
        "from typing import Any, Literal\n\n",
        BASE_SCHEMA,
        AUTH_PASSWORD_VALIDATORS,
        *key_schemas,
        "\n@dataclass\nclass SettingsSchema(BaseSchema):",
        *(code for _, code in fields),
    ]

    return "\n".join(schema) + "\n", "\n".join(
        [
            '"""',
            "Django settings defaults.",
            "Import this module using `from dj_typed_settings.defaults import *` in settings.py",
            "to get IDE autocomplete and Django's actual default values.",
            "",
            header,
            '"""\n',
            "from __future__ import annotations\n",
            "from copy import deepcopy as _deepcopy",
            "from pathlib import Path",
            "from typing import Any  # noqa: F401\n",
            "from django.conf import global_settings as _global_settings\n",
            f"from dj_typed_settings.schema import {', '.join(schema_names)}\n",
            *defaults,
            INSTALLED_DEFAULTS,
        ]
    )


def get_fields(source: str) -> dict[str, str]:
    """The type and default of each field in schema.py."""
    return {
        f"{node.name}.{ast.unparse(item.target)}": f"{ast.unparse(item.annotation)} = "
        f"{ast.unparse(item.value) if item.value else 'required'}"
        for node in ast.parse(source).body
        if isinstance(node, ast.ClassDef)
        for item in node.body
        if isinstance(item, ast.AnnAssign)
    }


def print_changes(old: dict[str, str], new: dict[str, str]) -> None:
    for name in sorted(old.keys() | new.keys()):
        if name not in old:
            print(f"Added:   {name}: {new[name]}")
        elif name not in new:
            print(f"Removed: {name}")
        elif old[name] != new[name]:
            print(f"Changed: {name}: {old[name]}\n      -> {new[name]}")


def main() -> None:
    import django  # noqa: PLC0415
    from django.conf import global_settings  # noqa: PLC0415

    version = django.get_version()
    print(f"Django {version}")

    with urllib.request.urlopen(SETTINGS_DOCS_URL.format(version=version)) as response:  # noqa: S310
        docs = parse_docs(response.read().decode())

    values = {name: value for name, value in vars(global_settings).items() if name.isupper()}
    paths = [OUTPUT_DIR / "schema.py", OUTPUT_DIR / "defaults.py"]
    old = get_fields(paths[0].read_text())

    for path, source in zip(paths, generate(docs, values, version), strict=True):
        path.write_text(source)

    config = str(OUTPUT_DIR.parent.parent / "pyproject.toml")

    for command in (["check", "--fix", "--silent", "--exit-zero"], ["format", "--quiet"]):
        subprocess.run([sys.executable, "-m", "ruff", *command, "--config", config, *map(str, paths)], check=True)  # noqa: S603

    print_changes(old, get_fields(paths[0].read_text()))


if __name__ == "__main__":
    main()
