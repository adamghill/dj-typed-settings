import importlib.util
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="module")
def generator():
    spec = importlib.util.spec_from_file_location("generate_schema", ROOT / "scripts" / "generate_schema.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)

    return module


@pytest.mark.parametrize(
    "rst, expected",
    [
        ("Set :setting:`DEBUG` to ``True``.", "Set DEBUG to True."),
        ("See :doc:`/topics/cache`.", "See https://docs.djangoproject.com/en/stable/topics/cache/."),
        ("the :ref:`cache\nmiddleware <the-per-site-cache>`", "the cache\nmiddleware"),
        ("the :ref:`referrer-policy` header", "the Referrer Policy header"),
        (":class:`~django.contrib.auth.views.LoginView`", "LoginView"),
        (":meth:`python:ssl.SSLContext.wrap_socket`", "ssl.SSLContext.wrap_socket"),
        (":rfc:`7239#section-5.3`", "RFC 7239"),
        ("``'``:class:`storage.Files`\\ ``'``", "'storage.Files'"),
        ("The `SameSite`_ flag", "The SameSite flag"),
        ("For example::\n\n    A = 1", "For example:\n\n    A = 1"),
        (".. warning::\n\n    Careful.", "Warning:\n\n    Careful."),
        (".. deprecated:: 6.1\n\n    Use B.", "Deprecated in Django 6.1:\n\n    Use B."),
        ("See `it`_.\n\n.. _it: https://example.com\n", "See it.\n\n"),
        (".. admonition:: Is it merged?\n\n    No.", "Is it merged?\n\n    No."),
    ],
)
def test_clean_rst(generator, rst, expected):
    assert generator.clean_rst(rst) == expected


@pytest.mark.parametrize("name", ["schema.py", "defaults.py"])
def test_no_rst_in_generated_files(name):
    source = (ROOT / "src" / "dj_typed_settings" / name).read_text()

    assert re.findall(r":[a-z]+:`.*|``.*|^\s*\.\. .*|.*::$|.*\\ .*|https://\S*-$", source, re.MULTILINE) == []


DOCS = """
``THINGS``
----------

Default: ``{}`` (Empty dictionary)

The things to use.

.. setting:: THINGS-AGE

``AGE``
~~~~~~~

Default: ``60``

The age in seconds. Use ``None`` for no limit.

More about the age.

.. setting:: THINGS-NEW

``NEW``
~~~~~~~

Something without a default. The options are:

* ``'a'``

``OLD``
-------

Default: ``True``

.. deprecated:: 6.1

    Use ``THINGS``.
"""


def test_generate(generator, capsys):
    docs = generator.parse_docs(DOCS)
    schema, defaults = generator.generate(docs, {"THINGS": {}, "OLD": True, "TIMES": 60 * 60}, "6.1")

    fields = generator.get_fields(schema)
    assert fields["ThingSchema.AGE"] == "int | None = field(default=60, metadata={'keep_none': True})"
    assert fields["ThingSchema.NEW"] == "Any = None"
    assert fields["SettingsSchema.THINGS"] == "dict[str, ThingSchema] = field(default_factory=dict)"
    assert fields["SettingsSchema.OLD"] == "bool = True"
    assert docs["THINGS"].keys["AGE"].summary == "The age in seconds. Use None for no limit."
    assert docs["THINGS"].keys["NEW"].summary == "Something without a default."

    assert "THINGS: dict[str, ThingSchema] = {}" in defaults
    assert "TIMES: int = 3600" in defaults
    assert "OLD" not in defaults

    assert capsys.readouterr().out == "Needs a type: THINGS.NEW\n"
