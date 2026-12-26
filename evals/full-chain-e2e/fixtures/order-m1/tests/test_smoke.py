import unittest

import src


class SmokeTests(unittest.TestCase):
    def test_package_version(self) -> None:
        self.assertEqual(src.__version__, "0.1.0")


if __name__ == "__main__":
    unittest.main()
