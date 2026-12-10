import random
import markdown2
from django.shortcuts import redirect, render

from . import util


def index(request):
    return render(request, "encyclopedia/index.html", {
        "entries": util.list_entries()
    })


def entry(request, title):
    content = util.get_entry(title)
    if content is None:
        return render(request, "encyclopedia/error.html", {
            "title": title,
            "message": f"A entrada '{title}' não foi encontrada na enciclopédia."
        })

    return render(request, "encyclopedia/entry.html", {
        "title": title,
        "content": markdown2.markdown(content)
    })


def search(request):
    query = request.GET.get("q", "").strip()
    entries = util.list_entries()

    # Correspondência exata (ignorando maiúsculas/minúsculas)
    for existing in entries:
        if existing.lower() == query.lower():
            return redirect("entry", title=existing)

    # Correspondência parcial (substring)
    matches = [existing for existing in entries if query.lower() in existing.lower()] if query else []

    return render(request, "encyclopedia/search.html", {
        "query": query,
        "matches": matches
    })


def new_page(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        content = request.POST.get("content", "")

        if not title:
            return render(request, "encyclopedia/new.html", {
                "error": "O título não pode estar vazio.",
                "title": title,
                "content": content
            })

        # Impede criar entrada duplicada (ignorando maiúsculas/minúsculas)
        for existing in util.list_entries():
            if existing.lower() == title.lower():
                return render(request, "encyclopedia/new.html", {
                    "error": f"Já existe uma entrada com o título '{existing}'.",
                    "title": title,
                    "content": content
                })

        util.save_entry(title, content)
        return redirect("entry", title=title)

    return render(request, "encyclopedia/new.html")


def edit_page(request, title):
    current_content = util.get_entry(title)
    if current_content is None:
        return render(request, "encyclopedia/error.html", {
            "title": title,
            "message": f"A entrada '{title}' não existe e não pode ser editada."
        })

    if request.method == "POST":
        content = request.POST.get("content", "")
        util.save_entry(title, content)
        return redirect("entry", title=title)

    return render(request, "encyclopedia/edit.html", {
        "title": title,
        "content": current_content
    })


def random_page(request):
    entries = util.list_entries()
    if not entries:
        return render(request, "encyclopedia/error.html", {
            "title": "Aleatória",
            "message": "Não existem entradas disponíveis na enciclopédia."
        })

    chosen = random.choice(entries)
    return redirect("entry", title=chosen)
