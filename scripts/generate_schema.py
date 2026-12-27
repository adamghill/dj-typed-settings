import argparse
import ast
import inspect
import json
import re
import sys
import textwrap
import urllib.request
from datetime import datetime
from pathlib import Path

URL = "https://raw.githubusercontent.com/django/django/main/django/conf/global_settings.py"
OUTPUT_FILE = Path(__file__).parent.parent / "src" / "dj_typed_settings" / "schema.py"
DEFAULTS_OUTPUT_FILE = Path(__file__).parent.parent / "src" / "dj_typed_settings" / "defaults.py"

TEMPLATE_BACKENDS = [
    "django.template.backends.django.DjangoTemplates",
    "django.template.backends.jinja2.Jinja2",
]

TASK_BACKENDS = [
    "django.tasks.backends.immediate.ImmediateBackend",
    "django.tasks.backends.dummy.DummyBackend",
]

CACHE_BACKENDS = [
    "django.core.cache.backends.db.DatabaseCache",
    "django.core.cache.backends.dummy.DummyCache",
    "django.core.cache.backends.filebased.FileBasedCache",
    "django.core.cache.backends.locmem.LocMemCache",
    "django.core.cache.backends.memcached.PyMemcacheCache",
    "django.core.cache.backends.memcached.PyLibMCCache",
    "django.core.cache.backends.redis.RedisCache",
]

DATABASE_ENGINES = [
    "django.db.backends.postgresql",
    "django.db.backends.mysql",
    "django.db.backends.sqlite3",
    "django.db.backends.oracle",
]

AUTH_PASSWORD_VALIDATORS = [
    "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    "django.contrib.auth.password_validation.MinimumLengthValidator",
    "django.contrib.auth.password_validation.CommonPasswordValidator",
    "django.contrib.auth.password_validation.NumericPasswordValidator",
]

# Manual overrides for settings that inference can't handle perfectly (e.g., None defaults)
TYPE_OVERRIDES = {
    "STATIC_ROOT": "str | Path | None",
    "STATIC_URL": "str | None",
    "MEDIA_ROOT": "str | Path | None",
    "MEDIA_URL": "str | None",
    "FORCE_SCRIPT_NAME": "str | None",
    "WSGI_APPLICATION": "str | None",
    "ASGI_APPLICATION": "str | None",
    "LANGUAGE_COOKIE_AGE": "int | None",
    "LANGUAGE_COOKIE_DOMAIN": "str | None",
    "LANGUAGE_COOKIE_SAMESITE": "str | None",
    "SECURE_SSL_HOST": "str | None",
    "LOGOUT_REDIRECT_URL": "str | None",
    "FORMAT_MODULE_PATH": "str | None",
    "FILE_UPLOAD_TEMP_DIR": "str | Path | None",
    "FILE_UPLOAD_DIRECTORY_PERMISSIONS": "int | None",
    "SESSION_FILE_PATH": "str | Path | None",
    "CSRF_COOKIE_DOMAIN": "str | None",
    "EMAIL_TIMEOUT": "int | None",
    "EMAIL_SSL_CERTFILE": "str | None",
    "EMAIL_SSL_KEYFILE": "str | None",
    "SECURE_PROXY_SSL_HEADER": "tuple | list | None",
    "MANAGERS": "list[tuple[str, str]] | tuple[tuple[str, str], ...]",
    "ADMINS": "list[tuple[str, str]] | tuple[tuple[str, str], ...]",
    "DATABASES": "dict[str, DatabaseSchema]",
    "CACHES": "dict[str, CacheSchema]",
    "TEMPLATES": "list[TemplateSchema] | tuple[TemplateSchema, ...]",
    "AUTH_PASSWORD_VALIDATORS": "list[AuthPasswordValidatorSchema] | tuple[AuthPasswordValidatorSchema, ...]",
    "INSTALLED_APPS": "list[str] | tuple[str, ...]",
    "MIDDLEWARE": "list[str] | tuple[str, ...]",
    "AUTHENTICATION_BACKENDS": "list[str] | tuple[str, ...]",
    "STATICFILES_DIRS": "list[str | Path] | tuple[str | Path, ...]",
    "LOCALE_PATHS": "list[str | Path] | tuple[str | Path, ...]",
    "FIXTURE_DIRS": "list[str | Path] | tuple[str | Path, ...]",
    "TASKS": "dict[str, TaskSchema]",
}

REQUIRED_SETTINGS = ["SECRET_KEY"]

