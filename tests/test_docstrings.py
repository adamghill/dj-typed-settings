import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="module")
def clean_rst():
    spec = importlib.util.spec_from_file_location("generate_schema", ROOT / "scripts" / "generate_schema.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module.clean_rst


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
        (".. admonition:: Is it merged?\n\n    No.", "Is it merged?\n\n    No."),
    ],
)
def test_clean_rst(clean_rst, rst, expected):
    assert clean_rst(rst) == expected


@pytest.mark.parametrize("name", ["schema.py", "defaults.py"])
def test_no_rst_in_generated_files(name):
    source = (ROOT / "src" / "dj_typed_settings" / name).read_text()

    assert re.findall(r":[a-z]+:`.*|``.*|^\s*\.\. .*|.*::$|.*\\ .*|https://\S*-$", source, re.MULTILINE) == []
