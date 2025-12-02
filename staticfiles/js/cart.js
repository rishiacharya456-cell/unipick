document.addEventListener("DOMContentLoaded", function () {
  console.log("✅ Cart JS Loaded");

  // ---------------------------
  // ✅ Quantity Handlers
  // ---------------------------
  window.increaseQty = function (button) {
    const cartItem = button.closest(".cart-item");
    const productId = cartItem.dataset.productId;
    const input = cartItem.querySelector("input[type='number']");
    const newQty = parseInt(input.value) + 1;
    input.value = newQty;
    updateCart(productId, newQty, cartItem);
  };

  window.decreaseQty = function (button) {
    const cartItem = button.closest(".cart-item");
    const productId = cartItem.dataset.productId;
    const input = cartItem.querySelector("input[type='number']");
    const currentQty = parseInt(input.value);
    if (currentQty > 1) {
      const newQty = currentQty - 1;
      input.value = newQty;
      updateCart(productId, newQty, cartItem);
    }
  };

  // ---------------------------
  // ✅ Update Cart on Server
  // ---------------------------
  function updateCart(productId, quantity, cartItemElement) {
    fetch("/shop/update_cart/", {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCookie("csrftoken"),
      },
      body: JSON.stringify({ product_id: productId, quantity: quantity }),
    })
      .then((res) => res.json())
      .then((data) => {
        if (!data.success) {
          console.error("❌ Update failed:", data.message);
          return;
        }
        const itemTotal = cartItemElement.querySelector(".item-total");
        if (itemTotal) {
          itemTotal.textContent = `Total: ₹${data.updated_item_total.toFixed(2)}`;
        }
        updateSummary();
      })
      .catch((err) => console.error("❌ Error updating cart:", err));
  }

  // ---------------------------
  // ✅ Price Summary Update
  // ---------------------------
  const subtotalEl = document.getElementById("subtotal");
  const deliveryEl = document.getElementById("delivery-fee");
  const grandTotalEl = document.getElementById("grand-total");

  const defaultSubtotal = parseFloat(subtotalEl?.textContent || "0");
  const defaultDelivery = parseFloat(deliveryEl?.textContent || "0");
  const defaultGrand = parseFloat(grandTotalEl?.textContent || "0");

  function updateSummary() {
    const selectedItems = document.querySelectorAll(".select-item:checked");
    if (selectedItems.length === 0) {
      subtotalEl.textContent = defaultSubtotal.toFixed(2);
      deliveryEl.textContent = defaultDelivery.toFixed(2);
      grandTotalEl.textContent = defaultGrand.toFixed(2);
      return;
    }

    let subtotal = 0;
    selectedItems.forEach((checkbox) => {
      const item = checkbox.closest(".cart-item");
      const price = parseFloat(item.dataset.price);
      const qty = parseInt(item.querySelector("input[type='number']").value);
      subtotal += price * qty;
    });

    const firstItem = selectedItems[0].closest(".cart-item");
    const delivery = parseFloat(firstItem.dataset.delivery);
    const grandTotal = subtotal + delivery;

    subtotalEl.textContent = subtotal.toFixed(2);
    deliveryEl.textContent = delivery.toFixed(2);
    grandTotalEl.textContent = grandTotal.toFixed(2);
  }

  document.querySelectorAll(".select-item").forEach((checkbox) => {
    checkbox.addEventListener("change", updateSummary);
  });

  // ---------------------------
  // ✅ CSRF / Cookie helper
  // ---------------------------
  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
      const cookies = document.cookie.split(";");
      for (let cookie of cookies) {
        const c = cookie.trim();
        if (c.startsWith(name + "=")) {
          cookieValue = decodeURIComponent(c.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  console.log("🟢 Cart Ready");
});

// ---------------------------
// CSRF helper (global duplicate safe)
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== "") {
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === name + "=") {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

// ===============================
// ✅ Suggested Products Modal Logic
// ===============================
document.addEventListener("DOMContentLoaded", () => {
  const proceedBtn = document.getElementById("proceedCheckout");
  const modal = document.getElementById("suggestedModal");
  const suggestedList = document.getElementById("suggestedList");
  const closeBtn = document.getElementById("closeSuggested");
  const skipBtn = document.getElementById("skipSuggested");
  const addSelectedBtn = document.getElementById("addSelected");

  if (!proceedBtn || !modal) return;

  proceedBtn.addEventListener("click", async (event) => {
    event.preventDefault();

    const cartItems = document.querySelectorAll(".cart-item");
    if (!cartItems.length) return alert("No items in cart!");

    try {
      // fetch combined suggestions for all cart items
      console.log("🔍 Fetching suggestions: /api/suggested-products/");
      const res = await fetch("/api/suggested-products/", { credentials: "same-origin" });
      if (!res.ok) {
        console.warn("Suggestions fetch failed:", res.status, res.statusText);
        suggestedList.innerHTML = "<p>Error loading suggestions.</p>";
        modal.style.display = "flex";
        return;
      }
      const data = await res.json();
      suggestedList.innerHTML = "";

      if (data.products?.length) {
        data.products.forEach((p) => {
          const inputId = `suggest-${p.id}`;
          const item = document.createElement("div");
          item.classList.add("suggested-product");
          item.innerHTML = `
            <div class="suggestion-card">
              <input id="${inputId}" type="checkbox" class="suggest-checkbox" data-id="${p.id}">
              <label for="${inputId}">
                <img src="${p.image}" alt="${p.name}" class="suggested-img">
                <div class="suggested-details">
                  <h4>${p.name}</h4>
                  <p>₹${p.price}</p>
                </div>
              </label>
            </div>`;
          suggestedList.appendChild(item);
        });
      } else {
        suggestedList.innerHTML = "<p>No suggestions available.</p>";
      }

      modal.style.display = "flex";
      document.body.style.overflow = "hidden";
    } catch (error) {
      console.error("Error loading suggestions:", error);
      suggestedList.innerHTML = "<p>Error loading suggestions.</p>";
      modal.style.display = "flex";
    }
  });

  function closeModal() {
    modal.style.display = "none";
    document.body.style.overflow = "";
  }

  closeBtn?.addEventListener("click", closeModal);
  skipBtn?.addEventListener("click", () => {
    closeModal();
    window.location.href = "/checkout/";
  });

  // -------- Robust add-selected handler ----------
  addSelectedBtn?.addEventListener("click", async () => {
    const selected = Array.from(document.querySelectorAll(".suggest-checkbox:checked")).map((el) => el.dataset.id);

    if (!selected.length) {
      closeModal();
      window.location.href = "/checkout/";
      return;
    }

    addSelectedBtn.disabled = true;
    const originalText = addSelectedBtn.textContent;
    addSelectedBtn.textContent = "Adding...";

    const failures = []; // collect failures for reporting

    try {
      // POST each id individually (server-compatible, robust)
      for (const id of selected) {
        try {
          console.log(`➡️ Adding suggested product id=${id} via /api/add-to-cart/`);
          const resp = await fetch("/api/add-to-cart/", {
            method: "POST",
            credentials: "same-origin",
            headers: {
              "Content-Type": "application/x-www-form-urlencoded",
              "X-CSRFToken": getCookie("csrftoken"),
              "Accept": "application/json, text/plain, */*",
            },
            body: new URLSearchParams({ product_id: id }).toString(),
          });

          // Detect common issues
          if (resp.status === 302 || resp.status === 301) {
            // likely redirect to login
            console.error(`❌ id=${id} returned redirect ${resp.status} (likely login)`);
            const text = await resp.text();
            console.warn("Preview of redirect response:", text.slice(0, 300));
            failures.push({ id, reason: `redirect(${resp.status})` });
            continue;
          }

          if (resp.status === 401 || resp.status === 403) {
            console.error(`❌ id=${id} unauthorized (${resp.status})`);
            failures.push({ id, reason: `unauthorized(${resp.status})` });
            continue;
          }

          if (!resp.ok) {
            console.error(`❌ id=${id} server error (${resp.status})`);
            let bodyPreview = "";
            try { bodyPreview = await resp.text(); } catch (e) { /* ignore */ }
            console.warn("Preview:", bodyPreview.slice(0, 300));
            failures.push({ id, reason: `http(${resp.status})` });
            continue;
          }

          // Try parse JSON (if provided)
          const ct = resp.headers.get("content-type") || "";
          if (ct.includes("application/json")) {
            const json = await resp.json();
            if (json && (json.success === true || json.product)) {
              console.log(`✅ id=${id} added ->`, json);
            } else {
              console.warn(`⚠️ id=${id} returned JSON but not success:`, json);
              failures.push({ id, reason: `json_failure`, raw: json });
            }
          } else {
            // Non-JSON success (some backends return HTML). We'll assume success if status OK.
            console.log(`ℹ️ id=${id} added (non-JSON response, status ${resp.status}).`);
          }
        } catch (innerErr) {
          console.error(`❌ Error posting id ${id}:`, innerErr);
          failures.push({ id, reason: `exception`, error: String(innerErr) });
        }
      } // end per-id loop

      // Allow DB/session to persist
      await new Promise((r) => setTimeout(r, 900));

      // Optional: verify by calling /api/cart-status/ (if you have it)
      try {
        console.log("🔍 Checking /api/cart-status/ for verification");
        const check = await fetch("/api/cart-status/", { credentials: "same-origin", headers: { Accept: "application/json" } });
        if (check.ok) {
          const checkJson = await check.json();
          console.log("Cart status after adds:", checkJson);
        } else {
          console.warn("/api/cart-status/ returned", check.status);
        }
      } catch (checkErr) {
        console.warn("cart-status check failed:", checkErr);
      }

      if (failures.length) {
        console.error("Some adds failed:", failures);
        const ids = failures.map(f => f.id).join(", ");
        alert(`Some items could not be added (ids: ${ids}). See console for details.`);
        // do NOT redirect — let user decide
        addSelectedBtn.disabled = false;
        addSelectedBtn.textContent = originalText;
        return;
      }

      // Success -> close and go to checkout
      closeModal();
      window.location.href = "/checkout/";
    } catch (e) {
      console.error("Unexpected error while adding selected products:", e);
      alert("Something went wrong while adding products. See console for details.");
      addSelectedBtn.disabled = false;
      addSelectedBtn.textContent = originalText;
    }
  });
});
