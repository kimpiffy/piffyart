from django.db.models import Sum

from .models import CartItem


def cart_count(request):
    count = 0

    if request.user.is_authenticated:
        count = CartItem.objects.filter(cart__user=request.user).aggregate(
            total=Sum("quantity")
        )["total"] or 0
    else:
        cart = request.session.get("cart", {})
        if isinstance(cart, dict):
            count = sum(
                item["quantity"]
                for item in cart.values()
                if isinstance(item, dict)
                and type(item.get("quantity")) is int
                and item["quantity"] > 0
            )

    return {"cart_count": count}
