// Get modal elements
const aboutUsModal = document.getElementById("aboutUsModal");

// Get the About Us link and close button
const aboutUsLink = document.getElementById("about-us-link");
const closeBtn = document.querySelector(".close-btn");

// Open modal when About Us link is clicked
aboutUsLink.addEventListener("click", function(event) {
  event.preventDefault(); // Prevent default link behavior (which would scroll the page)
  aboutUsModal.style.display = "flex"; // Show About Us modal
});

// Close modal when close button is clicked
closeBtn.addEventListener("click", function() {
  aboutUsModal.style.display = "none"; // Hide About Us modal
});

// Close modal if clicked outside the modal content
window.addEventListener("click", function(event) {
  if (event.target === aboutUsModal) {
    aboutUsModal.style.display = "none"; // Hide About Us modal
  }
});

  // Function to handle the scroll banner
  function scrollBanner(direction) {
    const container = document.getElementById("valentineBanner");
    const scrollAmount = window.innerWidth;
    container.scrollBy({
      left: direction * scrollAmount,
      behavior: 'smooth'
    });
  }

  // Auto-scroll every 5 seconds
  setInterval(() => {
    scrollBanner(1); // Scroll right
  }, 5000);

  // Show details of the cake product
  function showDetails(title, price, image) {
    document.getElementById("cake-title").innerText = title;
    document.getElementById("cake-price").innerText = price;
    document.getElementById("main-image").src = image;

    document.querySelector(".thumbs img").src = image;
    document.getElementById("product-details").classList.remove("hidden");
    document.querySelector(".gift-themes").style.display = "none"; // hides main section
  }

  // Hide product details
  function hideDetails() {
    document.getElementById("product-details").classList.add("hidden");
    document.querySelector(".gift-themes").style.display = "block";
  }

  // Set the main image based on thumbnail click
  function setMainImage(src) {
    document.getElementById("main-image").src = src;
  }

  // Fan Modal handling
  const fanModal = document.getElementById('fan-modal');
  const fanHero = document.getElementById('fan-hero');
  const fanProducts = document.getElementById('fan-products');

  const fanItems = {
    Football: {
      hero: 'https://i.imgur.com/DCOC9t2.jpg',
      products: [
        { name: 'Club Jersey', img: 'https://i.imgur.com/dz6FH7O.jpg', price: '₹999' },
        { name: 'Team Scarf', img: 'https://i.imgur.com/YpUXP0J.jpg', price: '₹499' },
        { name: 'Football Mug', img: 'https://i.imgur.com/gZzBR8C.jpg', price: '₹399' },
        { name: 'Drawstring Bag & Wristband Combo', img: 'https://i.imgur.com/0vPmPBA.jpg', price: '₹699' }
      ]
    },
    Cricket: {
      hero: 'cricbanner.png',
      products: [
        { name: 'Team India Jersey', img: 'https://i.imgur.com/ldZ3s09.jpg', price: '₹1099' },
        { name: 'Cricket Fan Cap', img: 'https://i.imgur.com/mFJ6MQC.jpg', price: '₹299' },
        { name: 'Cricket Mug', img: 'https://i.imgur.com/sxvFl1R.jpg', price: '₹399' },
        { name: 'Cricket Wristband Combo', img: 'https://i.imgur.com/yKzTMWD.jpg', price: '₹599' }
      ]
    }
  };








  // Function to toggle visibility of the chatbot
function toggleChatbot() {
  const chatbotContainer = document.getElementById("chatbot-container");
  if (chatbotContainer.style.display === "none" || chatbotContainer.style.display === "") {
    chatbotContainer.style.display = "block";
    showWelcomeMessage();
  } else {
    chatbotContainer.style.display = "none";
  }
}

// Close the chatbot
function closeChatbot() {
  const chatbotContainer = document.getElementById("chatbot-container");
  chatbotContainer.style.display = "none"; // Hide the chatbot container
}

// Display welcome message and options
function showWelcomeMessage() {
  const welcomeMessage = document.createElement('p');
  welcomeMessage.classList.add('bot-msg');
  welcomeMessage.textContent = "Hi, how can I assist you today? Please choose a number to continue.\n1. What is Unipick?\n2. How to track my order?\n3. Payment methods available?\n4. How to return a product?\n5. Delivery charges?\n6. Delivery time?\n7. Can I modify my order?\n8. Do you offer gift cards?\n9. Do you offer same-day delivery?\n10. How to check product availability?\n11. Connect to Customer Care via WhatsApp";
  document.getElementById("chatbot-messages").appendChild(welcomeMessage);
}

