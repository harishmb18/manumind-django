from unittest.mock import patch

import bcrypt
from django.test import SimpleTestCase

from app.analytics.alert_engine import evaluate_machine_alerts
from app.analytics.kpi_engine import calculate_oee, calculate_shift_minutes
from app.models import Organization, User


class AnalyticsTests(SimpleTestCase):
    def test_shift_minutes_handles_overnight_shift(self):
        self.assertEqual(calculate_shift_minutes("22:00:00", "06:00:00"), 480)

    def test_oee_calculation_clamps_values(self):
        availability, performance, quality, oee = calculate_oee(480, 30, 450, 400)
        self.assertGreaterEqual(availability, 0)
        self.assertLessEqual(availability, 1)
        self.assertGreaterEqual(performance, 0)
        self.assertLessEqual(performance, 1)
        self.assertEqual(quality, 1)
        self.assertLessEqual(oee, 1)

    def test_alert_engine_emits_expected_alerts(self):
        alerts = evaluate_machine_alerts(availability=0.6, performance=0.7, oee=0.5)
        alert_types = {alert["type"] for alert in alerts}
        self.assertEqual(
            alert_types,
            {"LOW_OEE", "LOW_PERFORMANCE", "LOW_AVAILABILITY"},
        )

    def test_user_accepts_legacy_bcrypt_hashes(self):
        organization = Organization(id=1, name="Demo Org")
        legacy_hash = bcrypt.hashpw(b"demo-pass", bcrypt.gensalt()).decode()
        user = User(
            organization=organization,
            email="demo@example.com",
            password=legacy_hash,
            is_active=True,
        )

        with patch.object(User, "save", autospec=True) as mocked_save:
            self.assertTrue(user.check_password("demo-pass"))
            mocked_save.assert_called_once()
