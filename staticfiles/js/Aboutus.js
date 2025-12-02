// About Us Modal
const aboutUsModal = document.getElementById("aboutUsModal");
const aboutUsLink = document.getElementById("about-us-link");
const aboutCloseBtn = aboutUsModal.querySelector(".close-btn");

// Open About Us modal
aboutUsLink.addEventListener("click", function(event) {
  event.preventDefault();
  aboutUsModal.style.display = "flex";
});

// Close About Us modal on close button click
aboutCloseBtn.addEventListener("click", function() {
  aboutUsModal.style.display = "none";
});

// Close About Us modal by clicking anywhere on modal background
aboutUsModal.addEventListener("click", function() {
  aboutUsModal.style.display = "none";
});

// Prevent clicks inside modal content from closing the modal
aboutUsModal.querySelector(".modal-content").addEventListener("click", function(event) {
  event.stopPropagation();
});


// Join Us Modal
const joinUsModal = document.getElementById("join-us-modal");
const joinUsLink = document.getElementById("join-us-link");
const joinCloseBtn = document.getElementById("close-join-us");

// Open Join Us modal
joinUsLink.addEventListener("click", function(event) {
  event.preventDefault();
  joinUsModal.style.display = "flex";
});

// Close Join Us modal on close button click
joinCloseBtn.addEventListener("click", function() {
  joinUsModal.style.display = "none";
});

// Close Join Us modal by clicking anywhere on modal background
joinUsModal.addEventListener("click", function() {
  joinUsModal.style.display = "none";
});

// Prevent clicks inside modal content from closing the modal
joinUsModal.querySelector(".modal-content").addEventListener("click", function(event) {
  event.stopPropagation();
});
