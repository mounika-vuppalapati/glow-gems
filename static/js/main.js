/* ==========================================================================
   GLOW GEMS — Interactive Frontend Logic
   Handles Cart, Wishlist, Coupons, Mobile Menu, Toasts, Modals & Admin Tabs
   ========================================================================== */

(function () {
  "use strict";

  // Toast Notifications
  function showToast(message, type = "info") {
    let stack = document.getElementById("toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.id = "toast-stack";
      stack.className = "toast-stack";
      document.body.appendChild(stack);
    }
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    stack.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateY(10px)";
      toast.style.transition = "all 0.25s ease";
      setTimeout(() => toast.remove(), 260);
    }, 3400);
  }
  window.showToast = showToast;

  // Update header badge counts
  function updateBadge(id, count) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = count;
    el.classList.toggle("hidden", Number(count) <= 0);
  }

  // Generic JSON POST helper
  async function postJSON(url, payload) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    let data = {};
    try {
      data = await res.json();
    } catch (_) {
      data = { ok: false, error: "Unexpected response from server." };
    }
    if (res.status === 401 && data.login_url) {
      showToast("Please sign in to save items and shop.", "info");
      setTimeout(() => {
        window.location.href = data.login_url;
      }, 800);
      return { handled: true, ok: false };
    }
    return { status: res.status, ...data };
  }

  // Sticky Header Shadow
  const header = document.querySelector(".site-header");
  if (header) {
    window.addEventListener(
      "scroll",
      () => header.classList.toggle("scrolled", window.scrollY > 20),
      { passive: true }
    );
  }

  // Mobile Menu Drawer
  const menuBtn = document.getElementById("mobile-menu-btn");
  const drawer = document.getElementById("mobile-drawer");
  if (menuBtn && drawer) {
    menuBtn.addEventListener("click", () => {
      drawer.classList.toggle("open");
    });
  }

  // Scroll Reveal Animations
  const reveals = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && reveals.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("in-view");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08 }
    );
    reveals.forEach((el) => observer.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("in-view"));
  }

  // Copy Coupon Helper
  document.addEventListener("click", (e) => {
    const copyBtn = e.target.closest("[data-copy-code]");
    if (copyBtn) {
      const code = copyBtn.getAttribute("data-copy-code");
      if (navigator.clipboard && code) {
        navigator.clipboard.writeText(code).then(() => {
          showToast(`Coupon ${code} copied to clipboard!`, "success");
        });
      }
    }
  });

  // Add to Cart buttons
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-add-to-cart]");
    if (!btn) return;
    e.preventDefault();
    const productId = btn.getAttribute("data-add-to-cart");
    const qtyInputId = btn.getAttribute("data-qty-input");
    const qty = qtyInputId ? Number(document.getElementById(qtyInputId)?.value || 1) : 1;

    btn.disabled = true;
    const orig = btn.innerHTML;
    btn.innerHTML = "Adding…";
    const data = await postJSON("/api/cart/add", { product_id: productId, quantity: qty });
    btn.disabled = false;
    btn.innerHTML = orig;
    if (data.handled) return;
    if (data.ok) {
      updateBadge("nav-cart-badge", data.cart_count);
      showToast(data.message || "Added to cart!", "success");
    } else {
      showToast(data.error || "Unable to add item.", "error");
    }
  });

  // Wishlist Toggle buttons
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-wishlist-toggle]");
    if (!btn) return;
    e.preventDefault();
    const productId = btn.getAttribute("data-wishlist-toggle");
    const data = await postJSON("/api/wishlist/toggle", { product_id: productId });
    if (data.handled) return;
    if (data.ok) {
      document.querySelectorAll(`[data-wishlist-toggle="${productId}"]`).forEach((b) => {
        b.classList.toggle("active", data.wishlisted);
        b.setAttribute("aria-pressed", String(data.wishlisted));
      });
      updateBadge("nav-wish-badge", data.wishlist_count);
      showToast(data.message, data.wishlisted ? "success" : "info");
    } else {
      showToast(data.error || "Unable to update wishlist.", "error");
    }
  });

  // Wishlist Remove button (on /wishlist page)
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-wishlist-remove]");
    if (!btn) return;
    const productId = btn.getAttribute("data-wishlist-remove");
    const data = await postJSON("/api/wishlist/remove", { product_id: productId });
    if (data.ok) {
      const card = document.getElementById(`wish-card-${productId}`);
      if (card) card.remove();
      updateBadge("nav-wish-badge", data.wishlist_count);
      showToast(data.message, "info");
      if (data.wishlist_count === 0) window.location.reload();
    } else {
      showToast(data.error || "Could not remove item.", "error");
    }
  });

  // Wishlist Move to Cart button
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-move-to-cart]");
    if (!btn) return;
    const productId = btn.getAttribute("data-move-to-cart");
    const data = await postJSON("/api/wishlist/move-to-cart", { product_id: productId });
    if (data.ok) {
      const card = document.getElementById(`wish-card-${productId}`);
      if (card) card.remove();
      updateBadge("nav-cart-badge", data.cart_count);
      updateBadge("nav-wish-badge", data.wishlist_count);
      showToast(data.message, "success");
      if (data.wishlist_count === 0) window.location.reload();
    } else {
      showToast(data.error || "Could not move item to cart.", "error");
    }
  });

  // Product Detail Quantity Stepper
  const pdMinus = document.getElementById("pd-qty-minus");
  const pdPlus = document.getElementById("pd-qty-plus");
  const pdInput = document.getElementById("pd-qty-input");
  if (pdMinus && pdPlus && pdInput) {
    const maxStock = Number(pdInput.getAttribute("max") || 10);
    pdMinus.addEventListener("click", () => {
      pdInput.value = Math.max(1, Number(pdInput.value || 1) - 1);
    });
    pdPlus.addEventListener("click", () => {
      pdInput.value = Math.min(maxStock, Number(pdInput.value || 1) + 1);
    });
  }

  // Cart Page Quantity & Remove
  function updateCartSummaryDOM(data) {
    if (typeof data.cart_count !== "undefined") updateBadge("nav-cart-badge", data.cart_count);
    const sub = document.getElementById("cart-subtotal");
    const discRow = document.getElementById("cart-discount-row");
    const disc = document.getElementById("cart-discount");
    const ship = document.getElementById("cart-shipping");
    const total = document.getElementById("cart-grand-total");

    if (sub && data.subtotal_formatted) sub.textContent = data.subtotal_formatted;
    if (ship && data.shipping_formatted) ship.textContent = data.shipping_formatted;
    if (total && data.grand_total_formatted) total.textContent = data.grand_total_formatted;
    if (disc && data.discount_formatted) disc.textContent = "-" + data.discount_formatted;
    if (discRow && typeof data.discount_percent !== "undefined") {
      discRow.style.display = data.discount_percent > 0 ? "flex" : "none";
    }
  }

  document.addEventListener("click", async (e) => {
    const dec = e.target.closest("[data-cart-dec]");
    const inc = e.target.closest("[data-cart-inc]");
    const rem = e.target.closest("[data-cart-remove]");

    if (dec || inc) {
      const btn = dec || inc;
      const productId = btn.getAttribute(dec ? "data-cart-dec" : "data-cart-inc");
      const qtyEl = document.getElementById(`qty-${productId}`);
      if (!qtyEl) return;
      const current = Number(qtyEl.textContent || 1);
      const next = dec ? current - 1 : current + 1;
      if (next <= 0) {
        const res = await postJSON("/api/cart/remove", { product_id: productId });
        if (res.ok) {
          document.getElementById(`cart-row-${productId}`)?.remove();
          updateCartSummaryDOM(res);
          showToast("Removed from cart.", "info");
          if (res.cart_count === 0) window.location.reload();
        }
        return;
      }
      const res = await postJSON("/api/cart/update", { product_id: productId, quantity: next });
      if (res.ok) {
        qtyEl.textContent = next;
        const line = document.getElementById(`line-${productId}`);
        if (line) line.textContent = res.line_total_formatted;
        updateCartSummaryDOM(res);
      } else {
        showToast(res.error || "Unable to update quantity.", "error");
      }
    }

    if (rem) {
      const productId = rem.getAttribute("data-cart-remove");
      const res = await postJSON("/api/cart/remove", { product_id: productId });
      if (res.ok) {
        document.getElementById(`cart-row-${productId}`)?.remove();
        updateCartSummaryDOM(res);
        showToast("Removed from cart.", "info");
        if (res.cart_count === 0) window.location.reload();
      }
    }
  });

  // Coupon Apply & Remove (Cart page)
  const applyCouponBtn = document.getElementById("apply-coupon-btn");
  const couponInput = document.getElementById("coupon-code-input");
  if (applyCouponBtn && couponInput) {
    applyCouponBtn.addEventListener("click", async () => {
      const code = couponInput.value.trim().toUpperCase();
      if (!code) {
        showToast("Enter your coupon code first.", "error");
        return;
      }
      const res = await postJSON("/api/cart/apply-coupon", { coupon_code: code });
      if (res.ok) {
        showToast(res.message, "success");
        setTimeout(() => window.location.reload(), 550);
      } else {
        showToast(res.error || "Invalid coupon code.", "error");
      }
    });
  }
  const removeCouponBtn = document.getElementById("remove-coupon-btn");
  if (removeCouponBtn) {
    removeCouponBtn.addEventListener("click", async () => {
      const res = await postJSON("/api/cart/remove-coupon", {});
      if (res.ok) {
        showToast("Coupon removed.", "info");
        setTimeout(() => window.location.reload(), 350);
      }
    });
  }

  // Admin Dashboard Tabs
  const tabBtns = document.querySelectorAll("[data-tab-target]");
  if (tabBtns.length) {
    tabBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-tab-target");
        tabBtns.forEach((b) => b.classList.toggle("active", b === btn));
        document.querySelectorAll(".tab-panel").forEach((p) => {
          p.classList.toggle("active", p.id === `tab-${target}`);
        });
      });
    });
  }

  // Admin Modals
  window.openModal = function (id) {
    document.getElementById(id)?.classList.add("open");
  };
  window.closeModal = function (id) {
    document.getElementById(id)?.classList.remove("open");
  };
  document.addEventListener("click", (e) => {
    if (e.target.classList.contains("modal-backdrop")) {
      e.target.classList.remove("open");
    }
  });

  // Populate Admin Edit Product Modal
  window.openEditProductModal = function (product) {
    const form = document.getElementById("edit-product-form");
    if (!form) return;
    form.action = `/admin/products/${product.product_id}/edit`;
    document.getElementById("edit-name").value = product.name || "";
    document.getElementById("edit-category").value = product.category || "Temple Jewellery";
    document.getElementById("edit-price").value = product.price || 0;
    document.getElementById("edit-stock").value = product.stock || 0;
    document.getElementById("edit-weight").value = product.weight_grams || 0;
    document.getElementById("edit-purity").value = product.purity || "22K BIS Hallmarked (916)";
    document.getElementById("edit-finish").value = product.finish || "Antique Temple Gold";
    document.getElementById("edit-description").value = product.description || "";
    document.getElementById("edit-image-choice").value = product.image || "temple_haram.jpg";
    document.getElementById("edit-featured").checked = Boolean(product.is_featured);
    document.getElementById("edit-new").checked = Boolean(product.is_new_arrival);
    document.getElementById("edit-best").checked = Boolean(product.is_best_seller);
    document.getElementById("edit-visible").checked = Boolean(product.is_visible);
    window.openModal("edit-product-modal");
  };

  // Dismiss Flash Banners
  document.addEventListener("click", (e) => {
    if (e.target.closest(".flash-close")) {
      e.target.closest(".flash-banner")?.remove();
    }
  });

  // Client-side Contact Form Validation polish
  const contactForm = document.getElementById("contact-form");
  if (contactForm) {
    contactForm.addEventListener("submit", (e) => {
      const name = contactForm.querySelector("[name=name]")?.value.trim() || "";
      const email = contactForm.querySelector("[name=email]")?.value.trim() || "";
      const msg = contactForm.querySelector("[name=message]")?.value.trim() || "";
      if (name.length < 2 || !email.includes("@") || msg.length < 10) {
        e.preventDefault();
        showToast("Please complete your name, a valid email, and a message (10+ chars).", "error");
      }
    });
  }
})();