// Send Message Functionality
function sendMessage() {
  const userMessage = document.getElementById("chatbot-input").value;
  if (userMessage.trim() !== "") {
    const messageElement = document.createElement('p');
    messageElement.classList.add('user-msg');
    messageElement.textContent = userMessage;
    document.getElementById("chatbot-messages").appendChild(messageElement);
    document.getElementById("chatbot-input").value = ""; // Clear the input field
    scrollToBottom();

    // Process the message (Answer or connect to WhatsApp)
    processMessage(userMessage);
  }
}

// Process the User's Message (Frequently Asked Questions or WhatsApp)
function processMessage(message) {
  const response = document.createElement('p');
  response.classList.add('bot-msg');
  
  // Here you can add more conditions to respond with FAQ answers
  switch (message.trim()) {
    case "1":
      response.textContent = "Unipick is a digital shopping platform that offers reliable products from trusted brands with fast delivery services!";
      break;
    case "2":
      response.textContent = "You can track your order by visiting 'My Orders' in your account!";
      break;
    case "3":
      response.textContent = "We accept Visa, Mastercard, eSewa, and IME Pay for payments.";
      break;
    case "11":
      response.textContent = "You can contact Customer Care through WhatsApp. Click here to start a conversation!";
      document.getElementById("whatsapp-contact").style.display = "block";
      break;
    default:
      response.textContent = "Sorry, I didn't understand that. Please try again or contact Customer Care.";
      break;
  }
  document.getElementById("chatbot-messages").appendChild(response);
  scrollToBottom();
}

// Scroll to the bottom of the chat messages
function scrollToBottom() {
  const chatbotMessages = document.getElementById("chatbot-messages");
  chatbotMessages.scrollTop = chatbotMessages.scrollHeight;
}

// Add event listener for Enter key
document.getElementById("chatbot-input").addEventListener("keypress", function(event) {
  if (event.key === "Enter") {
    event.preventDefault(); // Prevent form submission (if inside a form)
    sendMessage(); // Call sendMessage when Enter is pressed
  }
});

// WhatsApp Contact Function
function connectWhatsApp() {
  const whatsappLink = "https://wa.me/9779844248661"; // WhatsApp contact number
  window.open(whatsappLink, "_blank");
}


document.addEventListener("DOMContentLoaded", function() {

  // ✅ Add to Cart function
  function addToCart(button) {
    const productId = button.getAttribute("data-product-id");
    if (!productId) {
      alert("⚠️ Product ID not found.");
      return;
    }

    fetch(`/add-to-cart/${productId}/`, {
      method: "GET",
      headers: { "X-Requested-With": "XMLHttpRequest" }
    })
      .then(response => response.json())
      .then(data => {
        if (data.status === "success") {
          const cartCount = document.getElementById("cart-item-count");
          if (cartCount) cartCount.textContent = data.cart_count;
          alert("✅ Item added to cart!");
        } 
        else if (data.status === "error" && data.message === "Login required") {
          alert("🔒 Please log in to add items to your cart.");
          window.location.href = "/accounts/login/";
        } 
        else {
          alert("⚠️ Could not add item to cart.");
        }
      })
      .catch(error => {
        console.error("Error adding to cart:", error);
        alert("❌ Could not add item to cart. Try again.");
      });
  }

  // ✅ Buy Now function
  function buyNow(button) {
    const productId = button.getAttribute("data-product-id");
    if (!productId) {
      alert("⚠️ Product ID not found.");
      return;
    }

    // Redirect to checkout
    window.location.href = `/shop/checkout/buy-now/${productId}/`;
  }

  // ✅ Attach event listeners dynamically for trending section buttons
  document.querySelectorAll(".trending-add-to-cart").forEach(button => {
    button.addEventListener("click", function() {
      addToCart(this);
    });
  });

  document.querySelectorAll(".trending-buy-now").forEach(button => {
    button.addEventListener("click", function() {
      buyNow(this);
    });
  });

});

