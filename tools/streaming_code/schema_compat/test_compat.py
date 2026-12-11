import unittest
from compat import V1, evolve, check


class Compat(unittest.TestCase):
    def test_add_with_default_is_full(self):
        r = check(V1, evolve(V1, add=[{"name": "m", "type": "string", "default": ""}]))
        self.assertTrue(r["FULL"])

    def test_add_without_default_is_forward_only(self):
        r = check(V1, evolve(V1, add=[{"name": "m", "type": "string"}]))
        self.assertFalse(r["BACKWARD"])
        self.assertTrue(r["FORWARD"])

    def test_remove_required_field_is_backward_only(self):
        r = check(V1, evolve(V1, remove=["currency"]))
        self.assertTrue(r["BACKWARD"])
        self.assertFalse(r["FORWARD"])

    def test_type_change_breaks_both(self):
        r = check(V1, evolve(V1, retype=[("transaction_amount", "string")]))
        self.assertFalse(r["BACKWARD"] or r["FORWARD"])


if __name__ == "__main__":
    unittest.main()
