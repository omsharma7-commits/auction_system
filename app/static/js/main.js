// Online Auction System client-side validation, countdowns, and confirm dialogs

document.addEventListener("DOMContentLoaded", () => {
    initRegisterValidation();
    initLoginValidation();
    initCreateAuctionValidation();
    initBidValidation();
    initConfirmDialogs();
    initCountdowns();
});

function initRegisterValidation() {
    const form = document.getElementById("registerForm");
    if (!form) return;

    const emailRegex = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;
    const phoneRegex = /^\d{10}$/;
    const usernameRegex = /^[A-Za-z0-9_]{4,20}$/;

    form.addEventListener("submit", (event) => {
        const name = form.querySelector("#name");
        const email = form.querySelector("#email");
        const phone = form.querySelector("#phone");
        const username = form.querySelector("#username");
        const password = form.querySelector("#password");
        const confirmPassword = form.querySelector("#confirm_password");

        setFieldValidity(name, name.value.trim().length >= 2 && name.value.trim().length <= 100);
        setFieldValidity(email, emailRegex.test(email.value.trim()));
        setFieldValidity(phone, phoneRegex.test(phone.value.trim()));
        setFieldValidity(username, usernameRegex.test(username.value.trim()));

        const pw = password.value;
        const pwValid = pw.length >= 8 && /[A-Za-z]/.test(pw) && /\d/.test(pw);
        setFieldValidity(password, pwValid);
        setFieldValidity(confirmPassword, confirmPassword.value === pw && pw.length > 0);

        if (!form.checkValidity() || form.querySelectorAll(".is-invalid").length > 0) {
            event.preventDefault();
            event.stopPropagation();
        }
    });
}

function initLoginValidation() {
    const form = document.getElementById("loginForm");
    if (!form) return;

    form.addEventListener("submit", (event) => {
        const identifier = form.querySelector("#identifier");
        const password = form.querySelector("#password");

        setFieldValidity(identifier, identifier.value.trim().length > 0);
        setFieldValidity(password, password.value.length > 0);

        if (form.querySelectorAll(".is-invalid").length > 0) {
            event.preventDefault();
            event.stopPropagation();
        }
    });
}

function initCreateAuctionValidation() {
    const form = document.getElementById("createAuctionForm");
    if (!form) return;

    form.addEventListener("submit", (event) => {
        const itemName = form.querySelector("#item_name");
        const description = form.querySelector("#description");
        const category = form.querySelector("#category");
        const startingPrice = form.querySelector("#starting_price");
        const duration = form.querySelector("#duration_hours");

        const priceVal = parseFloat(startingPrice.value);
        const durVal = Number(duration.value);

        setFieldValidity(itemName, itemName.value.trim().length >= 3 && itemName.value.trim().length <= 150);
        setFieldValidity(description, description.value.trim().length >= 10);
        setFieldValidity(category, category.value.trim().length > 0);
        setFieldValidity(startingPrice, !Number.isNaN(priceVal) && priceVal > 0);
        setFieldValidity(duration, Number.isInteger(durVal) && durVal >= 1 && durVal <= 168);

        if (form.querySelectorAll(".is-invalid").length > 0) {
            event.preventDefault();
            event.stopPropagation();
        }
    });
}

function initBidValidation() {
    const form = document.getElementById("bidForm");
    if (!form) return;

    form.addEventListener("submit", (event) => {
        const input = form.querySelector("#bid_amount");
        const currentHigh = parseFloat(form.dataset.currentHigh || "0");
        const amount = parseFloat(input.value);
        const valid = !Number.isNaN(amount) && amount >= currentHigh + 1;

        setFieldValidity(input, valid);
        if (!valid) {
            event.preventDefault();
            event.stopPropagation();
        }
    });
}

function initConfirmDialogs() {
    document.querySelectorAll("[data-confirm]").forEach((el) => {
        el.addEventListener("click", (event) => {
            const msg = el.getAttribute("data-confirm") || "Are you sure?";
            if (!window.confirm(msg)) {
                event.preventDefault();
            }
        });
    });
}

function initCountdowns() {
    const elements = document.querySelectorAll(".countdown-timer[data-end-time]");
    if (!elements.length) return;

    const updateAll = () => {
        const nowMs = Date.now();
        elements.forEach((el) => {
            const endStr = el.dataset.endTime;
            if (!endStr) {
                el.textContent = "N/A";
                return;
            }
            const endMs = new Date(endStr).getTime();
            const serverNowStr = el.dataset.serverNow;
            let offsetMs = 0;
            if (serverNowStr && !el.dataset.offsetComputed) {
                offsetMs = new Date(serverNowStr).getTime() - nowMs;
                el.dataset.offsetMs = String(offsetMs);
                el.dataset.offsetComputed = "1";
            } else if (el.dataset.offsetMs) {
                offsetMs = parseFloat(el.dataset.offsetMs) || 0;
            }

            const diffSec = Math.floor((endMs - (nowMs + offsetMs)) / 1000);
            if (diffSec <= 0) {
                el.textContent = "Ended";
                el.classList.remove("text-success", "text-primary");
                el.classList.add("text-danger", "fw-semibold");
                return;
            }

            const days = Math.floor(diffSec / 86400);
            const hours = Math.floor((diffSec % 86400) / 3600);
            const minutes = Math.floor((diffSec % 3600) / 60);
            const seconds = diffSec % 60;

            const parts = [];
            if (days > 0) parts.push(`${days}d`);
            parts.push(`${String(hours).padStart(2, "0")}h`);
            parts.push(`${String(minutes).padStart(2, "0")}m`);
            parts.push(`${String(seconds).padStart(2, "0")}s`);
            el.textContent = parts.join(" ");
        });
    };

    updateAll();
    setInterval(updateAll, 1000);
}

function setFieldValidity(input, isValid) {
    if (!input) return;
    if (isValid) {
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");
    } else {
        input.classList.remove("is-valid");
        input.classList.add("is-invalid");
    }
}
