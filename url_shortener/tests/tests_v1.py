"""
tests_v1.py – Comprehensive test suite for the URL Shortener API (v1).

Covers:
  - Authentication  : login (cookie), token refresh, logout, unauthenticated access
  - User CRUD       : register, retrieve self (/me), list (user-scoped), update, delete
  - URL CRUD        : create, list (user-scoped), retrieve/redirect, update, delete,
                      duplicate-URL rejection, cross-user isolation
  - Click analytics : log creation on redirect, list analytics (authenticated only)
  - Service layer   : base62 encoder output shape and character set
  - Models          : __str__, field defaults, FK cascade, unique constraints
"""

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
import uuid

from ..models import URL, URLEntryClickLog, User
from services_v1.base62_encoder_service_v1 import generate_short_code


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def make_user(email, username="testuser", password="Test@1234!", **kwargs):
    """
    Factory that matches the real create_user(email, password=None, **extra) signature.
    Fixes the latent bug in the original stub which called create_user(username, email, password).
    """
    return User.objects.create_user(email=email, password=password, username=username, **kwargs)


def auth_client(user):
    """Return an APIClient pre-loaded with a valid JWT Bearer token for *user*."""
    client = APIClient()
    refresh = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(refresh.access_token)}")
    return client


# ---------------------------------------------------------------------------
# Authentication tests
# ---------------------------------------------------------------------------

