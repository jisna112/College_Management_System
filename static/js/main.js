document.addEventListener("DOMContentLoaded", function () {
    // Enable Bootstrap client-side validation on .needs-validation forms
    const forms = document.querySelectorAll(".needs-validation");
    Array.from(forms).forEach(function (form) {
        form.addEventListener(
            "submit",
            function (event) {
                if (!form.checkValidity()) {
                    event.preventDefault();
                    event.stopPropagation();
                }
                form.classList.add("was-validated");
            },
            false
        );
    });

    // Global delete confirmation modal handler
    const deleteModalEl = document.getElementById("confirmDeleteModal");
    if (deleteModalEl) {
        deleteModalEl.addEventListener("show.bs.modal", function (event) {
            const button = event.relatedTarget;
            const actionUrl = button.getAttribute("data-action");
            const itemName = button.getAttribute("data-name") || "this record";
            const form = deleteModalEl.querySelector("#confirmDeleteForm");
            const textEl = deleteModalEl.querySelector("#confirmDeleteText");
            if (form && actionUrl) {
                form.setAttribute("action", actionUrl);
            }
            if (textEl) {
                textEl.textContent = `Are you sure you want to delete ${itemName}? This action cannot be undone.`;
            }
        });
    }

    // Mark all attendance status buttons helper
    const markAllBtns = document.querySelectorAll("[data-mark-all]");
    markAllBtns.forEach(function (btn) {
        btn.addEventListener("click", function () {
            const targetStatus = btn.getAttribute("data-mark-all");
            const radios = document.querySelectorAll(`input[type="radio"][value="${targetStatus}"]`);
            radios.forEach(function (radio) {
                radio.checked = true;
            });
        });
    });

    // Auto-dismiss flash alerts after 6 seconds
    const alerts = document.querySelectorAll(".alert.auto-dismiss");
    alerts.forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            bsAlert.close();
        }, 6000);
    });
});
