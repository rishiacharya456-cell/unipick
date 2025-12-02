document.addEventListener("DOMContentLoaded", () => {
  const messages = [
    "Pan India Free Shipping!",
    "Get 10% Off on First Purchase!",
    "Buy 1 Get 1 on Select Items!",
    "Free Gift on Orders Above ₹1999!"
  ];

  let currentIndex = 0;
  const rotatingText = document.getElementById("rotating-text");

  if (rotatingText) {
    setInterval(() => {
      currentIndex = (currentIndex + 1) % messages.length;
      rotatingText.textContent = messages[currentIndex];
    }, 3000); // Change every 3 seconds
  }
});


function closeAllModals() {
  document.getElementById("modal-bg").style.display = "none";
  document.getElementById("login-modal").style.display = "none";
  document.getElementById("signup-modal").style.display = "none";
  document.getElementById("forgot-password-modal").style.display = "none";
}

function openLoginModal() {
  closeAllModals();
  document.getElementById("modal-bg").style.display = "block";
  document.getElementById("login-modal").style.display = "block";
}

function openSignUpModal() {
  closeAllModals();
  document.getElementById("modal-bg").style.display = "block";
  document.getElementById("signup-modal").style.display = "block";
}

function openForgotPasswordModal() {
  closeAllModals();
  document.getElementById("modal-bg").style.display = "block";
  document.getElementById("forgot-password-modal").style.display = "block";
}

function togglePassword(id) {
  const input = document.getElementById(id);
  input.type = input.type === "password" ? "text" : "password";
}

function getLocation() {
  if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition((position) => {
      const lat = position.coords.latitude;
      const lon = position.coords.longitude;
      document.getElementById("address").value = `Lat: ${lat}, Lon: ${lon}`;
    });
  } else {
    alert("Location not supported");
  }
}


function openCategoryPopup(categoryName) {
  // Example popup logic
  alert("You clicked: " + categoryName);
  
  // You can replace the alert with modal logic here
  // Example:
  // document.getElementById("popupModal").style.display = "block";
  // document.getElementById("popupTitle").innerText = categoryName;
}


// Close the category popup
function closeCategoryPopup() {
  document.getElementById("category-modal-bg").style.display = "none";
  document.getElementById("category-modal").style.display = "none";
}
// Sample cart data
const cartItems = [
  { name: 'Silver Grace Ring', price: 1499 },
  { name: 'Elegant Earrings', price: 799 }
];

function loadCartSummary() {
  const cartSummary = document.getElementById('cartSummary');
  const subtotal = document.getElementById('subtotal');
  const total = document.getElementById('total');

  cartSummary.innerHTML = '';

  let sum = 0;
  cartItems.forEach(item => {
    const div = document.createElement('div');
    div.textContent = `${item.name} - ₹${item.price}`;
    cartSummary.appendChild(div);
    sum += item.price;
  });

  subtotal.textContent = sum;
  total.textContent = sum;
}

function getLocation() {
  if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(position => {
      const { latitude, longitude } = position.coords;
      document.getElementById('shippingAddress').value = `Lat: ${latitude}, Lng: ${longitude}`;
    });
  } else {
    alert("Geolocation is not supported by this browser.");
  }
}

function applyDiscount() {
  alert("Discount applied!");
}

function applyGiftCard() {
  alert("Gift card applied!");
}

function placeOrder() {
  alert("Order placed successfully!");
}

window.onload = loadCartSummary;
document.addEventListener("DOMContentLoaded", () => {
  const useLocation = document.getElementById("use-location");

  useLocation?.addEventListener("change", () => {
    if (useLocation.checked && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const { latitude, longitude } = position.coords;
          const addressBox = document.querySelector("textarea");
          addressBox.value = `Latitude: ${latitude}, Longitude: ${longitude}\n(Approximate Address)`;
        },
        () => {
          alert("Unable to retrieve your location.");
        }
      );
    }
  });
});

function removeFromWishlist(button) {
  const item = button.closest('.wishlist-item');
  item.remove();

  const itemsLeft = document.querySelectorAll('.wishlist-item').length;
  if (itemsLeft === 0) {
    document.getElementById('wishlist-items').style.display = 'none';
    document.getElementById('empty-wishlist').style.display = 'block';
  }
}


