from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("applications/", views.app_list, name="app_list"),
    path("applications/new/", views.app_create, name="app_create"),
    path("applications/<int:pk>/edit/", views.app_edit, name="app_edit"),
    path("applications/<int:pk>/delete/", views.app_delete, name="app_delete"),
    path("report/", views.report, name="report"),
]
