document.addEventListener("DOMContentLoaded", () => {
    // Prevent double-submission and show loading feedback on submit buttons
    document.querySelectorAll("form[data-loading-form]").forEach((form) => {
        form.addEventListener("submit", () => {
            const btn = form.querySelector('button[type="submit"]');
            if (btn && !btn.disabled) {
                btn.disabled = true;
                const loadingLabel = btn.getAttribute("data-loading-text") || "Please wait...";
                btn.innerHTML = `<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>${loadingLabel}`;
            }
        });
    });

    // Password visibility toggle buttons
    document.querySelectorAll("[data-toggle-password]").forEach((toggleBtn) => {
        toggleBtn.addEventListener("click", () => {
            const targetId = toggleBtn.getAttribute("data-toggle-password");
            const input = document.getElementById(targetId);
            if (!input) return;
            const isPassword = input.getAttribute("type") === "password";
            input.setAttribute("type", isPassword ? "text" : "password");
            const icon = toggleBtn.querySelector("i");
            if (icon) {
                icon.classList.toggle("bi-eye", !isPassword);
                icon.classList.toggle("bi-eye-slash", isPassword);
            }
        });
    });
});
