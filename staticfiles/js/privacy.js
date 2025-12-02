// Show the privacy policy popup when the "Privacy Policy" link is clicked
document.getElementById('privacy-link').addEventListener('click', function(event) {
  event.preventDefault(); // Prevent default link behavior
  const popup = document.getElementById('privacy-popup');
  popup.style.display = 'flex';  // Show the popup
});

// Hide the privacy policy popup when the close button is clicked
document.getElementById('close-privacy').addEventListener('click', function() {
  const popup = document.getElementById('privacy-popup');
  popup.style.display = 'none';  // Hide the popup
});

// Close the popup if clicking outside of the popup content
window.addEventListener('click', function(e) {
  const popup = document.getElementById('privacy-popup');
  if (e.target === popup) {
    popup.style.display = 'none';  // Hide the popup if clicking outside
  }
});
