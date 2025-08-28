# posts/views.py
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions, pagination

from .models import Post
from .serializers import RegisterSerializer, UserSerializer, PostSerializer
from .permissions import IsOwnerOrReadOnly


class DefaultPageNumberPagination(pagination.PageNumberPagination):
    page_size = 10
    page_query_param = "page"
    page_size_query_param = "page_size"
    max_page_size = 50


class RegisterAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return Response({"detail": "Logged in successfully."})
        return Response({"detail": "Invalid credentials."}, status=status.HTTP_400_BAD_REQUEST)

class LogoutAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response({"detail": "Logged out."})


class PostListCreateAPIView(APIView):
    
    
    permission_classes = [permissions.AllowAny]  
    pagination_class = DefaultPageNumberPagination

    def get(self, request):
        posts = Post.objects.select_related("author").all()

        # Search by keyword in content 
        q = request.GET.get("q")
        if q:
            posts = posts.filter(content__icontains=q)

        # Filter by media type 
        media = request.GET.get("media", "both")
        if media == "text":
            posts = posts.filter(Q(image__isnull=True) | Q(image__exact=""))
        elif media == "image":
            posts = posts.filter(image__isnull=False)

        # Filter by user 
        username = request.GET.get("user")
        if username:
            posts = posts.filter(author__username=username)

        # Sort by date 
        date_sort = request.GET.get("date", "latest")
        if date_sort == "oldest":
            posts = posts.order_by("created_at")
        else:
            posts = posts.order_by("-created_at")

       
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(posts, request)
        serializer = PostSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        if not request.user.is_authenticated:
            return Response({"detail": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)

        serializer = PostSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MyPostsListAPIView(APIView):
    
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = DefaultPageNumberPagination

    def get(self, request):
        posts = Post.objects.select_related("author").filter(author=request.user)

        q = request.GET.get("q")
        if q:
            posts = posts.filter(content__icontains=q)

        media = request.GET.get("media", "both")
        if media == "text":
            posts = posts.filter(Q(image__isnull=True) | Q(image__exact=""))
        elif media == "image":
            posts = posts.filter(image__isnull=False)

        date_sort = request.GET.get("date", "latest")
        if date_sort == "oldest":
            posts = posts.order_by("created_at")
        else:
            posts = posts.order_by("-created_at")

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(posts, request)
        serializer = PostSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class PostDetailAPIView(APIView):
 
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_object(self, pk):
        try:
            return Post.objects.select_related("author").get(pk=pk)
        except Post.DoesNotExist:
            return None

    def get(self, request, pk):
        post = self.get_object(pk)
        if not post:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PostSerializer(post).data)

    def put(self, request, pk):
        post = self.get_object(pk)
        if not post:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        # Permission check
        if post.author != request.user:
            return Response({"detail": "You are not the owner."}, status=status.HTTP_403_FORBIDDEN)

        serializer = PostSerializer(post, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()  
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        post = self.get_object(pk)
        if not post:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        if post.author != request.user:
            return Response({"detail": "You are not the owner."}, status=status.HTTP_403_FORBIDDEN)

        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
