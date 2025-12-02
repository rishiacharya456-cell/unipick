// Show the login modal
function openLoginModal() {
  document.getElementById("modal-bg").style.display = "block";
  document.getElementById("login-box-modal").style.display = "block";
}

// Close the login modal
function closeLoginModal() {
  document.getElementById("modal-bg").style.display = "none";
  document.getElementById("login-box-modal").style.display = "none";
}

// Show the category popup
function openCategoryPopup(categoryName) {
  document.getElementById("category-modal-bg").style.display = "block";
  document.getElementById("category-modal").style.display = "block";
  document.getElementById("category-content").innerHTML = `
    <h3>${categoryName}</h3>
    <p>Products for ${categoryName} will appear here...</p>
  `;
}

// Close the category popup
function closeCategoryPopup() {
  document.getElementById("category-modal-bg").style.display = "none";
  document.getElementById("category-modal").style.display = "none";
}
const products = [
  { name: "Aloe Vera Gel", price: 199, image: "product1.jpg" },
  { name: "Face Wash", price: 149, image: "product2.jpg" },
  { name: "Moisturizer", price: 299, image: "product3.jpg" },
  { name: "Sunscreen", price: 249, image: "product4.jpg" },
  { name: "Night Cream", price: 399, image: "product5.jpg" },
];

function displayProducts(list) {
  const container = document.getElementById("product-grid");
  container.innerHTML = "";
  list.forEach(p => {
    container.innerHTML += `
      <div class="product-card">
        <img src="${p.image}" alt="${p.name}">
        <h4>${p.name}</h4>
        <p>₹${p.price}</p>
      </div>`;
  });
}

function applyFilters() {
  const nameFilter = document.getElementById("filter-name").value.toLowerCase();
  const min = parseInt(document.getElementById("min-price").value) || 0;
  const max = parseInt(document.getElementById("max-price").value) || Infinity;

  const filtered = products.filter(p =>
    p.name.toLowerCase().includes(nameFilter) &&
    p.price >= min && p.price <= max
  );

  displayProducts(filtered);
}

function applySort() {
  const sortType = document.getElementById("sort-select").value;
  let sorted = [...products];

  if (sortType === "alphabetical") {
    sorted.sort((a, b) => a.name.localeCompare(b.name));
  } else if (sortType === "low-high") {
    sorted.sort((a, b) => a.price - b.price);
  } else if (sortType === "high-low") {
    sorted.sort((a, b) => b.price - a.price);
  }

  displayProducts(sorted);
}

window.onload = () => {
  displayProducts(products);
};

