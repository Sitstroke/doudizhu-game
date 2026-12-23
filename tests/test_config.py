import os
import unittest

from doudizhu import config


class AdminConfigTests(unittest.TestCase):
    def setUp(self):
        self._saved = {key: os.environ.get(key) for key in ("DOUDIZHU_ADMIN_USER", "DOUDIZHU_ADMIN_PASSWORD")}
        os.environ.pop("DOUDIZHU_ADMIN_USER", None)
        os.environ.pop("DOUDIZHU_ADMIN_PASSWORD", None)

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_default_admin_credentials(self):
        self.assertEqual(config.check_admin("admin", "421111"), (True, ""))
        self.assertFalse(config.check_admin("admin", "wrong")[0])
        self.assertFalse(config.check_admin("other", "421111")[0])

    def test_env_override_and_disable(self):
        os.environ["DOUDIZHU_ADMIN_USER"] = "boss"
        os.environ["DOUDIZHU_ADMIN_PASSWORD"] = "pw"
        self.assertEqual(config.check_admin("boss", "pw"), (True, ""))
        self.assertFalse(config.check_admin("admin", "421111")[0])
        os.environ["DOUDIZHU_ADMIN_PASSWORD"] = ""
        self.assertFalse(config.check_admin("boss", "")[0])


if __name__ == "__main__":
    unittest.main()
