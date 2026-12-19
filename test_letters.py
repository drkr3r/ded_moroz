import unittest
from uuid import uuid4

from sheets import LIMITS, make_row


class LetterTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(id=str(uuid4()), name="  Даша ", wish="=1+1\nКнига")

    def test_minimal(self):
        row = make_row(self.data)
        self.assertEqual(row[0], self.data["id"])
        self.assertTrue(row[1].endswith("+03:00"))
        self.assertEqual(row[2:], ["Даша", "", "", "=1+1\nКнига", "", ""])

    def test_all_fields(self):
        row = make_row(dict(self.data, good="Помощь", mischief="Торт", backup="Шарф", stamp="Варежка"))
        self.assertEqual(row[3:], ["Помощь", "Торт", self.data["wish"], "Шарф", "Варежка"])

    def test_limits(self):
        for key, limit in LIMITS.items():
            make_row({**self.data, key: "я" * limit})
            with self.assertRaises(ValueError):
                make_row({**self.data, key: "я" * (limit + 1)})

    def test_invalid(self):
        for change in (dict(name=" "), dict(wish="\n"), dict(id="oops"),
                       dict(stamp="x"), dict(website="spam"), dict(good=[])):
            with self.assertRaises(ValueError):
                make_row({**self.data, **change})


if __name__ == "__main__":
    unittest.main()