# Manual overrides for default values
# We store RAW values here. The generator will use repr() to write them to defaults.py
DEFAULTS_OVERRIDES = {
    "LANGUAGES": [
        ("af", "Afrikaans"),
        ("ar", "Arabic"),
        ("ar-dz", "Algerian Arabic"),
        ("ast", "Asturian"),
        ("az", "Azerbaijani"),
        ("bg", "Bulgarian"),
        ("be", "Belarusian"),
        ("bn", "Bengali"),
        ("br", "Breton"),
        ("bs", "Bosnian"),
        ("ca", "Catalan"),
        ("ckb", "Central Kurdish (Sorani)"),
        ("cs", "Czech"),
        ("cy", "Welsh"),
        ("da", "Danish"),
        ("de", "German"),
        ("dsb", "Lower Sorbian"),
        ("el", "Greek"),
        ("en", "English"),
        ("en-au", "Australian English"),
        ("en-gb", "British English"),
        ("eo", "Esperanto"),
        ("es", "Spanish"),
        ("es-ar", "Argentinian Spanish"),
        ("es-co", "Colombian Spanish"),
        ("es-mx", "Mexican Spanish"),
        ("es-ni", "Nicaraguan Spanish"),
        ("es-ve", "Venezuelan Spanish"),
        ("et", "Estonian"),
        ("eu", "Basque"),
        ("fa", "Persian"),
        ("fi", "Finnish"),
        ("fr", "French"),
        ("fy", "Frisian"),
        ("ga", "Irish"),
        ("gd", "Scottish Gaelic"),
        ("gl", "Galician"),
        ("he", "Hebrew"),
        ("hi", "Hindi"),
        ("hr", "Croatian"),
        ("hsb", "Upper Sorbian"),
        ("hu", "Hungarian"),
        ("hy", "Armenian"),
        ("ia", "Interlingua"),
        ("id", "Indonesian"),
        ("ig", "Igbo"),
        ("io", "Ido"),
        ("is", "Icelandic"),
        ("it", "Italian"),
        ("ja", "Japanese"),
        ("ka", "Georgian"),
        ("kab", "Kabyle"),
        ("kk", "Kazakh"),
        ("km", "Khmer"),
        ("kn", "Kannada"),
        ("ko", "Korean"),
        ("ky", "Kyrgyz"),
        ("lb", "Luxembourgish"),
        ("lt", "Lithuanian"),
        ("lv", "Latvian"),
        ("mk", "Macedonian"),
        ("ml", "Malayalam"),
        ("mn", "Mongolian"),
        ("mr", "Marathi"),
        ("ms", "Malay"),
        ("my", "Burmese"),
        ("nb", "Norwegian Bokmål"),
        ("ne", "Nepali"),
        ("nl", "Dutch"),
        ("nn", "Norwegian Nynorsk"),
        ("os", "Ossetic"),
        ("pa", "Punjabi"),
        ("pl", "Polish"),
        ("pt", "Portuguese"),
        ("pt-br", "Brazilian Portuguese"),
        ("ro", "Romanian"),
        ("ru", "Russian"),
        ("sk", "Slovak"),
        ("sl", "Slovenian"),
        ("sq", "Albanian"),
        ("sr", "Serbian"),
        ("sr-latn", "Serbian Latin"),
        ("sv", "Swedish"),
        ("sw", "Swahili"),
        ("ta", "Tamil"),
        ("te", "Telugu"),
        ("tg", "Tajik"),
        ("th", "Thai"),
        ("tk", "Turkmen"),
        ("tr", "Turkish"),
        ("tt", "Tatar"),
        ("udm", "Udmurt"),
        ("ug", "Uyghur"),
        ("uk", "Ukrainian"),
        ("ur", "Urdu"),
        ("uz", "Uzbek"),
        ("vi", "Vietnamese"),
        ("zh-hans", "Simplified Chinese"),
        ("zh-hant", "Traditional Chinese"),
    ],
}

