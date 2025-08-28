from django.urls import path
from .views import (
    RegisterAPIView, LoginAPIView, LogoutAPIView,
    PostListCreateAPIView, MyPostsListAPIView, PostDetailAPIView
)

urlpatterns = [
    # Auth
    path("auth/register/", RegisterAPIView.as_view(), name="register"),
    path("auth/login/",    LoginAPIView.as_view(),    name="login"),
    path("auth/logout/",   LogoutAPIView.as_view(),   name="logout"),

    # Posts
    path("posts/",         PostListCreateAPIView.as_view(), name="posts-list-create"),
    path("my-posts/",      MyPostsListAPIView.as_view(),    name="my-posts"),
    path("posts/<int:pk>/",PostDetailAPIView.as_view(),     name="posts-detail"),
]
