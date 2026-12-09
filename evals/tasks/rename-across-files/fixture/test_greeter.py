import unittest

from greeter import hello_user


class TestGreeter(unittest.TestCase):
    def test_greeting(self):
        self.assertEqual(hello_user("Ada"), "Hello, Ada!")


if __name__ == "__main__":
    unittest.main()
