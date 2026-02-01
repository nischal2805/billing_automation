import unittest

from modules.parser import parse_company, parse_items, validate_input


class ParserTests(unittest.TestCase):
    def test_parse_company_plain(self):
        self.assertEqual(parse_company("ABC Traders"), "ABC Traders")

    def test_parse_company_tagged(self):
        self.assertEqual(parse_company("Company: Test Co"), "Test Co")

    def test_parse_items(self):
        text = "Rice 50 kg @ 40\nWheat 100 kg @ 30"
        items = parse_items(text)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["item_name"], "Rice")
        self.assertEqual(items[0]["quantity"], 50.0)
        self.assertEqual(items[0]["unit"], "kg")
        self.assertEqual(items[0]["rate"], 40.0)

    def test_validate_input_allowed(self):
        items = parse_items("Vijaykrishna Idli Rawa 1 kg @ 10")
        self.assertTrue(validate_input("Test", items, ["Vijaykrishna Idli Rawa"]))

    def test_validate_input_blocked(self):
        items = parse_items("Wheat 1 kg @ 10")
        self.assertFalse(validate_input("Test", items, ["Vijaykrishna Idli Rawa"]))


if __name__ == "__main__":
    unittest.main()
