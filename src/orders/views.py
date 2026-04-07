import json
from json import JSONDecodeError

from django.http import HttpRequest, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from pydantic import ValidationError

from src.orders.schemas import CreateOrderRequest
from src.service.exceptions import OrderServiceError
from src.service.service import service


@method_decorator(csrf_exempt, name="dispatch")
class CreateOrderView(View):
    http_method_names = ["post"]

    def post(self, request: HttpRequest, *args, **kwargs) -> JsonResponse:
        if request.content_type != "application/json":
            return JsonResponse(
                {"error": "Ожидается Content-Type: application/json"},
                status=415,
            )

        try:
            payload = json.loads(request.body)
            data = CreateOrderRequest.model_validate(payload)
            result = service.order_service.create_order(data)
        except JSONDecodeError:
            return JsonResponse({"error": "Некорректный JSON"}, status=400)
        except ValidationError as exc:
            return JsonResponse({"error": exc.errors()}, status=422)
        except OrderServiceError as exc:
            return JsonResponse({"error": exc.message}, status=exc.status)

        return JsonResponse(result.model_dump(mode="json"), status=201)
