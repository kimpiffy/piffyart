# portfolio/urls.py
from django.urls import path
from . import views

app_name = 'portfolio'  # Define the namespace for portfolio app

urlpatterns = [
    path('people/', views.people, name='people'),
    path('digital/', views.digital, name='digital'),  # Corrected name
    path('art/', views.art, name='art'),  # Corrected name
    path('art/<slug:slug>/', views.art_project_detail, name='art_project_detail'),
]