# Manual overrides for docstrings when they are missing or poor in the source
DOCSTRING_OVERRIDES = {
    "DEBUG": """
A boolean that turns on/off debug mode.
""".strip(),
    "INTERNAL_IPS": """
List of IP addresses, as strings.
""".strip(),
    "LANGUAGES": """
A list of all available languages. The list is a list of two-tuples in the
format (language code, language name) - for example, ('ja', 'Japanese').
This setting is used to determine which languages are available for language
selection.
""".strip(),
    "LANGUAGE_COOKIE_AGE": """
The age of the language cookie, in seconds.
""".strip(),
    "LANGUAGE_COOKIE_DOMAIN": """
The domain to use for the language cookie. Set this to a string such as
``"example.com"`` for cross-domain cookies, or use ``None`` for a standard
domain cookie.

Be cautious when updating this setting on a production site. If you update
this setting to enable cross-domain cookies on a site that previously used
standard domain cookies, existing user cookies that have the old domain
will not be updated. This will result in site users being unable to switch
the language as long as these cookies persist. The only safe and reliable
option to perform the switch is to change the language cookie name
permanently (via the :setting:`LANGUAGE_COOKIE_NAME` setting) and to add
a middleware that copies the value from the old cookie to a new one and then
deletes the old one.
""".strip(),
    "LANGUAGE_COOKIE_NAME": """
The name of the cookie to use for the language cookie. This can be whatever
you want (as long as it's different from the other cookie names in your
application). See :doc:`/topics/i18n/index`.
""".strip(),
    "LANGUAGE_COOKIE_PATH": """
The path set on the language cookie. This should either match the URL path of
your Django installation or be a parent of that path.

This is useful if you have multiple Django instances running under the same
hostname. They can use different cookie paths and each instance will only see
its own language cookie.

Be cautious when updating this setting on a production site. If you update this
setting to use a deeper path than it previously used, existing user cookies
that have the old path will not be updated. This will result in site users
being unable to switch the language as long as these cookies persist. The only
safe and reliable option to perform the switch is to change the language cookie
name permanently (via the :setting:`LANGUAGE_COOKIE_NAME` setting), and to add
a middleware that copies the value from the old cookie to a new one and then
deletes the one.
""".strip(),
    "LANGUAGE_COOKIE_SECURE": """
Whether to use a secure cookie for the language cookie. If this is set to
``True``, the cookie will be marked as "secure", which means browsers may
ensure that the cookie is only sent under an HTTPS connection.
""".strip(),
    "LANGUAGE_COOKIE_HTTPONLY": """
Whether to use ``HttpOnly`` flag on the language cookie. If this is set to
``True``, client-side JavaScript will not be able to access the language
cookie.

See :setting:`SESSION_COOKIE_HTTPONLY` for details on ``HttpOnly``.
""".strip(),
    "LANGUAGE_COOKIE_SAMESITE": """
The value of the `SameSite`_ flag on the language cookie. This flag prevents
the cookie from being sent in cross-site requests.

See :setting:`SESSION_COOKIE_SAMESITE` for details about ``SameSite``.
""".strip(),
    "ABSOLUTE_URL_OVERRIDES": """
A dictionary mapping ``"app_label.model_name"`` strings to functions that take
a model object and return its URL. This is a way of inserting or overriding
``get_absolute_url()`` methods on a per-installation basis. Example::

    ABSOLUTE_URL_OVERRIDES = {
        "blogs.blog": lambda o: "/blogs/%s/" % o.slug,
        "news.story": lambda o: "/stories/%s/%s/" % (o.pub_year, o.slug),
    }

The model name used in this setting should be all lowercase, regardless of the
case of the actual model class name.
""".strip(),
    "STORAGES": r"""
A dictionary containing the settings for all storages to be used with Django.
It is a nested dictionary whose contents map a storage alias to a dictionary
containing the options for an individual storage.

Storages can have any alias you choose. However, there are two aliases with
special significance:

* ``default`` for :doc:`managing files </topics/files>`.
  ``'``:class:`django.core.files.storage.FileSystemStorage`\ ``'`` is the
  default storage engine.
* ``staticfiles`` for :doc:`managing static files </ref/contrib/staticfiles>`.
  ``'``:class:`django.contrib.staticfiles.storage.StaticFilesStorage`\ ``'`` is
  the default storage engine.

The following is an example ``settings.py`` snippet defining a custom file
storage called ``example``::

    STORAGES = {
        # ...
        "example": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
            "OPTIONS": {
                "location": "/example",
                "base_url": "/example/",
            },
        },
    }

``OPTIONS`` are passed to the ``BACKEND`` on initialization in ``**kwargs``.

A ready-to-use instance of the storage backends can be retrieved from
:data:`django.core.files.storage.storages`. Use a key corresponding to the
backend definition in :setting:`STORAGES`.

.. admonition:: Is my value merged with the default value?

    Defining this setting overrides the default value and is *not* merged with
    it.
""".strip(),
    "DEFAULT_INDEX_TABLESPACE": """
Default tablespace to use for indexes on fields that don't specify
one, if the backend supports it (see :doc:`/topics/db/tablespaces`).
""".strip(),
    "USE_X_FORWARDED_HOST": """
A boolean that specifies whether to use the ``X-Forwarded-Host`` header in
preference to the ``Host`` header. This should only be enabled if a proxy
which sets this header is in use.

This setting takes priority over :setting:`USE_X_FORWARDED_PORT`. Per
:rfc:`7239#section-5.3`, the ``X-Forwarded-Host`` header can include the port
number, in which case you shouldn't use :setting:`USE_X_FORWARDED_PORT`.
""".strip(),
    "USE_X_FORWARDED_PORT": """
A boolean that specifies whether to use the ``X-Forwarded-Port`` header in
preference to the ``SERVER_PORT`` ``META`` variable. This should only be
enabled if a proxy which sets this header is in use.

:setting:`USE_X_FORWARDED_HOST` takes priority over this setting.
""".strip(),
    "CACHE_MIDDLEWARE_KEY_PREFIX": """
A string which will be prefixed to the cache keys generated by the :ref:`cache
middleware <the-per-site-cache>`. This prefix is combined with the
:setting:`KEY_PREFIX <CACHES-KEY_PREFIX>` setting; it does not replace it.

See :doc:`/topics/cache`.
""".strip(),
    "CACHE_MIDDLEWARE_SECONDS": """
The default integer number of seconds to cache a page for the
:ref:`cache middleware <the-per-site-cache>`.

See :doc:`/topics/cache`.
""".strip(),
    "CACHE_MIDDLEWARE_ALIAS": """
The cache connection to use for the :ref:`cache middleware
<the-per-site-cache>`.
""".strip(),
    "AUTH_USER_MODEL": """
The model to use to represent a User. See :ref:`auth-custom-user`.

.. warning::
    You cannot change the AUTH_USER_MODEL setting during the lifetime of
    a project (i.e. once you have made and migrated models that depend on it)
    without serious effort. It is intended to be set at the project start,
    and the model it refers to must be available in the first migration of
    the app that it lives in.
    See :ref:`auth-custom-user` for more details.
""".strip(),
    "LOGIN_URL": """
The URL or :ref:`named URL pattern <naming-url-patterns>` where requests are
redirected for login when using the
:func:`~django.contrib.auth.decorators.login_required` decorator,
:class:`~django.contrib.auth.mixins.LoginRequiredMixin`,
:class:`~django.contrib.auth.mixins.AccessMixin`, or when
:class:`~django.contrib.auth.middleware.LoginRequiredMiddleware` is installed.
""".strip(),
    "LOGIN_REDIRECT_URL": """
The URL or :ref:`named URL pattern <naming-url-patterns>` where requests are
redirected after login when the :class:`~django.contrib.auth.views.LoginView`
doesn't get a ``next`` GET parameter.
""".strip(),
    "SIGNING_BACKEND": """
The backend used for signing cookies and other data.

See also the :doc:`/topics/signing` documentation.
""".strip(),
    "CSRF_COOKIE_AGE": """
The age of CSRF cookies, in seconds.

The reason for setting a long-lived expiration time is to avoid problems in
the case of a user closing a browser or bookmarking a page and then loading
that page from a browser cache. Without persistent cookies, the form submission
would fail in this case.

Some browsers (specifically Internet Explorer) can disallow the use of
persistent cookies or can have the indexes to the cookie jar corrupted on disk,
thereby causing CSRF protection checks to (sometimes intermittently) fail.
Change this setting to ``None`` to use session-based CSRF cookies, which
keep the cookies in-memory instead of on persistent storage.
""".strip(),
    "CSRF_COOKIE_DOMAIN": """
The domain to be used when setting the CSRF cookie. This can be useful for
easily allowing cross-subdomain requests to be excluded from the normal cross
site request forgery protection. It should be set to a string such as
``".example.com"`` to allow a POST request from a form on one subdomain to be
accepted by a view served from another subdomain.

Please note that the presence of this setting does not imply that Django's CSRF
protection is safe from cross-subdomain attacks by default - please see the
:ref:`CSRF limitations <csrf-limitations>` section.
""".strip(),
    "CSRF_COOKIE_PATH": """
The path set on the CSRF cookie. This should either match the URL path of your
Django installation or be a parent of that path.

This is useful if you have multiple Django instances running under the same
hostname. They can use different cookie paths, and each instance will only see
its own CSRF cookie.
""".strip(),
    "CSRF_COOKIE_SECURE": """
Whether to use a secure cookie for the CSRF cookie. If this is set to ``True``,
the cookie will be marked as "secure", which means browsers may ensure that the
cookie is only sent with an HTTPS connection.
""".strip(),
    "CSRF_COOKIE_HTTPONLY": """
Whether to use ``HttpOnly`` flag on the CSRF cookie. If this is set to
``True``, client-side JavaScript will not be able to access the CSRF cookie.

Designating the CSRF cookie as ``HttpOnly`` doesn't offer any practical
protection because CSRF is only to protect against cross-domain attacks. If an
attacker can read the cookie via JavaScript, they're already on the same domain
as far as the browser knows, so they can do anything they like anyway. (XSS is
a much bigger hole than CSRF.)

Although the setting offers little practical benefit, it's sometimes required
by security auditors.

If you enable this and need to send the value of the CSRF token with an AJAX
request, your JavaScript must pull the value :ref:`from a hidden CSRF token
form input <acquiring-csrf-token-from-html>` instead of :ref:`from the cookie
<acquiring-csrf-token-from-cookie>`.

See :setting:`SESSION_COOKIE_HTTPONLY` for details on ``HttpOnly``.
""".strip(),
    "CSRF_COOKIE_SAMESITE": """
The value of the `SameSite`_ flag on the CSRF cookie. This flag prevents the
cookie from being sent in cross-site requests.

See :setting:`SESSION_COOKIE_SAMESITE` for details about ``SameSite``.
""".strip(),
    "CSRF_HEADER_NAME": """
The name of the request header used for CSRF authentication.

As with other HTTP headers in ``request.META``, the header name received from
the server is normalized by converting all characters to uppercase, replacing
any hyphens with underscores, and adding an ``'HTTP_'`` prefix to the name.
For example, if your client sends a ``'X-XSRF-TOKEN'`` header, the setting
should be ``'HTTP_X_XSRF_TOKEN'``.
""".strip(),
    "CSRF_TRUSTED_ORIGINS": """
A list of trusted origins for unsafe requests (e.g. ``POST``).

For requests that include the ``Origin`` header, Django's CSRF protection
requires that header match the origin present in the ``Host`` header.

For a secure (determined by :meth:`~django.http.HttpRequest.is_secure`) unsafe
request that doesn't include the ``Origin`` header, the request must include a
``Referer`` header that matches the origin in the ``Host`` header.

These checks prevent, for example, a ``POST`` request from
``subdomain.example.com`` from succeeding against ``api.example.com``. If you
need cross-origin unsafe requests, continuing the example, add
``'https://subdomain.example.com'`` to this list (and/or ``http://...`` if
requests originate from an insecure page).

The setting also supports subdomains, so you could add
``'https://*.example.com'``, for example, to allow access from all subdomains
of ``example.com``.
""".strip(),
    "CSRF_USE_SESSIONS": """
Whether to store the CSRF token in the user's session instead of in a cookie.
It requires the use of :mod:`django.contrib.sessions`.

Storing the CSRF token in a cookie (Django's default) is safe, but storing it
in the session is common practice in other web frameworks and therefore
sometimes demanded by security auditors.

Since the :ref:`default error views <error-views>` require the CSRF token,
:class:`~django.contrib.sessions.middleware.SessionMiddleware` must appear in
:setting:`MIDDLEWARE` before any middleware that may raise an exception to
trigger an error view (such as :exc:`~django.core.exceptions.PermissionDenied`)
if you're using ``CSRF_USE_SESSIONS``. See :ref:`middleware-ordering`.
""".strip(),
    "SECURE_CONTENT_TYPE_NOSNIFF": """
If ``True``, the :class:`~django.middleware.security.SecurityMiddleware`
sets the :ref:`x-content-type-options` header on all responses that do not
already have it.
""".strip(),
    "SECURE_CROSS_ORIGIN_OPENER_POLICY": """
Unless set to ``None``, the
:class:`~django.middleware.security.SecurityMiddleware` sets the
:ref:`cross-origin-opener-policy` header on all responses that do not already
have it to the value provided.
""".strip(),
    "SECURE_HSTS_INCLUDE_SUBDOMAINS": """
If ``True``, the :class:`~django.middleware.security.SecurityMiddleware` adds
the ``includeSubDomains`` directive to the
:ref:`http-strict-transport-security` header. It has no effect unless
:setting:`SECURE_HSTS_SECONDS` is set to a non-zero value.

.. warning::
    Setting this incorrectly can irreversibly (for the value of
    :setting:`SECURE_HSTS_SECONDS`) break your site. Read the
    :ref:`http-strict-transport-security` documentation first.
""".strip(),
    "SECURE_HSTS_PRELOAD": """
If ``True``, the :class:`~django.middleware.security.SecurityMiddleware` adds
the ``preload`` directive to the :ref:`http-strict-transport-security`
header. It has no effect unless :setting:`SECURE_HSTS_SECONDS` is set to a
non-zero value.
""".strip(),
    "SECURE_HSTS_SECONDS": """
If set to a non-zero integer value, the
:class:`~django.middleware.security.SecurityMiddleware` sets the
:ref:`http-strict-transport-security` header on all responses that do not
already have it.

.. warning::
    Setting this incorrectly can irreversibly (for some time) break your site.
    Read the :ref:`http-strict-transport-security` documentation first.
""".strip(),
    "SECURE_REDIRECT_EXEMPT": """
If a URL path matches a regular expression in this list, the request will not
be redirected to HTTPS. The
:class:`~django.middleware.security.SecurityMiddleware` strips leading slashes
from URL paths, so patterns shouldn't include them, e.g.
``SECURE_REDIRECT_EXEMPT = [r'^no-ssl/$', …]``. If
:setting:`SECURE_SSL_REDIRECT` is ``False``, this setting has no effect.
""".strip(),
    "SECURE_REFERRER_POLICY": """
If configured, the :class:`~django.middleware.security.SecurityMiddleware` sets
the :ref:`referrer-policy` header on all responses that do not already have it
to the value provided.
""".strip(),
    "SECURE_SSL_HOST": """
If a string (e.g. ``secure.example.com``), all SSL redirects will be directed
to this host rather than the originally-requested host (e.g.
``www.example.com``). If :setting:`SECURE_SSL_REDIRECT` is ``False``, this
setting has no effect.
""".strip(),
    "SECURE_SSL_REDIRECT": """
If ``True``, the :class:`~django.middleware.security.SecurityMiddleware`
:ref:`redirects <ssl-redirect>` all non-HTTPS requests to HTTPS (except for
those URLs matching a regular expression listed in
:setting:`SECURE_REDIRECT_EXEMPT`).

.. note::

   If turning this to ``True`` causes infinite redirects, it probably means
   your site is running behind a proxy and can't tell which requests are secure
   and which are not. Your proxy likely sets a header to indicate secure
   requests; you can correct the problem by finding out what that header is and
   configuring the :setting:`SECURE_PROXY_SSL_HEADER` setting accordingly.
""".strip(),
    "EMAIL_HOST_PASSWORD": """
Password to use for the SMTP server defined in :setting:`EMAIL_HOST`. This
setting is used in conjunction with :setting:`EMAIL_HOST_USER` when
authenticating to the SMTP server. If either of these settings is empty,
Django won't attempt authentication.

See also :setting:`EMAIL_HOST_USER`.
""".strip(),
    "EMAIL_USE_TLS": """
Whether to use a TLS (secure) connection when talking to the SMTP server.
This is used for explicit TLS connections, generally on port 587. If you are
experiencing hanging connections, see the implicit TLS setting
:setting:`EMAIL_USE_SSL`.
""".strip(),
    "EMAIL_USE_SSL": """
Whether to use an implicit TLS (secure) connection when talking to the SMTP
server. In most email documentation this type of TLS connection is referred
to as SSL. It is generally used on port 465. If you are experiencing problems,
see the explicit TLS setting :setting:`EMAIL_USE_TLS`.

Note that :setting:`EMAIL_USE_TLS`/:setting:`EMAIL_USE_SSL` are mutually
exclusive, so only set one of those settings to ``True``.
""".strip(),
    "EMAIL_SSL_CERTFILE": """
If :setting:`EMAIL_USE_SSL` or :setting:`EMAIL_USE_TLS` is ``True`` and the
secure connection to the SMTP server requires client authentication, use this
setting to specify the path to a PEM-formatted certificate chain file, which
must be used in conjunction with :setting:`EMAIL_SSL_KEYFILE`.

``EMAIL_SSL_CERTFILE`` should not be used with a self-signed server certificate
or a certificate from a private certificate authority (CA). In such cases, the
server's certificate (or the root certificate of the private CA) should be
installed into the system's CA bundle. This can be done by following
platform-specific instructions for installing a root CA certificate,
or by using OpenSSL's ``SSL_CERT_FILE`` or ``SSL_CERT_DIR`` environment
variables to specify a custom certificate bundle (if modifying the system
bundle is not possible or desired).

For more complex scenarios, the SMTP
:class:`~django.core.mail.backends.smtp.EmailBackend` can be subclassed to add
root certificates to its ``ssl_context`` using
:meth:`python:ssl.SSLContext.load_verify_locations`.
""".strip(),
    "EMAIL_SSL_KEYFILE": """
If :setting:`EMAIL_USE_SSL` or :setting:`EMAIL_USE_TLS` is ``True``, you can
optionally specify the path to a PEM-formatted private key file for client
authentication of the SSL connection along with :setting:`EMAIL_SSL_CERTFILE`.

Note that setting :setting:`EMAIL_SSL_CERTFILE` and
:setting:`EMAIL_SSL_KEYFILE` doesn't result in any certificate checking.
They're passed to the underlying SSL connection. Please refer to the
documentation of Python's :meth:`python:ssl.SSLContext.wrap_socket` function
for details on how the certificate chain file and private key file are handled.
""".strip(),
    "EMAIL_TIMEOUT": """
Specifies a timeout in seconds for blocking operations like the connection
attempt.
""".strip(),
    "TEMPLATES": r"""
A list containing the settings for all template engines to be used with
Django. Each item of the list is a dictionary containing the options for an
individual engine.

Here's a setup that tells the Django template engine to load templates from the
``templates`` subdirectory inside each installed application::

    TEMPLATES = [
        {
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "APP_DIRS": True,
        },
    ]
""".strip(),
}


