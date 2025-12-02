document.addEventListener("DOMContentLoaded", () => {
  const sheet = document.querySelector(".join-us-content");
  const closeBtn = document.getElementById("close-join-us");

  // Close the popup
  const closeSheet = () => {
    sheet.style.display = "none";
  };

  closeBtn.addEventListener("click", closeSheet);
});
