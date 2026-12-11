"""The demo middleware: refuses large requests and account changes that would lock other visitors out, hides the
demo from search engines, and puts the demo banner with the login and the note that all mails are public on every HTML
page (shop and management); on the pages that send mails the note stands out."""

from collections.abc import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse, HttpResponseNotFound
from django.utils.html import format_html
from django.utils.safestring import mark_safe

# Changing the password or the e-mail (which is the login) of the shared demo manager would lock everyone else out;
# a password reset sends a mail that never arrives.
BLOCKED_PATHS = ("/my-password/", "/my-email/", "/password-reset/")

# Pages whose forms send mails: checkout, registration and login, contact form.
MAIL_PATHS = ("/checkout", "/login/", "/contact/")

BANNER_STYLE = (
    "background:#fff3cd;color:#664d03;border-bottom:1px solid #ffe69c;padding:.5rem 1rem;text-align:center;"
    "font:14px/1.4 system-ui,sans-serif;position:relative;z-index:2000"
)


MAIL_NOTICE_STYLE = "display:block;margin-top:.25rem;font-weight:600;color:#842029"


def banner(path: str) -> str:
    """The demo banner as HTML for the page at ``path``."""
    mails = mark_safe(  # noqa: S308 - a constant
        'All e-mails of the demo are public at <a href="/mails/" style="color:inherit">/mails/</a> '
        "&ndash; use invented data."
    )
    if path.startswith(MAIL_PATHS):
        mails = format_html('<span id="lfs-demo-mail-notice" style="{}">{}</span>', MAIL_NOTICE_STYLE, mails)
    return format_html(
        '<div id="lfs-demo-banner" role="note" style="{}"><strong>Demo:</strong> everything is reset {} and no '
        'orders are real. {} Manage the shop at <a href="/manage/" style="color:inherit">/manage/</a> with '
        "<code>{}</code> / <code>{}</code>.</div>",
        BANNER_STYLE,
        settings.DEMO_RESET_INTERVAL,
        mails,
        settings.DEMO_LOGIN,
        settings.DEMO_PASSWORD,
    )


class DemoMiddleware:
    """Guards the public demo; see the module docstring. Answers 404 for Django's admin, which the demo does not
    offer (the demo manager is no staff member, and admin cannot log in)."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        try:
            length = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        if length > settings.DEMO_MAX_REQUEST_BYTES:
            return HttpResponse("Uploads in the demo are limited to 2 MB.", status=413, content_type="text/plain")
        if request.path.startswith("/admin/"):
            # Plain text: this runs before the session and auth middleware, which the shop's 404 page needs.
            return HttpResponseNotFound("Not available in the demo.", content_type="text/plain")
        if request.path.startswith(BLOCKED_PATHS):
            return HttpResponse(
                "Changing the password or e-mail is disabled in the demo.", status=403, content_type="text/plain"
            )

        response = self.get_response(request)
        response["X-Robots-Tag"] = "noindex, nofollow"
        if response.get("Content-Type", "").startswith("text/html") and not response.streaming:
            response.content = self._with_banner(response.content.decode(response.charset), request.path)
            if response.has_header("Content-Length"):
                response["Content-Length"] = str(len(response.content))
        return response

    @staticmethod
    def _with_banner(html: str, path: str) -> str:
        start = html.find("<body")
        end = html.find(">", start)
        if start == -1 or end == -1:
            return html  # an HTML fragment (htmx swaps) gets no banner
        return html[: end + 1] + banner(path) + html[end + 1 :]