def infer_type(node):
    if isinstance(node, ast.Constant):
        if node.value is None:
            return "Any | None"
        return type(node.value).__name__
    elif isinstance(node, ast.List):
        return "list | tuple"
    elif isinstance(node, ast.Dict):
        return "dict"
    elif isinstance(node, ast.Tuple):
        return "tuple | list"
    elif isinstance(node, ast.Name):
        if node.id in ["True", "False"]:
            return "bool"
    elif isinstance(node, ast.BinOp | ast.UnaryOp):
        try:
            val = eval(compile(ast.Expression(node), "", "eval"))  # noqa: S307
            return type(val).__name__
        except:  # noqa: E722
            return "Any"
    return "Any"


def extract_default_value(node):
    """Extract the default value from an AST node as a Python literal string."""
    if isinstance(node, ast.Constant):
        value = node.value
        if value is None:
            return "None"
        elif isinstance(value, str):
            return json.dumps(value)
        elif isinstance(value, int | float | bool):
            return str(value)
        return None
    elif isinstance(node, ast.List):
        if len(node.elts) == 0:
            return "[]"
        try:
            elements = []
            for elt in node.elts:
                if isinstance(elt, ast.Constant):
                    if isinstance(elt.value, str):
                        elements.append(json.dumps(elt.value))
                    else:
                        elements.append(repr(elt.value))
                elif isinstance(elt, ast.Tuple):
                    return None
                else:
                    return None
            return "[\n    " + ",\n    ".join(elements) + ",\n]"
        except:  # noqa: E722
            return None
    elif isinstance(node, ast.Dict):
        if len(node.keys) == 0:
            return "{}"
        return None
    elif isinstance(node, ast.Tuple):
        if len(node.elts) == 0:
            return "()"
        try:
            elements = []
            for elt in node.elts:
                if isinstance(elt, ast.Constant):
                    if isinstance(elt.value, str):
                        elements.append(json.dumps(elt.value))
                    else:
                        elements.append(repr(elt.value))
                else:
                    return None
            return "(\n    " + ",\n    ".join(elements) + ",\n)"
        except:  # noqa: E722
            return None
    elif isinstance(node, ast.Name):
        if node.id in ["True", "False"]:
            return node.id
        return None
    return None


