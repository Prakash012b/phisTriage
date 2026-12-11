import unittest

from app import app
from url_features import extract_url_features
from safety_guidance import get_safety_guidance


class PrototypeTests(unittest.TestCase):

    # Create a Flask test client.
    def setUp(self):

        self.client = app.test_client()

    # Test the homepage.
    def test_homepage(self):

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

    # Test the registration page.
    def test_registration_page(self):

        response = self.client.get("/register")

        self.assertEqual(response.status_code, 200)

    # Test the login page.
    def test_login_page(self):

        response = self.client.get("/login")

        self.assertEqual(response.status_code, 200)

    # Guests should not access personal history.
    def test_guest_history_restriction(self):

        response = self.client.get("/history")

        self.assertEqual(response.status_code, 302)

        self.assertIn("/login", response.location)

    # Verify that all 12 URL features are extracted.
    def test_feature_count(self):

        features = extract_url_features(
            "https://example.com"
        )

        self.assertEqual(len(features), 12)

    # Verify HTTPS detection.
    def test_https_detection(self):

        features = extract_url_features(
            "https://example.com"
        )

        self.assertEqual(features["uses_https"], 1)

    # Verify HTTP detection.
    def test_http_detection(self):

        features = extract_url_features(
            "http://example.com"
        )

        self.assertEqual(features["uses_https"], 0)

    # Empty URLs should be rejected.
    def test_empty_url(self):

        with self.assertRaises(ValueError):

            extract_url_features("")

    # Unsupported protocols should be rejected.
    def test_invalid_scheme(self):

        with self.assertRaises(ValueError):

            extract_url_features("ftp://example.com")

    # Verify phishing safety guidance.
    def test_phishing_guidance(self):

        guidance = get_safety_guidance("Phishing")

        self.assertTrue(guidance)

    # Verify legitimate URL safety guidance.
    def test_legitimate_guidance(self):

        guidance = get_safety_guidance("Legitimate")

        self.assertTrue(guidance)

    # Verify CSRF protection remains active.
    def test_csrf_protection(self):

        response = self.client.post(
            "/scan",
            data={"url": "https://example.com"}
        )

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":

    unittest.main(verbosity=2)