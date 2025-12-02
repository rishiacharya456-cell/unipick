// ✅ Helper to get CSRF Token (for Django)
function getCSRFToken() {
  const name = "csrftoken=";
  const decoded = decodeURIComponent(document.cookie);
  const cookies = decoded.split(";");
  for (let cookie of cookies) {
    cookie = cookie.trim();
    if (cookie.startsWith(name)) {
      return cookie.substring(name.length, cookie.length);
    }
  }
  return "";
}

// ✅ Open Product Modal and Load Details
function openProductModal(productId) {
  const modal = document.getElementById('product-modal');
  modal.style.display = 'flex';

  // Show loading placeholders
  document.getElementById('modal-product-name').textContent = "Loading...";
  document.getElementById('modal-product-price').textContent = "";
  document.getElementById('modal-product-description').textContent = "";
  document.getElementById('modal-product-images').innerHTML = "";
  document.getElementById('modal-review-list').innerHTML = "";

  // Fetch product details
  fetch(`/product-details/${productId}/`)
    .then(response => response.json())
    .then(data => {
      if (data.error) {
        alert('⚠️ Error loading product details.');
        closeProductModal();
        return;
      }

      // Fill modal with data
      document.getElementById('modal-product-name').textContent = data.name || 'Unnamed Product';
      document.getElementById('modal-product-price').textContent = data.price ? `₹${data.price}` : 'Price not available';
      document.getElementById('modal-product-description').textContent = data.description || 'No description available.';
      document.getElementById('modal-product-ratings').textContent = data.ratings ? `${data.ratings}★` : 'No rating';
      document.getElementById('modal-product-reviews-count').textContent = data.reviews_count ? `${data.reviews_count} Reviews` : 'No reviews yet';

      const stockElement = document.getElementById('modal-product-stock');
      const stock = data.stock;
      if (stock <= 0) {
        stockElement.textContent = 'Out of Stock';
        stockElement.style.color = 'red';
      } else if (stock > 0 && stock <= 5) {
        stockElement.textContent = `Only ${stock} left!`;
        stockElement.style.color = '#e67e22';
      } else {
        stockElement.textContent = `In Stock: ${stock}`;
        stockElement.style.color = 'green';
      }

      document.getElementById('modal-product-manufacturing-date').textContent = data.manufacturing_date || 'N/A';
      document.getElementById('modal-product-expiry-date').textContent = data.expiry_date || 'N/A';
      document.getElementById('modal-product-shipping-cost').textContent = data.shipping_cost ? `₹${data.shipping_cost}` : 'Free Shipping';
      document.getElementById('modal-product-delivery-time').textContent = data.delivery_time || 'Delivery info unavailable';
      document.getElementById('modal-return-policy-text').textContent = data.return_policy || 'No return policy available.';
      document.getElementById('modal-warranty-text').textContent = data.warranty || 'No warranty information.';

      const imagesContainer = document.getElementById('modal-product-images');
      imagesContainer.innerHTML = '';
      const allImages = [...(data.images || []), ...(data.additional_images || [])];
      if (allImages.length > 0) {
        allImages.forEach(url => {
          const img = document.createElement('img');
          img.src = url;
          img.alt = 'Product Image';
          img.classList.add('product-modal-image');
          imagesContainer.appendChild(img);
        });
      }

      const reviewList = document.getElementById('modal-review-list');
      reviewList.innerHTML = '';
      if (data.reviews && data.reviews.length > 0) {
        data.reviews.forEach(review => {
          const div = document.createElement('div');
          div.classList.add('review-item');
          div.innerHTML = `
            <p><strong>${review.user}</strong> (${review.rating}/5)</p>
            <p>${review.review_text}</p>
            <small>Reviewed on: ${review.created_at}</small>
          `;
          reviewList.appendChild(div);
        });
      } else {
        reviewList.innerHTML = '<p>No reviews yet.</p>';
      }

      document.getElementById('add-to-cart-btn').setAttribute('data-product-id', productId);
      document.getElementById('buy-now-btn').setAttribute('data-product-id', productId);
    })
    .catch(error => {
      console.error('Error fetching product details:', error);
      alert('❌ Could not load product details. Please try again.');
      closeProductModal();
    });
}

// ✅ Close Product Modal
function closeProductModal() {
  document.getElementById('product-modal').style.display = 'none';
}

// ✅ Add to Cart
function addToCart(button) {
  const productId = button.getAttribute('data-product-id');
  if (!productId) {
    alert('⚠️ Product ID not found.');
    return;
  }

  fetch(`/add-to-cart/${productId}/`, {
    method: 'GET',
    headers: { 'X-Requested-With': 'XMLHttpRequest' }
  })
    .then(response => response.json())
    .then(data => {
      if (data.status === 'success') {
        const cartCount = document.getElementById('cart-item-count');
        if (cartCount) cartCount.textContent = data.cart_count;
        alert('✅ Item added to cart!');
        closeProductModal();
      } else {
        alert('⚠️ Could not add item to cart.');
      }
    })
    .catch(error => {
      console.error('Error adding to cart:', error);
      alert('❌ Could not add item to cart. Try again.');
    });
}

