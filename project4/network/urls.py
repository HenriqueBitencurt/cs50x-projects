from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("register", views.register, name="register"),

    # Funcionalidades da rede social
    path("post/new", views.create_post, name="create_post"),
    path("profile/<str:username>", views.profile, name="profile"),
    path("profile/<str:username>/follow", views.toggle_follow, name="toggle_follow"),
    path("following", views.following, name="following"),

    # Endpoints assíncronos (JavaScript fetch)
    path("api/posts/<int:post_id>/edit", views.edit_post, name="edit_post"),
    path("api/posts/<int:post_id>/like", views.toggle_like, name="toggle_like"),
]
 