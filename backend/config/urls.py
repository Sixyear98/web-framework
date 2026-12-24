from django.urls import include, path

urlpatterns = [
    path("", include("apps.webadmin.urls")),
]