// ✅ Buy Now — includes Suggested Product Popup
async function buyNow(button) {
  const productId = button.getAttribute("data-product-id");
  const popup = document.getElementById("suggestedPopup");
  const container = document.getElementById("suggestedProductsContainer");
  const continueBtn = document.getElementById("continueCheckout");
  const cancelBtn = document.getElementById("cancelPopup");

  // Clear any previous content
  container.innerHTML = "<p>Loading suggestions...</p>";

  try {
    const response = await fetch(`/api/suggested-products/${productId}/`);
    const data = await response.json();
    const suggested = data.products || [];

    if (suggested.length === 0) {
      window.location.href = `/checkout/buy-now/${productId}/`;
      return;
    }

    // Populate popup
    container.innerHTML = suggested.map(p => `
      <div class="suggested-item">
        <input type="checkbox" class="suggested-checkbox" value="${p.id}">
        <img src="${p.image}" alt="${p.name}">
        <div><strong>${p.name}</strong><br>₹${p.price}</div>
      </div>
    `).join("");

    popup.classList.remove("hidden");
    cancelBtn.onclick = () => popup.classList.add("hidden");

    continueBtn.onclick = () => {
      const selected = Array.from(document.querySelectorAll(".suggested-checkbox:checked"))
        .map(cb => cb.value);

      const suggestedParam = selected.join(",");
      popup.classList.add("hidden");

      if (suggestedParam.length > 0) {
        window.location.href = `/checkout/buy-now/${productId}/?suggested=${suggestedParam}`;
      } else {
        window.location.href = `/checkout/buy-now/${productId}/`;
      }
    };
  } catch (err) {
    console.error("Error fetching suggested products:", err);
    window.location.href = `/checkout/buy-now/${productId}/`;
  }
}

// ✅ Wishlist Logic
document.addEventListener("DOMContentLoaded", function() {
  document.querySelectorAll(".wishlist-btn").forEach(button => {
    button.addEventListener("click", function(e) {
      e.preventDefault();
      e.stopPropagation();

      const productId = this.dataset.productId;
      const icon = this.querySelector("i");

      fetch("/toggle-wishlist/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCSRFToken(),
        },
        body: JSON.stringify({ product_id: productId }),
      })
        .then(res => res.json())
        .then(data => {
          if (data.status === "added") {
            icon.classList.remove("fa-regular");
            icon.classList.add("fa-solid");
          } else if (data.status === "removed") {
            icon.classList.remove("fa-solid");
            icon.classList.add("fa-regular");
          } else {
            alert("⚠️ Error updating wishlist.");
          }
        })
        .catch(err => {
          console.error("Wishlist fetch error:", err);
          alert("❌ Could not update wishlist. Try again.");
        });
    });
  });
});

// ✅ Close Modal When Clicking Outside
window.onclick = function(event) {
  const modal = document.getElementById('product-modal');
  if (event.target === modal) {
    closeProductModal();
  }
};

// ✅ Initialize dropdowns (if using Select2)
$(document).ready(function() {
  $('select').select2();
});



document.addEventListener("DOMContentLoaded", function () {
    const input = document.getElementById("categorySearchInput");
    const categoryId = document.getElementById("categoryId")?.value;
    const resultsBox = document.getElementById("liveResults");

    if (!input || !categoryId || !resultsBox) {
        console.warn("❌ Live search elements missing in this template.");
        return;
    }

    let timer = null;

    input.addEventListener("keyup", function () {
        const q = this.value.trim();

        clearTimeout(timer);

        if (q.length < 2) {
            resultsBox.innerHTML = "";
            resultsBox.style.display = "none";
            return;
        }

        timer = setTimeout(() => {
            fetch(`/category-search/?q=${encodeURIComponent(q)}&category=${categoryId}`)
                .then(res => res.json())
                .then(data => {
                    resultsBox.style.display = "block";
                    resultsBox.innerHTML = "";

                    if (!data.length) {
                        resultsBox.innerHTML = `<p style="padding:10px;">No products found</p>`;
                        return;
                    }

                    data.forEach(p => {
                        resultsBox.innerHTML += `
                            <a class="result-item" href="/product/${p.id}/">
                                <img src="${p.image}" width="50" height="50">
                                <div>
                                    <h4>${p.name}</h4>
                                    <strong>₹${p.price}</strong>
                                </div>
                            </a>
                        `;
                    });
                })
                .catch(err => console.error("Live Search Error:", err));
        }, 300);
    });
});
