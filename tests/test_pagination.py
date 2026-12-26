import unittest

from splitpot.errors import ValidationError
from splitpot.pagination import Page, make_page, read_page_params


class PageTests(unittest.TestCase):
    def test_partial_last_page(self):
            page = Page(number=2, size=10, total=25)
            self.assertEqual(page.pages, 3)
            self.assertTrue(page.has_next)
            self.assertTrue(page.has_prev)
            # second page offset should be 10
            self.assertEqual(page.offset, 10)
            # third page should have no next
            last_page = Page(number=3, size=10, total=25)
            self.assertFalse(last_page.has_next)
            self.assertTrue(last_page.has_prev)
            self.assertEqual(last_page.offset, 20)

    def test_first_page(self):
        page = Page(number=1, size=10, total=20)
        self.assertEqual(page.offset, 0)
        self.assertEqual(page.pages, 2)
        self.assertTrue(page.has_next)
        self.assertFalse(page.has_prev)

    def test_last_page(self):
        page = Page(number=2, size=10, total=20)
        self.assertEqual(page.offset, 10)
        self.assertFalse(page.has_next)
        self.assertTrue(page.has_prev)

    def test_empty_list_still_has_one_page(self):
        page = Page(number=1, size=10, total=0)
        self.assertEqual(page.pages, 1)
        self.assertFalse(page.has_next)

    def test_fewer_items_than_a_page(self):
        self.assertEqual(Page(number=1, size=10, total=5).pages, 1)

    def test_to_dict(self):
        self.assertEqual(Page(number=1, size=10, total=20).to_dict(), {
            "page": 1, "per_page": 10, "total": 20, "pages": 2,
            "has_next": True, "has_prev": False,
        })

    def test_page_past_the_end_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            make_page(3, 10, 20)
        self.assertEqual(ctx.exception.field, "page")


class ReadPageParamsTests(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(read_page_params({}, default_size=20, max_size=100), (1, 20))

    def test_explicit(self):
        self.assertEqual(read_page_params({"page": "3", "per_page": "5"},
                                          default_size=20, max_size=100), (3, 5))

    def test_invalid(self):
        for query in ({"page": "0"}, {"page": "abc"}, {"per_page": "-1"},
                      {"per_page": "101"}, {"page": "1.5"}):
            with self.subTest(query=query):
                with self.assertRaises(ValidationError):
                    read_page_params(query, default_size=20, max_size=100)


if __name__ == "__main__":
    unittest.main()
