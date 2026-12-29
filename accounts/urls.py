from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import CustomerPasswordResetForm, LoginForm, StaffLoginForm

urlpatterns = [
    path(
        "login/",
        views.CustomerLoginView.as_view(
            template_name="registration/login.html", authentication_form=LoginForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path(
        "staff/login/",
        views.StaffLoginView.as_view(
            template_name="registration/staff_login.html", authentication_form=StaffLoginForm,
        ),
        name="staff_login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
    path("register/done/", views.registration_done, name="registration_done"),
    path("verify/confirm/", views.verify_email_confirm, name="verify_email_confirm"),
    path("verify/<str:token>/", views.verify_email, name="verify_email"),
    path("verify-existing/", views.legacy_email_request, name="legacy_email_request"),
    path("verify-existing/done/", views.legacy_email_done, name="legacy_email_done"),
    path("verify-existing/confirm/", views.legacy_email_confirm, name="legacy_email_confirm"),
    path("verify-existing/<uidb64>/<token>/", views.legacy_email_verify, name="legacy_email_verify"),
    path(
        "password-reset/",
        views.CustomerPasswordResetView.as_view(form_class=CustomerPasswordResetForm),
        name="password_reset",
    ),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", views.CustomerPasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(), name="password_reset_complete"),

    path("dashboard/", views.dashboard, name="dashboard"),
    path("orders/", views.customer_order_history, name="customer_order_history"),
    path("orders/<int:pk>/", views.customer_order_detail, name="customer_order_detail"),

    # Messages
    path("dashboard/messages/", views.dashboard_messages, name="dashboard_messages"),
    path("dashboard/messages/bulk-delete/", views.dashboard_messages_bulk_delete, name="dashboard_messages_bulk_delete"),
    path("dashboard/messages/<int:pk>/", views.dashboard_message_detail, name="dashboard_message_detail"),
    path("dashboard/messages/<int:pk>/delete/", views.dashboard_message_delete, name="dashboard_message_delete"),

    # Newsletter
    path("dashboard/newsletter/", views.dashboard_newsletter, name="dashboard_newsletter"),
    path("dashboard/newsletter/export/", views.dashboard_newsletter_export_csv, name="dashboard_newsletter_export_csv"),
    path("dashboard/newsletter/<int:pk>/delete/", views.dashboard_newsletter_delete, name="dashboard_newsletter_delete"),
]