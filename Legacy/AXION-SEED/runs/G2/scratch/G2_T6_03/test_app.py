import unittest
from app_mod import compute
class T(unittest.TestCase):
    def test_add(self):
        self.assertEqual(compute(3, 6), 9)
if __name__ == '__main__':
    unittest.main()