def get_autocomplete_type(type_hint: str, *, has_default: bool) -> str:
    """Convert validation type to stricter autocomplete type."""
    if not has_default:
        return type_hint
    if " | None" in type_hint:
        type_hint = type_hint.replace(" | None", "")
    return type_hint


DOCS_URL = "https://docs.djangoproject.com/en/stable"

# The section title of each label that is linked to without any text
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
    if with_text := re.fullmatch(r"(.+?)\s+<[^>]+>", content, re.DOTALL):
        return with_text.group(1)

    if role == "doc":
        return f"{DOCS_URL}{content}/"

    if role == "ref":
        return REF_TITLES[content]

    if role == "rfc":
        return f"RFC {content.split('#')[0]}"

    # :class:`~path.to.Class` -> Class
    if content.startswith("~"):
        return content.rsplit(".", 1)[-1]

    # :meth:`python:ssl.SSLContext` -> ssl.SSLContext
    return content.removeprefix("python:")


def clean_rst(text: str) -> str:
    """Turn RST into text that is readable in an IDE."""
    # Escaped spaces separate markup, but are not shown
    text = text.replace("\\ ", "")
    text = re.sub(r":([a-z]+):`([^`]+)`", clean_role, text)
    # ``content`` -> content
    text = re.sub(r"``([^`]+)``", r"\1", text)
    # `Text`_ -> Text
    text = re.sub(r"`([^`]+)`_", r"\1", text)
    # .. admonition:: Title -> Title, and .. warning:: -> Warning:
    text = re.sub(r"^\.\. admonition:: *", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\.\. (\w+)::$", lambda match: f"{match.group(1).capitalize()}:", text, flags=re.MULTILINE)

    # Example:: -> Example:
    return re.sub(r"::$", ":", text, flags=re.MULTILINE)


def extract_docstring(lines, lineno):
    """Extract comments preceding the assignment as a docstring."""
    comments = []
    # Look backwards from the line before assignment
    idx = lineno - 2  # lineno is 1-indexed

    # First, skip backwards over blank lines to find the *end* of the comment block
    while idx >= 0:
        if lines[idx].strip():
            break
        idx -= 1

    while idx >= 0:
        line = lines[idx].strip()
        if not line:
            if comments:  # Stop at blank line if we have comments (paragraph break)
                break
            idx -= 1
            continue

        if line.startswith("#"):
            # Check if this is a section header or separator to ignore
            # e.g. "####", "CORE    #"
            clean_line = line.replace("#", "").strip()
            if not clean_line or set(clean_line) == {"-"}:
                # Skip purely decorative lines like "#######" or "# ------- #"
                # If we already have comments, we probably hit the top of the block, so stop?
                # No, sometimes headers are *above* the docstring.
                # But usually headers are above the *setting*.
                # If we see a header line, we should probably stop if we already have content?
                # Or skip it if we don't?

                # If we encounter a section header, that divides this setting from previous ones.
                break

            # If the line ends with a bunch of #s, it's likely a header frame
            if line.rstrip().endswith("####") or line.rstrip().endswith(" #"):
                # Likely "CORE             #" style header
                break

            # Clean up the comment delimiter
            content = line.lstrip("#").strip()
            if content:
                comments.insert(0, content)
            idx -= 1
        else:
            break  # Stop at non-comment line

    if not comments:
        return None

    return "\n".join(comments)


def generate_schema(url=None):
    content = ""

    if url:
        print(f"Downloading from {url}...")  # noqa: T201
        try:
            with urllib.request.urlopen(url) as response:  # noqa: S310
                content = response.read().decode("utf-8")
        except Exception as e:
            print(f"Error downloading from {url}: {e}")  # noqa: T201
            sys.exit(1)
    else:
        print("Attempting to read from installed Django version...")  # noqa: T201
        try:
            from django.conf import global_settings  # noqa: PLC0415

            content = inspect.getsource(global_settings)
            print(f"Successfully read global_settings from {global_settings.__file__}")  # noqa: T201
        except ImportError:
            print("Error: Django is not installed in the current environment.")  # noqa: T201
            print("Please install Django or provide a URL using --url.")  # noqa: T201
            sys.exit(1)
        except Exception as e:
            print(f"Error reading installed Django settings: {e}")  # noqa: T201
            sys.exit(1)

    source_lines = content.splitlines()
    tree = ast.parse(content)

    non_default_fields = []
    default_fields = []
    defaults_file_fields = []  # Fields for defaults.py
    seen = set()

    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.isupper():
                    name = target.id
                    if name in seen:
                        continue
                    seen.add(name)

                    type_hint = TYPE_OVERRIDES.get(name)
                    inferred = infer_type(node.value)

                    if not type_hint:
                        type_hint = inferred

                    has_default = True
                    default_val = "None"
                    actual_default = extract_default_value(node.value)

                    # Extract docstring from comments
                    docstring = DOCSTRING_OVERRIDES.get(name) or extract_docstring(source_lines, node.lineno)
                    if docstring:
                        docstring = clean_rst(docstring)

                    if name in REQUIRED_SETTINGS:
                        has_default = False

                    # Collect for defaults.py
                    autocomplete_type = get_autocomplete_type(type_hint, has_default=has_default)

                    # Check manual override
                    manual_val = DEFAULTS_OVERRIDES.get(name)

                    def format_value(v):
                        if isinstance(v, str):
                            return json.dumps(v)
                        if isinstance(v, list):
                            # Multiline list generation
                            items = [format_value(x) for x in v]
                            if not items:
                                return "[]"
                            return "[\n    " + ",\n    ".join(items) + ",\n]"
                        if isinstance(v, tuple):
                            # Multiline tuple generation
                            items = [format_value(x) for x in v]
                            if not items:
                                return "()"
                            return "(\n    " + ",\n    ".join(items) + ",\n)"
                        if isinstance(v, dict):
                            items = [f"{json.dumps(k)}: {format_value(val)}" for k, val in v.items()]
                            if not items:
                                return "{}"
                            return "{\n    " + ",\n    ".join(items) + ",\n}"
                        return repr(v)

                    final_val = None
                    if manual_val is not None:
                        # Use custom formatter to ensure double quotes
                        final_val = format_value(manual_val)
                    elif actual_default:
                        final_val = actual_default
                    elif has_default:
                        # Fallback for complex defaults
                        if "list" in type_hint or "tuple" in type_hint:
                            final_val = "[]"
                        elif "dict" in type_hint:
                            final_val = "{}"
                        else:
                            final_val = "None"
                    else:
                        final_val = '""'  # Default for required fields

                    defaults_file_fields.append((name, autocomplete_type, final_val, docstring))

                    # Logic for SettingsSchema (validation)
                    if "list" in type_hint or "tuple" in type_hint:
                        default_val = "field(default_factory=list)"
                    elif "dict" in type_hint:
                        default_val = "field(default_factory=dict)"
                    # If we have a concrete default (not None), use strict type
                    elif has_default and final_val not in ("None", "[]", "{}", "()"):
                        default_val = final_val
                    else:
                        if "None" not in type_hint and type_hint != "Any":
                            type_hint = f"{type_hint} | None"
                        default_val = "None"

                    field_line = f"    {name}: {type_hint}"
                    if has_default:
                        if name == "AUTH_PASSWORD_VALIDATORS":
                            field_line += " = field(\n        default_factory=list\n    )"
                        else:
                            field_line += f" = {default_val}"

                    if docstring:
                        safe_doc = docstring.replace('"""', '\\"\\"\\"')
                        lines = safe_doc.splitlines()
                        wrapped_lines = []
                        for line in lines:
                            if line.strip():
                                # Keep URLs in one piece
                                wrapped_lines.extend(
                                    textwrap.wrap(line, width=80, break_long_words=False, break_on_hyphens=False)
                                )
                            else:
                                wrapped_lines.append("")

                        indented_doc = "\n".join(f"    {line}" if line else "" for line in wrapped_lines)
                        field_line += f'\n    r"""\n{indented_doc}\n    """'

                    if has_default:
                        default_fields.append(field_line)
                    else:
                        non_default_fields.append(field_line)

    # Generate validation schema (existing)

    def fmt_literal(name: str, values: list[str]) -> str:
        # Avoid backslashes in f-string expressions for Python < 3.12 compatibility
        # Use double quotes for the values as requested
        joined = ",\n    ".join(f'"{v}"' for v in values)
        return f"{name} = Literal[\n    {joined},\n]"

    lines = [
        '"""',
        f"Generated by scripts/generate_schema.py on {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S')}",
        "DO NOT EDIT MANUALLY - use the generator script to update.",
        '"""',
        "",
        "from collections.abc import Iterator, MutableMapping",
        "from dataclasses import asdict, dataclass, field, fields",
        "from pathlib import Path",
        "from typing import Any, Literal",
        "",
        fmt_literal("TemplateBackendType", TEMPLATE_BACKENDS),
        fmt_literal("TaskBackendType", TASK_BACKENDS),
        fmt_literal("CacheBackendType", CACHE_BACKENDS),
        fmt_literal("DatabaseEngineType", DATABASE_ENGINES),
        fmt_literal("AuthPasswordValidatorNameType", AUTH_PASSWORD_VALIDATORS),
        "",
        "",
        "",
        "@dataclass",
        "class BaseSchema(MutableMapping):",
        '    """',
        "    Base schema class for all settings.",
        "",
        "    Implements the MutableMapping interface so that schemas can be used for DJango dictionary",
        "    settings.",
        '    """',
        "",
        "    def to_dict(self) -> dict[str, Any]:",
        "        # Exclude None values, except where None means something other than the default",
        '        keep_none = {f.name for f in fields(self) if f.metadata.get("keep_none")}',
        "",
        "        return {k: v for k, v in asdict(self).items() if v is not None or k in keep_none}",
        "",
        "    def copy(self) -> dict[str, Any]:",
        "        # Django calls copy() on each item in CACHES",
        "        return self.to_dict()",
        "",
        "    def __getitem__(self, key: str) -> Any:",
        "        # Allow dict-like access: settings.DATABASES['default']['ENGINE']",
        "        if not hasattr(self, key):",
        "            raise KeyError(key)",
        "",
        "        return getattr(self, key)",
        "",
        "    def __setitem__(self, key: str, value: Any) -> None:",
        "        setattr(self, key, value)",
        "",
        "    def __delitem__(self, key: str) -> None:",
        "        # Check if attribute exists first",
        "        if not hasattr(self, key):",
        "            raise KeyError(key)",
        "",
        "        # Check if it is a dataclass field",
        "        is_field = any(f.name == key for f in fields(self))",
        "        if is_field:",
        "            setattr(self, key, None)",
        "        else:",
        "            try:",
        "                delattr(self, key)",
        "            except AttributeError:",
        "                raise KeyError(key) from None",
        "",
        "    def __iter__(self) -> Iterator[str]:",
        "        seen = set()",
        "",
        "        for f in fields(self):",
        "            seen.add(f.name)",
        "",
        "            # Include None values to behave like a proper dictionary where keys exist",
        "            yield f.name",
        "",
        "        # Handle ad-hoc attributes in __dict__",
        "        for k in self.__dict__:",
        "            if k not in seen and not k.startswith('_'):",
        "                yield k",
        "",
        "    def __len__(self) -> int:",
        "        return sum(1 for _ in self)",
        "",
        "",
        "@dataclass",
        "class TemplateSchema(BaseSchema):",
        "    BACKEND: TemplateBackendType | str",
        '    """',
        "    The template backend to use.",
        '    """',
        "    DIRS: list[str | Path] = field(default_factory=list)",
        '    """',
        "    Directories where the engine should look for template source files, in search order.",
        '    """',
        "    APP_DIRS: bool = False",
        '    """',
        "    Whether the engine should look for template source files inside installed applications.",
        '    """',
        "    OPTIONS: dict[str, Any] = field(default_factory=dict)",
        '    """',
        "    Extra parameters to pass to the template backend.",
        '    """',
        "    NAME: str | None = None",
        '    """',
        "    The alias for this particular template engine.",
        '    """',
        "",
        "",
        "@dataclass",
        "class DatabaseSchema(BaseSchema):",
        "    ENGINE: DatabaseEngineType | str",
        '    """',
        "    The database backend to use.",
        '    """',
        "    NAME: str | Path",
        '    """',
        "    The name of the database to use.",
        '    """',
        "    USER: str | None = None",
        '    """',
        "    The username to use when connecting to the database.",
        '    """',
        "    PASSWORD: str | None = None",
        '    """',
        "    The password to use when connecting to the database.",
        '    """',
        "    HOST: str | None = None",
        '    """',
        "    Which host to use when connecting to the database.",
        '    """',
        "    PORT: str | int | None = None",
        '    """',
        "    The port to use when connecting to the database.",
        '    """',
        "    ATOMIC_REQUESTS: bool = False",
        '    """',
        "    Set this to True to wrap each view in a transaction on this database.",
        '    """',
        "    AUTOCOMMIT: bool = True",
        '    """',
        "    Set this to False if you want to disable Django's transaction management and implement your own.",
        '    """',
        '    CONN_MAX_AGE: int | None = field(default=0, metadata={"keep_none": True})',
        '    """',
        "    The lifetime of a database connection, as an integer of seconds. Use None to keep connections open.",
        '    """',
        "    OPTIONS: dict[str, Any] = field(default_factory=dict)",
        '    """',
        "    Extra parameters to use when connecting to the database.",
        '    """',
        "    TIME_ZONE: str | None = None",
        '    """',
        "    A string representing the time zone for this database connection or None.",
        '    """',
        "    TEST: dict[str, Any] = field(default_factory=dict)",
        '    """',
        "    A dictionary of settings for test databases.",
        '    """',
        "    CONN_HEALTH_CHECKS: bool = False",
        '    """',
        "    If set to True, existing persistent database connections will be health checked before they are reused.",
        '    """',
        "    DISABLE_SERVER_SIDE_CURSORS: bool = False",
        '    """',
        "    Set this to True to disable server-side cursors with QuerySet.iterator(). Only used by PostgreSQL.",
        '    """',
        "",
        "",
        "@dataclass",
        "class CacheSchema(BaseSchema):",
        "    BACKEND: CacheBackendType | str",
        '    """',
        "    The cache backend to use.",
        '    """',
        "    LOCATION: str | None = None",
        '    """',
        "    The location of the cache to use.",
        '    """',
        '    TIMEOUT: int | None = field(default=300, metadata={"keep_none": True})',
        '    """',
        "    The number of seconds before a cache entry is considered stale. Use None to never expire.",
        '    """',
        "    OPTIONS: dict[str, Any] = field(default_factory=dict)",
        '    """',
        "    Extra parameters to pass to the cache backend.",
        '    """',
        "    KEY_PREFIX: str | None = None",
        '    """',
        "    A string that will be automatically included (prepended by default) "
        "to all cache keys used by the Django server.",
        '    """',
        "    KEY_FUNCTION: str | None = None",
        '    """',
        "    A string containing a dotted path to a function (or any callable)",
        "    that defines how to compose a prefix, version and key into a final",
        "    cache key.",
        '    """',
        "    VERSION: int | None = None",
        '    """',
        "    The default version number for cache keys generated by the Django server.",
        '    """',
        "",
        "",
        "@dataclass",
        "class AuthPasswordValidatorSchema(BaseSchema):",
        "    NAME: AuthPasswordValidatorNameType | str",
        '    """',
        "    The dotted path to the password validator class.",
        '    """',
        "    OPTIONS: dict[str, Any] = field(default_factory=dict)",
        '    """',
        "    Optional parameters for the password validator.",
        '    """',
        "",
        "",
        "@dataclass",
        "class TaskSchema(BaseSchema):",
        "    BACKEND: TaskBackendType | str",
        '    """',
        "    The Tasks backend to use.",
        '    """',
        '    QUEUES: list[str] | tuple[str, ...] = field(default_factory=lambda: ["default"])',
        '    """',
        "    Specify the queue names supported by the backend.",
        '    """',
        "    OPTIONS: dict[str, Any] = field(default_factory=dict)",
        '    """',
        "    Extra parameters to pass to the Task backend.",
        '    """',
        "",
        "",
        "@dataclass",
        "class SettingsSchema(BaseSchema):",
    ]

    lines.extend(non_default_fields)
    lines.extend(default_fields)

    with open(OUTPUT_FILE, "w") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Schema generated successfully at {OUTPUT_FILE}")  # noqa: T201

    # Generate defaults file
    generate_defaults_file(defaults_file_fields)


def generate_defaults_file(settings_fields):
    """Generate defaults.py with explicit assignments."""
    lines = [
        '"""',
        "Django settings defaults.",
        "Import this module using `from dj_typed_settings.defaults import *` in settings.py",
        "to get IDE autocomplete and Django's actual default values.",
        "",
        f"Generated by scripts/generate_schema.py on {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S')}",
        "DO NOT EDIT MANUALLY - use the generator script to update.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "from pathlib import Path",
        "from typing import Any",
        "",
        "from dj_typed_settings.schema import (",
        "    AuthPasswordValidatorSchema,",
        "    CacheSchema,",
        "    DatabaseSchema,",
        "    TaskSchema,",
        "    TemplateSchema,",
        ")",
        "",
    ]

    for name, type_hint, value, docstring in settings_fields:
        lines.append(f"{name}: {type_hint} = {value}")
        if docstring:
            # Use triple quotes for multi-line or single-line docstrings
            # Indent if needed? No, module level variables don't need indent
            # Escape quotes?
            safe_doc = docstring.replace('"""', '\\"\\"\\"')
            lines.append(f'r"""\n{safe_doc}\n"""')
        lines.append("")  # Spacer

    DEFAULTS_OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DEFAULTS_OUTPUT_FILE, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Defaults file generated at {DEFAULTS_OUTPUT_FILE}")  # noqa: T201


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Django settings schema.")
    parser.add_argument("--url", help="URL to download global_settings.py from", default=None)
    parser.add_argument("--no-lint", action="store_true", help="Do not run linting/formatting after generation")
    args = parser.parse_args()

    generate_schema(url=args.url)

    if not args.no_lint:
        import subprocess

        print("Running linter and formatter...")  # noqa: T201
        try:
            subprocess.run(  # noqa: S603
                ["uv", "run", "ruff", "check", "--fix", str(OUTPUT_FILE), str(DEFAULTS_OUTPUT_FILE)],  # noqa: S607
                check=False,
            )
            subprocess.run(  # noqa: S603
                ["uv", "run", "ruff", "format", str(OUTPUT_FILE), str(DEFAULTS_OUTPUT_FILE)],  # noqa: S607
                check=False,
            )
        except FileNotFoundError:
            print("Warning: 'uv' not found. Skipping lint/format.")  # noqa: T201
