from .cart import clear_purchased_cart
from .models import CheckoutCartSnapshot


class GuestCartReconciliationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            session_ids = request.session.get("checkout_session_ids", [])
            if isinstance(session_ids, list) and session_ids:
                snapshots = CheckoutCartSnapshot.objects.filter(
                    stripe_session_id__in=session_ids, user__isnull=True,
                    order__isnull=False, cleared=False,
                ).select_related("order")
                for snapshot in snapshots:
                    clear_purchased_cart(request, snapshot.stripe_session_id, snapshot.order)
        return self.get_response(request)
