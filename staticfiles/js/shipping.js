// Show the shipping popup when the Shipping Policy link is clicked
document.getElementById('shipping-link').addEventListener('click', function(event) {
  event.preventDefault(); // Prevent the default link action
  const popup = document.getElementById('shipping-popup');
  popup.style.display = 'flex';  // Show the popup
});

// Hide the shipping popup when the close button is clicked
document.getElementById('close-shipping').addEventListener('click', function() {
  const popup = document.getElementById('shipping-popup');
  popup.style.display = 'none';  // Hide the popup
});

// Close the popup if the user clicks anywhere outside the popup content
window.addEventListener('click', function(e) {
  const popup = document.getElementById('shipping-popup');
  if (e.target === popup) {
    popup.style.display = 'none';  // Hide the popup if clicking outside
  }
});
