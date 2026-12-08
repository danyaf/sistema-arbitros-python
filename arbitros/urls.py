from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("registro/", views.registro, name="registro"),
    path("registro/listo/", views.registro_exitoso, name="registro_exitoso"),
    path("login/", auth_views.LoginView.as_view(template_name="arbitros/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("cuenta/", views.cuenta, name="cuenta"),
    path("pagos/nuevo/", views.subir_pago, name="subir_pago"),
]