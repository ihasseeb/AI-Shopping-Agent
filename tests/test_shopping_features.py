import gc
import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import shopping_agent
from chat_selection import (
    is_add_to_cart_request,
    is_explicit_order_request,
    resolve_recommended_product,
)
from category_art import CATEGORY_IMAGES, RESOURCE_DIR, category_image_data_uri


PROJECT_DIR = Path(__file__).resolve().parents[1]
APP_PATH = PROJECT_DIR / "app.py"


class ShoppingFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_db_path = shopping_agent.DB_PATH
        cls.temp_dir = tempfile.mkdtemp(prefix="shopping-agent-tests-")
        cls.test_db_path = os.path.join(cls.temp_dir, "store.db")
        shutil.copy2(cls.original_db_path, cls.test_db_path)
        shopping_agent.DB_PATH = cls.test_db_path

    @classmethod
    def tearDownClass(cls):
        shopping_agent.DB_PATH = cls.original_db_path
        gc.collect()
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def make_app(self):
        return AppTest.from_file(str(APP_PATH)).run(timeout=30)

    def test_every_catalog_category_has_consistent_category_art(self):
        conn = sqlite3.connect(self.test_db_path)
        try:
            categories = {
                row[0]
                for row in conn.execute(
                    "SELECT DISTINCT category FROM products"
                ).fetchall()
            }
        finally:
            conn.close()

        self.assertTrue(categories.issubset(CATEGORY_IMAGES))
        for category in categories:
            image_path = RESOURCE_DIR / CATEGORY_IMAGES[category]
            self.assertTrue(image_path.is_file(), category)
            self.assertTrue(category_image_data_uri(category).startswith(
                "data:image/svg+xml;base64,"
            ))
            self.assertIn('viewBox="0 0 640 360"', image_path.read_text())

    def test_catalog_renders_uniform_category_art_cards(self):
        app = self.make_app()
        app.radio(key="navigation").set_value(
            ":material/storefront: Shop catalog"
        ).run(timeout=30)

        self.assertGreaterEqual(
            len(app.get("html")),
            len(app.subheader),
        )
        self.assertTrue(
            any(
                'alt="Honey category illustration"' in element.value
                for element in app.get("html")
            )
        )
        self.assertFalse(app.exception, str(app.exception))

    def test_all_pages_render_without_errors(self):
        app = self.make_app()
        self.assertFalse(app.exception, str(app.exception))

        pages = [
            ":material/storefront: Shop catalog",
            ":material/chat: AI assistant",
            ":material/image_search: Shop by image",
            ":material/shopping_bag: Cart",
            ":material/receipt_long: Orders",
        ]
        for page in pages:
            app.radio(key="navigation").set_value(page).run(timeout=30)
            self.assertFalse(app.exception, f"{page}: {app.exception}")

    def test_catalog_filters_include_rating_and_price(self):
        app = self.make_app()
        app.radio(key="navigation").set_value(
            ":material/storefront: Shop catalog"
        ).run(timeout=30)
        app.session_state["catalog_applied_filters"] = {
            "query": "organic honey",
            "category": "All categories",
            "price_limit": 20.0,
            "minimum_rating": 4.5,
            "organic": "Organic only",
            "sort_order": "Top rated",
        }
        app.run(timeout=30)

        names = {element.value for element in app.subheader}
        self.assertTrue(
            {
                "Organic Raw Honey",
                "Organic Buckwheat Honey",
                "Organic Acacia Honey",
            }.issubset(names)
        )
        self.assertNotIn("Organic Manuka Honey", names)
        self.assertFalse(app.exception, str(app.exception))

    def test_product_cards_expose_customer_reviews(self):
        app = self.make_app()
        app.radio(key="navigation").set_value(
            ":material/storefront: Shop catalog"
        ).run(timeout=30)
        review_text = " ".join(
            element.value for element in app.get("markdown")
        )
        self.assertIn("Perfect mild flavor", review_text)
        self.assertFalse(app.exception, str(app.exception))

    def test_image_search_has_description_fallback(self):
        with patch.dict(os.environ, {"GROQ_VISION_MODEL": ""}):
            app = self.make_app()
            app.radio(key="navigation").set_value(
                ":material/image_search: Shop by image"
            ).run(timeout=30)
        self.assertEqual(len(app.file_uploader), 1)
        self.assertIn(
            "Describe the product in the photo",
            [widget.label for widget in app.text_input],
        )
        self.assertFalse(app.exception, str(app.exception))

    def test_uploaded_image_and_description_find_catalog_matches(self):
        image_bytes = (PROJECT_DIR / "resources" / "honey.png").read_bytes()
        with patch.dict(os.environ, {"GROQ_VISION_MODEL": ""}):
            app = self.make_app()
            app.radio(key="navigation").set_value(
                ":material/image_search: Shop by image"
            ).run(timeout=30)
            app.file_uploader[0].upload(
                "honey.png", image_bytes, "image/png"
            ).run(timeout=30)
            app.text_input[0].set_value("organic honey").run(timeout=30)
            app.button[0].click().run(timeout=30)

        self.assertFalse(app.exception, str(app.exception))
        product_names = {element.value for element in app.subheader}
        self.assertIn("Organic Raw Honey", product_names)
        self.assertIn(
            "image was not analyzed by a vision model",
            " ".join(element.value for element in app.get("markdown")),
        )

    def test_chat_selection_adds_only_an_explicit_recommendation(self):
        choices = [1, 5, 7]
        self.assertEqual(resolve_recommended_product("order 2", choices), 5)
        self.assertEqual(resolve_recommended_product("order #2", choices), 5)
        self.assertEqual(resolve_recommended_product("order number 2", choices), 5)
        self.assertEqual(resolve_recommended_product("2", choices), 5)
        self.assertEqual(resolve_recommended_product("get me #3", choices), 7)
        self.assertEqual(resolve_recommended_product("the first one", choices), 1)
        self.assertEqual(resolve_recommended_product("buy ID:7", choices), 7)
        self.assertIsNone(resolve_recommended_product("tell me more", choices))
        self.assertIsNone(resolve_recommended_product("yes", choices))
        self.assertEqual(resolve_recommended_product("yes", [1]), 1)

    def test_order_intent_requires_an_explicit_purchase_request(self):
        self.assertTrue(is_explicit_order_request("order 2"))
        self.assertTrue(is_explicit_order_request("buy the second one"))
        self.assertTrue(is_explicit_order_request("yes"))
        self.assertFalse(is_explicit_order_request("how do I order 2?"))
        self.assertFalse(is_explicit_order_request("the second one"))
        self.assertFalse(is_explicit_order_request("add it to my cart"))

    def test_cart_intent_resolves_products_from_recommendations(self):
        choices = [1, 5, 7]
        self.assertTrue(is_add_to_cart_request("add #2 to my cart"))
        self.assertEqual(resolve_recommended_product("add 2 to cart", choices), 5)
        self.assertEqual(
            resolve_recommended_product("add the second one to my cart", choices),
            5,
        )
        self.assertEqual(resolve_recommended_product("add it to my cart", [5]), 5)
        self.assertIsNone(resolve_recommended_product("add it to my cart", choices))

    def test_chat_add_to_cart_request_adds_product_without_ordering(self):
        conn = sqlite3.connect(self.test_db_path)
        try:
            before_count = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE product_id = 2"
            ).fetchone()[0]
        finally:
            conn.close()

        app = self.make_app()
        app.session_state["chat_messages"] = [
            {
                "role": "assistant",
                "content": "#1. Wildflower Honey (ID:2)",
                "recommendation_ids": [2],
            }
        ]
        app.radio(key="navigation").set_value(
            ":material/chat: AI assistant"
        ).run(timeout=30)
        app.chat_input[0].set_value("add it to my cart").run(timeout=30)

        self.assertFalse(app.exception, str(app.exception))
        self.assertEqual(app.session_state["cart"], {2: 1})
        self.assertIn(
            "Added **Wildflower Honey**",
            app.session_state["chat_messages"][-1]["content"],
        )
        conn = sqlite3.connect(self.test_db_path)
        try:
            after_count = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE product_id = 2"
            ).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(after_count, before_count)

    def test_chat_order_request_places_selected_product_directly(self):
        conn = sqlite3.connect(self.test_db_path)
        try:
            before_count = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE product_id = 2"
            ).fetchone()[0]
        finally:
            conn.close()

        app = self.make_app()
        app.session_state["chat_messages"] = [
            {
                "role": "assistant",
                "content": "#1. Wildflower Honey (ID:2)",
                "recommendation_ids": [2],
            }
        ]
        app.radio(key="navigation").set_value(
            ":material/chat: AI assistant"
        ).run(timeout=30)
        app.chat_input[0].set_value("order 2").run(timeout=30)

        self.assertFalse(app.exception, str(app.exception))
        self.assertEqual(app.session_state["cart"], {})
        self.assertEqual(app.session_state["last_recommendation_ids"], [])
        self.assertIn(
            "Demo order #",
            app.session_state["chat_messages"][-1]["content"],
        )
        self.assertIn("Wildflower Honey", app.session_state["chat_messages"][-1]["content"])

        conn = sqlite3.connect(self.test_db_path)
        try:
            after_count = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE product_id = 2"
            ).fetchone()[0]
            latest_total = conn.execute(
                "SELECT total FROM order_batches ORDER BY id DESC LIMIT 1"
            ).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(after_count - before_count, 1)
        self.assertAlmostEqual(latest_total, 12.99)

    def test_chat_recommendations_have_direct_add_to_cart_actions(self):
        app = self.make_app()
        app.session_state["chat_messages"] = [
            {
                "role": "assistant",
                "content": "Organic Raw Honey (ID:1)",
                "recommendation_ids": [1],
            }
        ]
        app.radio(key="navigation").set_value(
            ":material/chat: AI assistant"
        ).run(timeout=30)
        app.button(key="chat_add_0_1").click().run(timeout=30)
        self.assertEqual(app.session_state["cart"][1], 1)
        self.assertFalse(app.exception, str(app.exception))

    def test_cart_requires_confirmation_and_saves_quantity(self):
        app = self.make_app()
        app.radio(key="navigation").set_value(
            ":material/storefront: Shop catalog"
        ).run(timeout=30)
        app.button(key="catalog_cart_1").click().run(timeout=30)
        app.radio(key="navigation").set_value(
            ":material/shopping_bag: Cart"
        ).run(timeout=30)
        app.number_input(key="cart_quantity_1").set_value(2).run(timeout=30)
        self.assertEqual(app.session_state["cart"][1], 2)

        conn = sqlite3.connect(self.test_db_path)
        try:
            before_count = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE product_id = 1"
            ).fetchone()[0]
        finally:
            conn.close()

        app.button(key="review_cart").click().run(timeout=30)
        self.assertTrue(app.session_state["cart_confirmation_pending"])
        conn = sqlite3.connect(self.test_db_path)
        try:
            before_confirmation_count = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE product_id = 1"
            ).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(before_confirmation_count, before_count)
        app.button(key="confirm_cart_order").click().run(timeout=30)
        self.assertFalse(app.exception, str(app.exception))
        self.assertTrue(app.success)
        self.assertFalse(app.session_state["cart"])

        conn = sqlite3.connect(self.test_db_path)
        try:
            after_count = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE product_id = 1"
            ).fetchone()[0]
            latest_total = conn.execute(
                "SELECT total FROM order_batches ORDER BY id DESC LIMIT 1"
            ).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(after_count - before_count, 2)
        self.assertAlmostEqual(latest_total, 29.98)

    def test_invalid_cart_rolls_back_without_creating_partial_order(self):
        conn = sqlite3.connect(self.test_db_path)
        try:
            before_count = conn.execute(
                "SELECT COUNT(*) FROM orders"
            ).fetchone()[0]
            conn.close()
            with self.assertRaises(ValueError):
                shopping_agent.checkout_cart(
                    [
                        {"product_id": 1, "quantity": 1},
                        {"product_id": 99999, "quantity": 1},
                    ]
                )
            conn = sqlite3.connect(self.test_db_path)
            after_count = conn.execute(
                "SELECT COUNT(*) FROM orders"
            ).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(after_count, before_count)


if __name__ == "__main__":
    unittest.main()
