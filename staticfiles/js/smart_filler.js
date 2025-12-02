window.addEventListener("load", async () => {
  const fillers = [
    { type: "ad", text: "💎 Grab Exclusive Offer — Shop with UniPick!" },
    { type: "ad", text: "💰 Salary Credited? Explore UniPick Luxury" },
    { type: "ad", text: "🛍️ Discover Must-Have Essentials" },
    { type: "ad", text: "✨ You May Also Like This" },
    { type: "ad", text: "🔥 Trending Products This Week" },
  ];

  // Fetch products once and reuse them
  let products = [];
  try {
    const res = await fetch("/api/suggested-products/");
    const data = await res.json();
    products = data.products || [];
  } catch (err) {
    console.warn("⚠️ Could not load suggested products:", err);
  }

  // Select target sections to fill
  const sections = document.querySelectorAll(
    "section, .product-list, .content-block, .category-circles, .scrollable-banner"
  );

  let lastBottom = 0;
  const fillersInserted = [];

  sections.forEach((section) => {
    const rect = section.getBoundingClientRect();
    const gap = rect.top - lastBottom;

    if (gap > 50) {
      const container = document.createElement("div");
      container.className = "smart-filler-container";
      section.parentNode.insertBefore(container, section);
      fillersInserted.push(container);
    }
    lastBottom = rect.bottom;
  });

  // Function to populate filler content
  const fillContent = (container) => {
    container.innerHTML = ""; // clear previous content
    const count = Math.floor(Math.random() * 3) + 3;
    const combined = [...fillers, ...products];
    const shuffled = combined.sort(() => 0.5 - Math.random()).slice(0, count);

    shuffled.forEach((item) => {
      const div = document.createElement("div");
      div.className = "smart-filler-item";
      if (item.type === "ad") {
        div.classList.add("ad");
        div.innerHTML = `<p>${item.text}</p>`;
      } else {
        div.classList.add("product");
        div.innerHTML = `
          <a href="/product/${item.id}/">
            <img src="${item.image}" alt="${item.name}">
            <p>${item.name}</p>
            <p class="price">₹${item.price}</p>
          </a>
        `;
      }
      container.appendChild(div);
    });
  };

  // Initial fill
  fillersInserted.forEach((f) => fillContent(f));

  // 🔄 Auto refresh every 10 seconds with animation
  setInterval(() => {
    fillersInserted.forEach((container) => {
      container.classList.add("fade-out");
      setTimeout(() => {
        fillContent(container);
        container.classList.remove("fade-out");
        container.classList.add("fade-in");
        setTimeout(() => container.classList.remove("fade-in"), 800);
      }, 800);
    });
  }, 10000);
});
