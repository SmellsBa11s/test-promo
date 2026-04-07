from django.urls import path

from src.orders.views import CreateOrderView

urlpatterns = [
    path("", CreateOrderView.as_view(), name="create_order"),
]
