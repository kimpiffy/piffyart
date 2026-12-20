import stripe
from django.core.management.base import BaseCommand, CommandError

from config import settings
from shop.models import CheckoutCartSnapshot
from shop.reservations import ReservationUnavailable, create_provider_session
from shop.views import process_verified_checkout


class Command(BaseCommand):
    help = "Safely reconcile reserved Stripe checkouts without releasing uncertain stock."

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--session-id", help="Reconcile a provider session found during manual review.")
        group.add_argument("--list", action="store_true", help="List unresolved reservation references.")

    def handle(self, *args, **options):
        if options["list"]:
            for snapshot in CheckoutCartSnapshot.objects.filter(
                reservation_status__in=["creating", "open"]
            ).order_by("pk"):
                self.stdout.write(
                    f"Reservation {snapshot.pk}: {snapshot.reservation_status}; "
                    f"reference {snapshot.reservation_key}; session {snapshot.stripe_session_id}"
                )
            return
        if not settings.STRIPE_SECRET_KEY:
            raise CommandError("Stripe secret key is not configured.")
        if options["session_id"]:
            try:
                checkout = stripe.checkout.Session.retrieve(
                    options["session_id"], api_key=settings.STRIPE_SECRET_KEY
                )
            except stripe.error.StripeError as exc:
                raise CommandError("Stripe session could not be verified; reservation retained.") from exc
            if process_verified_checkout(options["session_id"], checkout, "reconcile") != 200:
                raise CommandError("Stripe session does not match a valid reservation; review required.")
            self.stdout.write("Stripe session verified and reconciled.")
            return
        pending = list(CheckoutCartSnapshot.objects.filter(
            reservation_status__in=["creating", "open"]
        ).order_by("pk"))
        failed = 0
        for snapshot in pending:
            try:
                if snapshot.reservation_status == "creating":
                    create_provider_session(snapshot)
                    self.stdout.write(f"Reservation {snapshot.pk}: creation reconciled")
                    continue
                checkout = stripe.checkout.Session.retrieve(
                    snapshot.stripe_session_id, api_key=settings.STRIPE_SECRET_KEY
                )
                result = process_verified_checkout(snapshot.stripe_session_id, checkout, "reconcile")
                if result != 200:
                    failed += 1
                    self.stderr.write(f"Reservation {snapshot.pk}: review required")
                else:
                    self.stdout.write(f"Reservation {snapshot.pk}: verified")
            except (stripe.error.StripeError, ReservationUnavailable) as exc:
                failed += 1
                self.stderr.write(f"Reservation {snapshot.pk}: retained for review ({exc})")
        if failed:
            raise CommandError(f"{failed} reservation(s) need retry or review.")
