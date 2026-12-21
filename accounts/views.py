from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse
from django.utils import timezone
import csv

from pages.models import ContactMessage, NewsletterSubscriber
from shop.models import Order
from .forms import RegistrationForm


def staff_required(view_func):
    """
    Staff-only pages for your custom dashboard sections.
    You can loosen this to login_required later if you want.
    """
    return user_passes_test(lambda u: u.is_authenticated and u.is_staff)(view_func)


@login_required
def dashboard(request):
    if request.user.is_staff:
        return render(request, "accounts/dashboard.html")
    orders = Order.objects.filter(user=request.user).prefetch_related("items").order_by("-created_at", "-pk")
    return render(request, "accounts/customer_dashboard.html", {"orders": orders})


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your account has been created. Please log in.")
        return redirect("login")
    return render(request, "registration/register.html", {"form": form})


@login_required
def customer_order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.filter(user=request.user).prefetch_related("items"), pk=pk
    )
    return render(request, "accounts/customer_order_detail.html", {"order": order})


@staff_required
def dashboard_messages(request):
    qs = ContactMessage.objects.order_by("-created_at")
    return render(request, "accounts/dashboard_messages.html", {"messages_qs": qs})


@staff_required
def dashboard_message_detail(request, pk):
    msg = get_object_or_404(ContactMessage, pk=pk)

    if request.method == "POST":
        if not msg.is_read:
            msg.is_read = True
            msg.save(update_fields=["is_read"])

        if request.POST.get("action") == "open":
            return redirect("dashboard_message_detail", pk=msg.pk)

        msg.admin_notes = request.POST.get("admin_notes", "")

        # checkbox returns "1" if checked
        mark_replied = request.POST.get("mark_replied") == "1"
        if mark_replied and not msg.is_replied:
            msg.is_replied = True
            msg.replied_at = timezone.now()

        msg.save()
        return redirect("dashboard_message_detail", pk=msg.pk)

    return render(request, "accounts/dashboard_message_detail.html", {"msg": msg})


@staff_required
def dashboard_message_delete(request, pk):
    msg = get_object_or_404(ContactMessage, pk=pk)
    if request.method == "POST":
        msg.delete()
        return redirect("dashboard_messages")
    return render(request, "accounts/dashboard_message_delete.html", {"msg": msg})


@staff_required
def dashboard_newsletter(request):
    qs = NewsletterSubscriber.objects.order_by("-created_at")
    return render(request, "accounts/dashboard_newsletter.html", {"subs_qs": qs})


@staff_required
def dashboard_newsletter_delete(request, pk):
    sub = get_object_or_404(NewsletterSubscriber, pk=pk)
    if request.method == "POST":
        sub.delete()
        return redirect("dashboard_newsletter")
    return render(request, "accounts/dashboard_newsletter_delete.html", {"sub": sub})


@staff_required
def dashboard_newsletter_export_csv(request):
    """
    CSV export to upload to Mailchimp.
    """
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="newsletter_subscribers.csv"'

    writer = csv.writer(response)
    writer.writerow(["email", "created_at", "is_active"])

    for sub in NewsletterSubscriber.objects.order_by("-created_at"):
        writer.writerow([sub.email, sub.created_at.isoformat(), sub.is_active])

    return response