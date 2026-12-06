from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from logistic.models import Product, Stock, StockProduct


class DemoPagesTest(TestCase):
    fixtures = ["demo_data.json"]

    def test_home_page(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Склады и товары")
        self.assertContains(response, "Кофе в зёрнах 1 кг")

    def test_products_page(self):
        response = self.client.get(reverse("product_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Кофе в зёрнах 1 кг")
        self.assertContains(response, "Шоколад тёмный 90 г")

    def test_stocks_page(self):
        response = self.client.get(reverse("stock_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Склад №1")
        self.assertContains(response, "Кофе в зёрнах 1 кг")

    def test_fixture_data(self):
        self.assertEqual(Product.objects.count(), 5)
        self.assertEqual(Stock.objects.count(), 3)
        self.assertEqual(StockProduct.objects.count(), 9)


class ProductAPITest(TestCase):
    fixtures = ["demo_data.json"]

    def setUp(self):
        self.client = APIClient()

    def test_list_products(self):
        response = self.client.get("/api/v1/products/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 5)

    def test_create_product(self):
        response = self.client.post(
            "/api/v1/products/",
            {"title": "Новый товар", "description": "Тест"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Product.objects.count(), 6)

    def test_create_product_requires_title(self):
        response = self.client.post(
            "/api/v1/products/",
            {"description": "без названия"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("title", response.data)

    def test_search_products(self):
        response = self.client.get("/api/v1/products/?search=Кофе")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.data["count"], 1)


class StockAPITest(TestCase):
    fixtures = ["demo_data.json"]

    def setUp(self):
        self.client = APIClient()

    def test_list_stocks(self):
        response = self.client.get("/api/v1/stocks/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)

    def test_create_stock_with_positions(self):
        response = self.client.post(
            "/api/v1/stocks/",
            {
                "address": "Склад Тест",
                "positions": [
                    {"product": 1, "quantity": 7, "price": 99.90},
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data["positions"]), 1)
        self.assertEqual(StockProduct.objects.count(), 10)

    def test_create_stock_requires_quantity(self):
        response = self.client.post(
            "/api/v1/stocks/",
            {
                "address": "Склад",
                "positions": [{"product": 1, "price": 50}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_update_stock_position(self):
        position = StockProduct.objects.filter(stock_id=1, product_id=1).first()
        self.assertIsNotNone(
            position, "в фикстуре должна быть позиция stock=1,product=1"
        )
        response = self.client.patch(
            "/api/v1/stocks/1/",
            {
                "address": "Склад №1 (обновл.)",
                "positions": [
                    {"product": 1, "quantity": 42, "price": 200.00},
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        position.refresh_from_db()
        self.assertEqual(position.quantity, 42)
        self.assertEqual(position.price, 200.00)
        Stock.objects.get(pk=1)  # склад жив
        self.assertEqual(Stock.objects.get(pk=1).address, "Склад №1 (обновл.)")


class SerializerLogicTest(TestCase):
    """Проверяет, что переопределённые create()/update() корректны."""

    fixtures = ["demo_data.json"]

    def test_update_or_create_does_not_duplicate(self):
        """PATCH с той же парой (stock, product) не должен плодить дубликаты."""
        client = APIClient()
        before = StockProduct.objects.count()
        client.patch(
            "/api/v1/stocks/1/",
            {
                "address": "Склад №1",
                "positions": [
                    {"product": 1, "quantity": 1, "price": 10.00},
                ],
            },
            format="json",
        )
        after = StockProduct.objects.count()
        self.assertLessEqual(after, before + 1)
        self.assertEqual(
            StockProduct.objects.filter(stock_id=1, product_id=1).count(), 1
        )
