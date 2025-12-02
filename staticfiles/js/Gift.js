// Show the gift cards popup
document.getElementById("gift-cards-link").addEventListener("click", function(event) {
  event.preventDefault();  // Prevent the default anchor behavior
  document.getElementById("gift-cards-popup").style.display = "flex"; // Show the popup
});

// Close the gift cards popup
document.getElementById("close-popup").addEventListener("click", function() {
  document.getElementById("gift-cards-popup").style.display = "none"; // Hide the popup
});

// Close the popup if clicked outside the content area
document.getElementById("gift-cards-popup").addEventListener("click", function(event) {
  if (event.target === document.getElementById("gift-cards-popup")) {
    document.getElementById("gift-cards-popup").style.display = "none"; // Hide the popup if clicked outside
  }
});
