function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + "=")) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

document.addEventListener("DOMContentLoaded", () => {
    const csrftoken = getCookie("csrftoken");

    // Abrir modo de edição
    document.querySelectorAll(".edit-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            const id = btn.dataset.postId;
            document.querySelector(`#post-content-${id}`).classList.add("d-none");
            document.querySelector(`#edit-area-${id}`).classList.remove("d-none");
            btn.classList.add("d-none");
        });
    });

    // Cancelar edição
    document.querySelectorAll(".cancel-edit-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            const id = btn.dataset.postId;
            document.querySelector(`#edit-area-${id}`).classList.add("d-none");
            document.querySelector(`#post-content-${id}`).classList.remove("d-none");
            document.querySelector(`.edit-btn[data-post-id="${id}"]`).classList.remove("d-none");
        });
    });

    // Salvar edição via fetch
    document.querySelectorAll(".save-edit-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const id = btn.dataset.postId;
            const textarea = document.querySelector(`#edit-textarea-${id}`);
            const contentEl = document.querySelector(`#post-content-${id}`);

            const res = await fetch(`/api/posts/${id}/edit`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrftoken,
                },
                body: JSON.stringify({ content: textarea.value }),
            });

            if (res.ok) {
                const data = await res.json();
                contentEl.textContent = data.content;
                document.querySelector(`#edit-area-${id}`).classList.add("d-none");
                contentEl.classList.remove("d-none");
                document.querySelector(`.edit-btn[data-post-id="${id}"]`).classList.remove("d-none");
            }
        });
    });

    // Curtir / Descurtir via fetch
    document.querySelectorAll(".like-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const id = btn.dataset.postId;
            const res = await fetch(`/api/posts/${id}/like`, {
                method: "POST",
                headers: { "X-CSRFToken": csrftoken },
            });

            if (res.ok) {
                const data = await res.json();
                document.querySelector(`#like-count-${id}`).textContent = data.likes_count;
                btn.classList.toggle("btn-danger", data.liked);
                btn.classList.toggle("btn-outline-danger", !data.liked);
            }
        });
    });
});
