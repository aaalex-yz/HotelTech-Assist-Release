from django.test import Client, SimpleTestCase, override_settings


@override_settings(
    DEBUG=False,
    ALLOWED_HOSTS=["testserver", "localhost"],
    ROOT_URLCONF="support.test_error_urls",
)
class CustomErrorPageTests(SimpleTestCase):

    def setUp(self):
        self.client = Client(
            raise_request_exception=False,
        )

    # ERR01: HTTP 403 renders custom access denied template without internal exception details
    def test_403_uses_custom_access_denied_page(self):

        response = self.client.get(
            "/__test__/forbidden/",
        )

        self.assertEqual(response.status_code, 403)

        self.assertTemplateUsed(
            response,
            "errors/403.html",
        )

        self.assertContains(
            response,
            "ERROR 403",
            status_code=403,
        )

        self.assertContains(
            response,
            "Access restricted",
            status_code=403,
        )

        self.assertContains(
            response,
            "403-access-denied.png",
            status_code=403,
        )

        self.assertNotContains(
            response,
            "Test-only forbidden request.",
            status_code=403,
        )

    # ERR02: HTTP 404 renders custom page not found template
    def test_404_uses_custom_page_not_found_page(self):

        response = self.client.get(
            "/__test__/this-page-does-not-exist/",
        )

        self.assertEqual(response.status_code, 404)

        self.assertTemplateUsed(
            response,
            "errors/404.html",
        )

        self.assertContains(
            response,
            "ERROR 404",
            status_code=404,
        )

        self.assertContains(
            response,
            "Page not found",
            status_code=404,
        )

        self.assertContains(
            response,
            "404-not-found.png",
            status_code=404,
        )

    # ERR03: HTTP 500 renders custom server error template without stack traces
    def test_500_uses_custom_server_error_page(self):

        response = self.client.get(
            "/__test__/server-error/",
        )

        self.assertEqual(response.status_code, 500)

        self.assertTemplateUsed(
            response,
            "errors/500.html",
        )

        self.assertContains(
            response,
            "ERROR 500",
            status_code=500,
        )

        self.assertContains(
            response,
            "Internal server error",
            status_code=500,
        )

        self.assertContains(
            response,
            "500-server-error.png",
            status_code=500,
        )

        # Internal exception details must never reach the user.
        self.assertNotContains(
            response,
            "Test-only simulated server error.",
            status_code=500,
        )

        self.assertNotContains(
            response,
            "RuntimeError",
            status_code=500,
        )

    # ERR04: CSRF validation failure renders custom 403 error template
    def test_csrf_failure_uses_custom_403_page(self):

        csrf_client = Client(
            enforce_csrf_checks=True,
            raise_request_exception=False,
        )

        response = csrf_client.post(
            "/accounts/login/",
            data={},
        )

        self.assertEqual(response.status_code, 403)

        self.assertTemplateUsed(
            response,
            "errors/403.html",
        )

        self.assertContains(
            response,
            "ERROR 403",
            status_code=403,
        )

        self.assertContains(
            response,
            "403-access-denied.png",
            status_code=403,
        )