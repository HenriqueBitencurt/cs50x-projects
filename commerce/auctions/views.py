from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .models import Bid, Category, Comment, Listing, User


def index(request):
    listings = Listing.objects.filter(is_active=True).order_by("-created_at")
    return render(request, "auctions/index.html", {
        "listings": listings,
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
            return render(request, "auctions/login.html", {
                "message": "Nome de utilizador e/ou palavra-passe inválidos."
            })
    else:
        return render(request, "auctions/login.html")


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
            return render(request, "auctions/register.html", {
                "message": "As palavras-passe têm de coincidir."
            })

        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "auctions/register.html", {
                "message": "Esse nome de utilizador já existe."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "auctions/register.html")


@login_required
def create_listing(request):
    categories = Category.objects.all().order_by("name")
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        description = request.POST.get("description", "").strip()
        starting_bid_raw = request.POST.get("starting_bid", "").strip()
        image_url = request.POST.get("image_url", "").strip() or None
        category_id = request.POST.get("category")

        try:
            starting_bid = Decimal(starting_bid_raw)
        except InvalidOperation:
            messages.error(request, "Lance inicial inválido.")
            return render(request, "auctions/create.html", {"categories": categories})

        if not title or not description or starting_bid <= 0:
            messages.error(request, "Preencha título, descrição e um lance inicial maior que zero.")
            return render(request, "auctions/create.html", {"categories": categories})

        category = Category.objects.filter(pk=category_id).first() if category_id else None

        listing = Listing.objects.create(
            title=title,
            description=description,
            starting_bid=starting_bid,
            current_price=starting_bid,
            image_url=image_url,
            owner=request.user,
            category=category,
        )
        return redirect("listing", listing_id=listing.id)

    return render(request, "auctions/create.html", {"categories": categories})


def listing_page(request, listing_id):
    listing = get_object_or_404(Listing, pk=listing_id)
    in_watchlist = request.user.is_authenticated and listing.watchlist.filter(pk=request.user.pk).exists()
    bid_count = listing.bids.count()
    highest_bid = listing.bids.order_by("-amount").first()
    comments = listing.comments.order_by("-timestamp")

    return render(request, "auctions/listing.html", {
        "listing": listing,
        "in_watchlist": in_watchlist,
        "bid_count": bid_count,
        "highest_bid": highest_bid,
        "comments": comments,
    })


@login_required
def toggle_watchlist(request, listing_id):
    listing = get_object_or_404(Listing, pk=listing_id)
    if listing.watchlist.filter(pk=request.user.pk).exists():
        listing.watchlist.remove(request.user)
    else:
        listing.watchlist.add(request.user)
    return redirect("listing", listing_id=listing.id)


@login_required
def watchlist_page(request):
    listings = request.user.watchlist.order_by("-created_at")
    return render(request, "auctions/watchlist.html", {"listings": listings})


@login_required
def place_bid(request, listing_id):
    listing = get_object_or_404(Listing, pk=listing_id)
    if request.method != "POST":
        return redirect("listing", listing_id=listing.id)

    if not listing.is_active:
        messages.error(request, "Este leilão já foi encerrado.")
        return redirect("listing", listing_id=listing.id)

    amount_raw = request.POST.get("amount", "").strip()
    try:
        amount = Decimal(amount_raw)
    except InvalidOperation:
        messages.error(request, "Valor de lance inválido.")
        return redirect("listing", listing_id=listing.id)

    has_bids = listing.bids.exists()
    current_reference = listing.current_price if listing.current_price is not None else listing.starting_bid

    is_valid = (amount > current_reference) if has_bids else (amount >= listing.starting_bid)
    if not is_valid:
        messages.error(request, "O lance não atende aos critérios mínimos exigidos.")
        return redirect("listing", listing_id=listing.id)

    Bid.objects.create(amount=amount, user=request.user, listing=listing)
    listing.current_price = amount
    listing.save(update_fields=["current_price"])
    messages.success(request, "Lance registado com sucesso.")
    return redirect("listing", listing_id=listing.id)


@login_required
def close_auction(request, listing_id):
    listing = get_object_or_404(Listing, pk=listing_id)
    if request.method == "POST" and request.user == listing.owner and listing.is_active:
        highest_bid = listing.bids.order_by("-amount").first()
        listing.is_active = False
        if highest_bid:
            listing.winner = highest_bid.user
        listing.save(update_fields=["is_active", "winner"])
        messages.success(request, "Leilão encerrado.")
    return redirect("listing", listing_id=listing.id)


@login_required
def add_comment(request, listing_id):
    listing = get_object_or_404(Listing, pk=listing_id)
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        if content:
            Comment.objects.create(content=content, user=request.user, listing=listing)
    return redirect("listing", listing_id=listing.id)


def categories_page(request):
    categories = Category.objects.all().order_by("name")
    return render(request, "auctions/categories.html", {"categories": categories})


def category_listings(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    listings = Listing.objects.filter(category=category, is_active=True).order_by("-created_at")
    return render(request, "auctions/category_listings.html", {
        "category": category,
        "listings": listings,
    })
