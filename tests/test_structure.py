import unittest

import kuda_poehat


class StructureTest(unittest.TestCase):
    def test_backend_package_is_importable(self):
        self.assertEqual(kuda_poehat.__name__, "kuda_poehat")