class AuthenticationTests(TestCase):
    """Tests for /api/v1/login/, /api/v1/auth/refresh/, /api/v1/logout/."""

    def setUp(self):
        self.client = APIClient()
        self.user = make_user("auth@example.com", username="authuser")
        self.login_url = reverse("token_obtain_pair")
        self.refresh_url = reverse("token_refresh")
        self.logout_url = reverse("logout")

    # --- Login ---

    def test_login_with_valid_credentials_returns_200(self):
        res = self.client.post(
            self.login_url,
            {"email": "auth@example.com", "password": "Test@1234!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_login_response_body_does_not_expose_tokens(self):
        """Tokens must be stripped from body and sent only as cookies."""
        res = self.client.post(
            self.login_url,
            {"email": "auth@example.com", "password": "Test@1234!"},
            format="json",
        )
        self.assertNotIn("access", res.data)
        self.assertNotIn("refresh", res.data)
        self.assertIn("message", res.data)

    def test_login_with_wrong_password_returns_401(self):
        res = self.client.post(
            self.login_url,
            {"email": "auth@example.com", "password": "WrongPass!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_with_nonexistent_user_returns_401(self):
        res = self.client.post(
            self.login_url,
            {"email": "nobody@example.com", "password": "Test@1234!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- Token Refresh ---

    def test_refresh_with_valid_body_token_returns_200(self):
        refresh = RefreshToken.for_user(self.user)
        res = self.client.post(
            self.refresh_url,
            {"refresh": str(refresh)},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_refresh_response_body_does_not_expose_tokens(self):
        refresh = RefreshToken.for_user(self.user)
        res = self.client.post(
            self.refresh_url,
            {"refresh": str(refresh)},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertNotIn("access", res.data)
        self.assertIn("message", res.data)

    def test_refresh_with_invalid_token_returns_401(self):
        res = self.client.post(
            self.refresh_url,
            {"refresh": "not.a.valid.token"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- Logout ---

    def test_logout_returns_200(self):
        res = self.client.post(self.logout_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("message", res.data)


# ---------------------------------------------------------------------------
# User CRUD tests
# ---------------------------------------------------------------------------

class UserRegistrationTests(TestCase):
    """POST /api/v1/users/ – open to anyone."""

    def setUp(self):
        self.client = APIClient()
        self.url = reverse("users-list")

    def test_register_new_user_returns_201(self):
        res = self.client.post(
            self.url,
            {"email": "new@example.com", "username": "newuser", "password": "Test@1234!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_register_returns_user_fields_without_password(self):
        res = self.client.post(
            self.url,
            {"email": "safe@example.com", "username": "safeuser", "password": "Test@1234!"},
            format="json",
        )
        self.assertIn("id", res.data)
        self.assertIn("email", res.data)
        self.assertNotIn("password", res.data)

    def test_register_duplicate_email_returns_400(self):
        make_user("dup@example.com", username="dup1")
        res = self.client.post(
            self.url,
            {"email": "dup@example.com", "username": "dup2", "password": "Test@1234!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_missing_email_returns_400(self):
        res = self.client.post(
            self.url,
            {"username": "noemail", "password": "Test@1234!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_missing_password_returns_400(self):
        res = self.client.post(
            self.url,
            {"email": "nopass@example.com", "username": "nopass"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_invalid_email_format_returns_400(self):
        res = self.client.post(
            self.url,
            {"email": "not-an-email", "username": "badmail", "password": "Test@1234!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class UserMeTests(TestCase):
    """GET /api/v1/users/me/ – requires authentication."""

    def setUp(self):
        self.user = make_user("me@example.com", username="meuser")
        self.client = auth_client(self.user)
        self.me_url = reverse("users-me")

    def test_me_returns_own_profile(self):
        res = self.client.get(self.me_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["email"], "me@example.com")

    def test_me_unauthenticated_returns_401(self):
        res = APIClient().get(self.me_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class UserUpdateDeleteTests(TestCase):
    """PATCH/PUT/DELETE /api/v1/users/<pk>/"""

    def setUp(self):
        self.user = make_user("upd@example.com", username="upduser")
        self.client = auth_client(self.user)
        self.detail_url = reverse("users-detail", kwargs={"pk": str(self.user.pk)})

    def test_patch_own_username(self):
        res = self.client.patch(self.detail_url, {"username": "renamed"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "renamed")

    def test_delete_own_account(self):
        res = self.client.delete(self.detail_url)
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())

    def test_unauthenticated_cannot_update_user(self):
        res = APIClient().patch(self.detail_url, {"username": "hacker"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


# ---------------------------------------------------------------------------
# URL CRUD tests
# ---------------------------------------------------------------------------

class URLCreateTests(TestCase):
    """POST /api/v1/urls/"""

    def setUp(self):
        self.user = make_user("urlcreate@example.com", username="urlcreate")
        self.client = auth_client(self.user)
        self.list_url = reverse("url-shorten-list")

    def test_create_url_returns_201(self):
        res = self.client.post(
            self.list_url,
            {"base_url": "https://www.example.com"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_create_url_generates_6_char_short_code(self):
        res = self.client.post(
            self.list_url,
            {"base_url": "https://shortcode.example.com"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(res.data["short_code"]), 6)

    def test_create_url_assigns_requesting_user(self):
        res = self.client.post(
            self.list_url,
            {"base_url": "https://ownership.example.com"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        url_obj = URL.objects.get(short_code=res.data["short_code"])
        self.assertEqual(url_obj.user, self.user)

    def test_create_duplicate_url_returns_400(self):
        self.client.post(
            self.list_url,
            {"base_url": "https://dup.example.com"},
            format="json",
        )
        res = self.client.post(
            self.list_url,
            {"base_url": "https://dup.example.com"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_url_unauthenticated_returns_401(self):
        res = APIClient().post(
            self.list_url,
            {"base_url": "https://anon.example.com"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_url_invalid_url_returns_400(self):
        res = self.client.post(
            self.list_url,
            {"base_url": "not-a-url"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_url_missing_base_url_returns_400(self):
        res = self.client.post(self.list_url, {}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class URLListTests(TestCase):
    """GET /api/v1/urls/ – user-scoped queryset."""

    def setUp(self):
        self.user_a = make_user("a@example.com", username="usera")
        self.user_b = make_user("b@example.com", username="userb")
        self.client_a = auth_client(self.user_a)
        self.list_url = reverse("url-shorten-list")

        URL.objects.create(
            base_url="https://user-a.example.com",
            short_code="aaaaaa",
            user=self.user_a,
        )
        URL.objects.create(
            base_url="https://user-b.example.com",
            short_code="bbbbbb",
            user=self.user_b,
        )

    def test_list_returns_only_own_urls(self):
        res = self.client_a.get(self.list_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        codes = [u["short_code"] for u in res.data]
        self.assertIn("aaaaaa", codes)
        self.assertNotIn("bbbbbb", codes)

    def test_list_unauthenticated_returns_401(self):
        res = APIClient().get(self.list_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class URLRetrieveRedirectTests(TestCase):
    """GET /<short_code>/ – public redirect endpoint that also logs clicks."""

    def setUp(self):
        self.user = make_user("redirect@example.com", username="redirectuser")
        self.url_obj = URL.objects.create(
            base_url="https://redirect-target.example.com",
            short_code="redir1",
            user=self.user,
        )
        # Root-level redirect URL defined in config/urls.py as '<str:short_code>/'
        self.redirect_url = reverse("url-redirect", kwargs={"short_code": "redir1"})

    def test_redirect_returns_302(self):
        res = APIClient().get(self.redirect_url)
        self.assertEqual(res.status_code, status.HTTP_302_FOUND)

    def test_redirect_points_to_base_url(self):
        res = APIClient().get(self.redirect_url)
        self.assertEqual(res["Location"], "https://redirect-target.example.com")

    def test_redirect_creates_click_log_entry(self):
        before = URLEntryClickLog.objects.count()
        APIClient().get(self.redirect_url)
        self.assertEqual(URLEntryClickLog.objects.count(), before + 1)

    def test_redirect_logs_correct_short_code(self):
        APIClient().get(self.redirect_url)
        log = URLEntryClickLog.objects.latest("click_time")
        self.assertEqual(log.short_code, self.url_obj)

    def test_redirect_unknown_short_code_returns_404(self):
        url = reverse("url-redirect", kwargs={"short_code": "zzzzzz"})
        res = APIClient().get(url)
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_redirect_is_public_no_auth_required(self):
        """Anonymous clients must be able to follow short links."""
        res = APIClient().get(self.redirect_url)
        self.assertNotEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class URLUpdateDeleteTests(TestCase):
    """PATCH / DELETE /api/v1/urls/<short_code>/"""

    def setUp(self):
        self.user = make_user("edit@example.com", username="edituser")
        self.other = make_user("other@example.com", username="otheruser")
        self.client = auth_client(self.user)
        self.other_client = auth_client(self.other)

        self.url_obj = URL.objects.create(
            base_url="https://editable.example.com",
            short_code="edit01",
            user=self.user,
        )
        self.detail_url = reverse(
            "url-shorten-detail", kwargs={"short_code": "edit01"}
        )

    def test_delete_own_url_returns_204(self):
        res = self.client.delete(self.detail_url)
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(URL.objects.filter(short_code="edit01").exists())

    def test_cannot_delete_other_users_url(self):
        """Other user's queryset won't include this URL, so 404 is expected."""
        res = self.other_client.delete(self.detail_url)
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_own_url_base_url(self):
        res = self.client.patch(
            self.detail_url,
            {"base_url": "https://updated.example.com"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.url_obj.refresh_from_db()
        self.assertEqual(self.url_obj.base_url, "https://updated.example.com")

    def test_unauthenticated_delete_returns_401(self):
        res = APIClient().delete(self.detail_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class URLCrossUserIsolationTests(TestCase):
    """Users must never be able to read or mutate each other's URLs."""

    def setUp(self):
        self.user_a = make_user("iso-a@example.com", username="iso_a")
        self.user_b = make_user("iso-b@example.com", username="iso_b")
        URL.objects.create(
            base_url="https://private-a.example.com",
            short_code="privaa",
            user=self.user_a,
        )

    def test_user_b_cannot_list_user_a_urls(self):
        client_b = auth_client(self.user_b)
        res = client_b.get(reverse("url-shorten-list"))
        codes = [u["short_code"] for u in res.data]
        self.assertNotIn("privaa", codes)


# ---------------------------------------------------------------------------
# URL Click Analytics tests
# ---------------------------------------------------------------------------

class URLClickAnalyticsTests(TestCase):
    """GET /api/v1/url-click-analytic/ – requires authentication."""

    def setUp(self):
        self.user = make_user("analytics@example.com", username="analyticsuser")
        self.client = auth_client(self.user)
        self.url_obj = URL.objects.create(
            base_url="https://analytics.example.com",
            short_code="anal01",
            user=self.user,
        )
        URLEntryClickLog.objects.create(short_code=self.url_obj)
        URLEntryClickLog.objects.create(short_code=self.url_obj)
        self.list_url = reverse("url-click-analytic-list")

    def test_authenticated_user_can_list_analytics(self):
        res = self.client.get(self.list_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_analytics_list_contains_expected_fields(self):
        res = self.client.get(self.list_url)
        first = res.data[0]
        self.assertIn("id", first)
        self.assertIn("short_code", first)
        self.assertIn("click_time", first)

    def test_unauthenticated_access_returns_401(self):
        res = APIClient().get(self.list_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_redirect_increments_click_count(self):
        redirect_url = reverse("url-redirect", kwargs={"short_code": "anal01"})
        before = URLEntryClickLog.objects.count()
        APIClient().get(redirect_url)
        self.assertEqual(URLEntryClickLog.objects.count(), before + 1)


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------

class UserModelTests(TestCase):

    def test_str_returns_email(self):
        user = make_user("model@example.com", username="modeluser")
        self.assertEqual(str(user), "model@example.com")

    def test_create_user_without_email_raises_value_error(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="pass")

    def test_user_pk_is_uuid(self):
        user = make_user("uuid@example.com", username="uuiduser")
        self.assertIsInstance(user.pk, uuid.UUID)

    def test_create_superuser_sets_is_staff_and_is_superuser(self):
        admin = User.objects.create_superuser(
            email="admin@example.com", password="Admin@1234!"
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_password_is_hashed_not_stored_in_plaintext(self):
        user = make_user("hash@example.com", username="hashuser")
        self.assertNotEqual(user.password, "Test@1234!")
        self.assertTrue(user.check_password("Test@1234!"))


class URLModelTests(TestCase):

    def setUp(self):
        self.user = make_user("urlmodel@example.com", username="urlmodeluser")

    def test_url_cascade_delete_on_user_delete(self):
        URL.objects.create(
            base_url="https://cascade.example.com",
            short_code="casc01",
            user=self.user,
        )
        self.user.delete()
        self.assertFalse(URL.objects.filter(short_code="casc01").exists())

    def test_url_short_code_unique_constraint(self):
        from django.db import IntegrityError
        URL.objects.create(
            base_url="https://unique1.example.com",
            short_code="uniq01",
            user=self.user,
        )
        with self.assertRaises(IntegrityError):
            URL.objects.create(
                base_url="https://unique2.example.com",
                short_code="uniq01",
                user=self.user,
            )

    def test_url_base_url_unique_constraint(self):
        from django.db import IntegrityError
        URL.objects.create(
            base_url="https://same.example.com",
            short_code="same01",
            user=self.user,
        )
        with self.assertRaises(IntegrityError):
            URL.objects.create(
                base_url="https://same.example.com",
                short_code="same02",
                user=self.user,
            )

    def test_url_pk_is_uuid(self):
        url = URL.objects.create(
            base_url="https://uuidpk.example.com",
            short_code="uuidpk",
            user=self.user,
        )
        self.assertIsInstance(url.pk, uuid.UUID)


class URLEntryClickLogModelTests(TestCase):

    def setUp(self):
        self.user = make_user("logmodel@example.com", username="logmodeluser")
        self.url_obj = URL.objects.create(
            base_url="https://logmodel.example.com",
            short_code="logm01",
            user=self.user,
        )

    def test_click_log_created_with_correct_fk(self):
        log = URLEntryClickLog.objects.create(short_code=self.url_obj)
        self.assertEqual(log.short_code, self.url_obj)

    def test_click_log_cascade_delete_on_url_delete(self):
        log = URLEntryClickLog.objects.create(short_code=self.url_obj)
        pk = log.pk
        self.url_obj.delete()
        self.assertFalse(URLEntryClickLog.objects.filter(pk=pk).exists())

    def test_click_log_auto_sets_click_time(self):
        log = URLEntryClickLog.objects.create(short_code=self.url_obj)
        self.assertIsNotNone(log.click_time)

    def test_click_log_pk_is_uuid(self):
        log = URLEntryClickLog.objects.create(short_code=self.url_obj)
        self.assertIsInstance(log.pk, uuid.UUID)


# ---------------------------------------------------------------------------
# Service layer tests
# ---------------------------------------------------------------------------

class Base62EncoderServiceTests(TestCase):

    def test_generate_short_code_default_length_is_6(self):
        code = generate_short_code()
        self.assertEqual(len(code), 6)

    def test_generate_short_code_custom_length(self):
        code = generate_short_code(length=10)
        self.assertEqual(len(code), 10)

    def test_generate_short_code_only_base62_chars(self):
        import string
        allowed = set(string.digits + string.ascii_lowercase + string.ascii_uppercase)
        for _ in range(50):
            code = generate_short_code()
            self.assertTrue(
                set(code).issubset(allowed),
                f"Non-base62 characters found in: {code}",
            )

    def test_generate_short_code_returns_string(self):
        self.assertIsInstance(generate_short_code(), str)

    def test_generate_short_code_is_random(self):
        """Two successive calls should almost never be identical (probabilistic)."""
        codes = {generate_short_code() for _ in range(20)}
        self.assertGreater(len(codes), 1)
