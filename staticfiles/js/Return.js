// Show the returns popup when the "Return & Exchange Policy" link is clicked
document.getElementById('returns-link').addEventListener('click', function(event) {
  event.preventDefault(); // Prevent default link behavior
  const popup = document.getElementById('returns-popup');
  popup.style.display = 'flex';  // Show the popup
});

// Hide the returns popup when the close button is clicked
document.getElementById('close-returns').addEventListener('click', function() {
  const popup = document.getElementById('returns-popup');
  popup.style.display = 'none';  // Hide the popup
});

// Switch between tabs
document.querySelectorAll('.tab-btn').forEach(button => {
  button.addEventListener('click', function() {
    // Deactivate all buttons
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    // Activate the clicked button
    button.classList.add('active');

    // Hide all tab sections
    document.querySelectorAll('.tab-section').forEach(section => section.classList.remove('active'));

    // Show the tab corresponding to the clicked button
    const tabId = button.getAttribute('data-tab');
    document.getElementById(`tab-${tabId}`).classList.add('active');
  });
});

// Close the popup if clicking outside of the popup content
window.addEventListener('click', function(e) {
  const popup = document.getElementById('returns-popup');
  if (e.target === popup) {
    popup.style.display = 'none';  // Hide the popup if clicking outside
  }
});
