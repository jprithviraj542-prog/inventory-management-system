import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import inventory


class InventoryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # Tests use a temporary file, never the real data
        patcher = patch.object(inventory, "FILE", os.path.join(folder.name, "data.json"))
        patcher.start()
        self.addCleanup(patcher.stop)
        inventory.items.clear()

    def run_with(self, action, *answers):
        out = io.StringIO()
        with patch("builtins.input", side_effect=answers), redirect_stdout(out):
            action()
        return out.getvalue()

    def add(self, quantity="10", price="2.5"):
        return self.run_with(inventory.add_item, "1", "Pen", quantity, price)

    def test_add_is_saved_and_loaded_again(self):
        self.add()
        inventory.items.clear()
        inventory.load_items()
        self.assertEqual(inventory.items, [{"id": "1", "name": "Pen", "quantity": 10, "price": 2.5}])

    def test_bad_numbers_are_asked_again(self):
        self.run_with(inventory.add_item, "1", "Pen", "abc", "-1", "4", "nan", "inf", "3")
        self.assertEqual((inventory.items[0]["quantity"], inventory.items[0]["price"]), (4, 3.0))

    def test_sell_shows_bill_and_low_stock(self):
        self.add()
        out = self.run_with(inventory.sell_item, "1", "6")
        self.assertIn("Bill amount: 15.0", out)
        self.assertIn("Low stock", out)
        self.assertEqual(inventory.items[0]["quantity"], 4)

    def test_cannot_sell_more_than_stock(self):
        self.add()
        self.assertIn("Not enough stock", self.run_with(inventory.sell_item, "1", "11"))
        self.assertEqual(inventory.items[0]["quantity"], 10)

    def test_total_value(self):
        self.add()
        self.assertIn("25.0", self.run_with(inventory.total_value))

    def test_damaged_file_is_not_overwritten(self):
        with open(inventory.FILE, "w") as f:
            f.write("[ broken")
        with self.assertRaises(SystemExit):
            inventory.load_items()
        with open(inventory.FILE) as f:
            self.assertEqual(f.read(), "[ broken")


if __name__ == "__main__":
    unittest.main()
