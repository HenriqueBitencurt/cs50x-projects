import json
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import Follow, Post, User


def paginate_posts(request, queryset):
    paginator = Paginator(queryset, 10)
    page_number = request.GET.get("page")
    return paginator.get_page(page_number)


def index(request):
    posts = Post.objects.all()
    page_obj = paginate_posts(request, posts)
    return render(request, "network/index.html", {
        "page_obj": page_obj,
        "page_title": "All Posts",
        "show_compose": True,
    })


def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "network/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "network/login.html")


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]

        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "network/register.html", {
                "message": "Passwords must match."
            })

        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "network/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "network/register.html")


@login_required
@require_POST
def create_post(request):
    content = request.POST.get("content", "").strip()
    if content:
        Post.objects.create(author=request.user, content=content)
    return redirect("index")


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)
    posts = Post.objects.filter(author=profile_user)
    page_obj = paginate_posts(request, posts)

    followers_count = Follow.objects.filter(target=profile_user).count()
    following_count = Follow.objects.filter(follower=profile_user).count()
    is_following = False

    if request.user.is_authenticated and request.user != profile_user:
        is_following = Follow.objects.filter(
            follower=request.user, target=profile_user
        ).exists()

    return render(request, "network/profile.html", {
        "profile_user": profile_user,
        "page_obj": page_obj,
        "followers_count": followers_count,
        "following_count": following_count,
        "is_following": is_following,
    })


@login_required
@require_POST
def toggle_follow(request, username):
    target_user = get_object_or_404(User, username=username)
    if target_user != request.user:
        follow_obj = Follow.objects.filter(follower=request.user, target=target_user)
        if follow_obj.exists():
            follow_obj.delete()
        else:
            Follow.objects.create(follower=request.user, target=target_user)
    return redirect("profile", username=target_user.username)


@login_required
def following(request):
    followed_users = Follow.objects.filter(follower=request.user).values_list("target", flat=True)
    posts = Post.objects.filter(author__in=followed_users)
    page_obj = paginate_posts(request, posts)
    return render(request, "network/index.html", {
        "page_obj": page_obj,
        "page_title": "Following",
        "show_compose": False,
    })


@login_required
@require_POST
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return JsonResponse({"error": "Você não tem permissão para editar este post."}, status=403)

    data = json.loads(request.body or "{}")
    new_content = data.get("content", "").strip()
    if not new_content:
        return JsonResponse({"error": "O conteúdo não pode ficar vazio."}, status=400)

    post.content = new_content
    post.save()
    return JsonResponse({"content": post.content})


@login_required
@require_POST
def toggle_like(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user in post.likes.all():
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True

    return JsonResponse({"liked": liked, "likes_count": post.likes.count()})
