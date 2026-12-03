import unittest

from techgear_api.web import CART_COOKIE, _cart, decode_cookie, encode_cookie


class FakeRequest:
    def __init__(self, cookies: dict[str, str]) -> None:
        self.cookies = cookies


class WebStoreCookieTests(unittest.TestCase):
    product_id = "6af0def6452851a72e3520e1"

    def test_cookie_round_trip(self) -> None:
        value = {"6af0def6452851a72e3520e1": 3}
        encoded = encode_cookie(value)
        self.assertEqual(decode_cookie(encoded), value)

    def test_tampered_cookie_is_rejected(self) -> None:
        encoded = encode_cookie({"6af0def6452851a72e3520e1": 3})
        tampered = encoded[:-1] + ("a" if encoded[-1] != "a" else "b")
        self.assertIsNone(decode_cookie(tampered))

    def test_cart_only_accepts_valid_ids_and_positive_quantities(self) -> None:
        raw = encode_cookie(
            {
                "not-an-object-id": 1,
                "6af0def6452851a72e3520e2": -4,
            }
        )
        cart = _cart(FakeRequest({CART_COOKIE: raw}))
        self.assertEqual(cart, {})

    def test_cart_keeps_valid_entries(self) -> None:
        raw = encode_cookie({self.product_id: 2, "bad": 1})
        self.assertEqual(
            _cart(FakeRequest({CART_COOKIE: raw})),
            {self.product_id: 2},
        )


if __name__ == "__main__":
    unittest.main()
