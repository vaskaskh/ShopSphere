(function () {
  "use strict";

  document.documentElement.classList.add("js");
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const csrfToken = () => ($('meta[name="csrf-token"]') || {}).content || "";
  const PLACEHOLDER = "/static/images/placeholder.svg";

  document.addEventListener("error", (event) => {
    const img = event.target;
    if (img.tagName === "IMG" && !img.dataset.fallback) {
      img.dataset.fallback = "1";
      img.src = PLACEHOLDER;
    }
  }, true);

  const stack = $("[data-toast-stack]");
  function dismiss(toast) {
    if (!toast || toast.classList.contains("is-leaving")) return;
    toast.classList.add("is-leaving");
    setTimeout(() => toast.remove(), 350);
  }
  function autoDismiss(toast, delay = 4500) { setTimeout(() => dismiss(toast), delay); }
  function showToast(message, type = "success") {
    if (!stack) return;
    const toast = document.createElement("div");
    toast.className = `toast toast--${type}`;
    toast.setAttribute("role", "status");
    toast.innerHTML = '<span class="toast__dot" aria-hidden="true"></span><span></span>' +
      '<button type="button" class="toast__close" aria-label="დახურვა" data-toast-close>×</button>';
    toast.children[1].textContent = message;
    stack.appendChild(toast);
    autoDismiss(toast);
  }
  $$(".toast").forEach((t) => autoDismiss(t, t.classList.contains("toast--error") ? 7000 : 4500));
  document.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-toast-close]");
    if (btn) dismiss(btn.closest(".toast"));
  });

  const header = $("[data-header]");
  if (header) {
    const onScroll = () => header.classList.toggle("is-scrolled", window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  const nav = $("[data-nav]");
  const navToggle = $("[data-nav-toggle]");
  const backdrop = $("[data-nav-backdrop]");
  function setNav(open) {
    if (!nav) return;
    nav.classList.toggle("is-open", open);
    const header = $("[data-header]");
    header && header.classList.toggle("nav-open", open);
    backdrop && backdrop.classList.toggle("is-open", open);
    navToggle && navToggle.setAttribute("aria-expanded", String(open));
    document.body.style.overflow = open ? "hidden" : "";
  }
  navToggle && navToggle.addEventListener("click", () => setNav(!nav.classList.contains("is-open")));
  backdrop && backdrop.addEventListener("click", () => { setNav(false); setFilters(false); });
  const navClose = $("[data-nav-close]");
  navClose && navClose.addEventListener("click", () => setNav(false));
  window.addEventListener("resize", () => { if (window.innerWidth > 960 && nav && nav.classList.contains("is-open")) setNav(false); });

  document.addEventListener("click", (e) => {
    const toggle = e.target.closest("[data-dropdown-toggle]");
    $$(".nav-dropdown.is-open, .account-menu.is-open").forEach((dd) => {
      if (!toggle || !dd.contains(toggle)) {
        dd.classList.remove("is-open");
        const t = $("[data-dropdown-toggle]", dd);
        t && t.setAttribute("aria-expanded", "false");
      }
    });
    if (toggle) {
      const parent = toggle.parentElement;
      const open = !parent.classList.contains("is-open");
      parent.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      $$(".is-open").forEach((el) => el.classList.remove("is-open"));
      setNav(false);
    }
  });

  const filters = $("[data-filters]");
  function setFilters(open) {
    if (!filters) return;
    filters.classList.toggle("is-open", open);
    backdrop && backdrop.classList.toggle("is-open", open);
    document.body.style.overflow = open ? "hidden" : "";
  }
  $$("[data-filters-open]").forEach((b) => b.addEventListener("click", () => setFilters(true)));
  $$("[data-filters-close]").forEach((b) => b.addEventListener("click", () => setFilters(false)));

  $$("[data-autosubmit]").forEach((el) => el.addEventListener("change", () => el.form && el.form.submit()));

  $$("[data-qty]").forEach((wrap) => {
    const input = $('input[type="number"]', wrap);
    if (!input) return;
    const min = () => parseInt(input.min || "0", 10);
    const max = () => parseInt(input.max || "99", 10);
    let timer = null;
    const commit = () => {
      if (!wrap.hasAttribute("data-qty-autosubmit")) return;
      clearTimeout(timer);
      timer = setTimeout(() => wrap.submit(), 450);
    };
    const set = (value) => {
      const clamped = Math.max(min(), Math.min(max(), value));
      if (clamped !== parseInt(input.value, 10)) { input.value = clamped; commit(); }
    };
    $("[data-qty-dec]", wrap)?.addEventListener("click", () => set((parseInt(input.value, 10) || 0) - 1));
    $("[data-qty-inc]", wrap)?.addEventListener("click", () => set((parseInt(input.value, 10) || 0) + 1));
    input.addEventListener("change", () => set(parseInt(input.value, 10) || min()));
  });

  function updateBadge(count) {
    $$("[data-cart-count]").forEach((badge) => {
      badge.textContent = count;
      badge.classList.toggle("is-empty", !count);
      badge.classList.remove("is-bump");
      void badge.offsetWidth;
      badge.classList.add("is-bump");
    });
  }
  $$("form[data-ajax-cart]").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const button = $('button[type="submit"]', form);
      button && button.classList.add("is-loading");
      try {
        const response = await fetch(form.action, {
          method: "POST",
          body: new FormData(form),
          headers: { "Accept": "application/json", "X-Requested-With": "fetch", "X-CSRFToken": csrfToken() },
          credentials: "same-origin",
        });
        const data = await response.json();
        if (data.ok) {
          updateBadge(data.count);
          showToast(data.message, "success");
          if (button && button.classList.contains("add-btn")) {
            button.classList.add("is-added");
            setTimeout(() => button.classList.remove("is-added"), 1400);
          }
        } else {
          showToast(data.message || "მოქმედება ვერ შესრულდა.", "error");
        }
      } catch (err) {
        form.submit();
      } finally {
        button && button.classList.remove("is-loading");
      }
    });
  });

  document.addEventListener("submit", (e) => {
    const form = e.target;
    const message = form.getAttribute && form.getAttribute("data-confirm");
    if (message && !window.confirm(message)) e.preventDefault();
  }, true);

  $$("[data-checkout-form]").forEach((form) => {
    form.addEventListener("submit", () => {
      const btn = $("[data-submit-once]", form);
      if (btn) { btn.disabled = true; btn.textContent = "მუშავდება..."; }
    });
  });

  $$("[data-demo-login]").forEach((card) => {
    card.addEventListener("click", () => {
      const form = card.closest("form");
      $("input[name=email]", form).value = card.dataset.email;
      $("input[name=password]", form).value = card.dataset.password;
      $$("[data-demo-login]", form).forEach((c) => c.classList.toggle("is-selected", c === card));
      $("button[type=submit]", form).focus();
    });
  });

  $$("[data-password-toggle]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = btn.parentElement.querySelector("input");
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.textContent = show ? "დამალვა" : "ჩვენება";
    });
  });
  $$("[data-password-meter]").forEach((input) => {
    const bar = $("[data-meter-bar]", input.closest(".field"));
    if (!bar) return;
    input.addEventListener("input", () => {
      const v = input.value;
      const score = [v.length >= 8, /[a-z]/i.test(v) && /\d/.test(v), /[A-Z]/.test(v), /[^A-Za-z0-9]/.test(v), v.length >= 12]
        .filter(Boolean).length;
      const colors = ["#b4372f", "#b4372f", "#a76a12", "#a76a12", "#2f6b4f", "#2f6b4f"];
      bar.style.width = `${Math.min(100, score * 20)}%`;
      bar.style.background = colors[score];
    });
  });

  const adminSide = $("[data-admin-side]");
  $$("[data-admin-toggle]").forEach((b) => b.addEventListener("click", () => adminSide && adminSide.classList.toggle("is-open")));
  $$("[data-check-all]").forEach((master) => {
    master.addEventListener("change", () => {
      $$('input[name="product_ids"]').forEach((cb) => { cb.checked = master.checked; });
    });
  });
  $$("[data-image-input]").forEach((input) => {
    const preview = $("[data-image-preview]");
    input.addEventListener("input", () => {
      if (!preview) return;
      preview.dataset.fallback = "";
      preview.src = input.value.trim() || PLACEHOLDER;
    });
  });

  const revealables = $$("[data-reveal]");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) { entry.target.classList.add("is-visible"); io.unobserve(entry.target); }
      });
    }, { rootMargin: "0px 0px -40px 0px", threshold: 0.08 });
    revealables.forEach((el, i) => { el.style.transitionDelay = `${(i % 4) * 70}ms`; io.observe(el); });
  } else {
    revealables.forEach((el) => el.classList.add("is-visible"));
  }
})();
