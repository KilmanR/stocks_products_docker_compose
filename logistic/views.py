from django.shortcuts import render
from rest_framework.filters import SearchFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.viewsets import ModelViewSet

from logistic.models import Product, Stock
from logistic.serializers import ProductSerializer, StockSerializer


def home(request):
    return render(
        request,
        "logistic/home.html",
        {
            "products": Product.objects.all()[:5],
            "stocks": Stock.objects.all()[:5],
            "product_count": Product.objects.count(),
            "stock_count": Stock.objects.count(),
        },
    )


def product_list(request):
    return render(
        request,
        "logistic/product_list.html",
        {"products": Product.objects.all()},
    )


def stock_list(request):
    return render(
        request,
        "logistic/stock_list.html",
        {"stocks": Stock.objects.prefetch_related("positions__product")},
    )


class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100


class ProductViewSet(ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    filter_backends = [SearchFilter]
    search_fields = ["title", "description"]
    pagination_class = CustomPagination
    # при необходимости добавьте параметры фильтрации


class StockViewSet(ModelViewSet):
    queryset = Stock.objects.all()
    serializer_class = StockSerializer
    filter_backends = [SearchFilter]
    search_fields = ["positions__product__title", "positions__product__description"]
    pagination_class = CustomPagination
    # при необходимости добавьте параметры фильтрации
