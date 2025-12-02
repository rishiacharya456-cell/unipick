
  const carousel = document.getElementById('carousel');
  const dots = document.querySelectorAll('.dot');
  let currentSlide = 0;

  function updateDots(index) {
    dots.forEach(dot => dot.classList.remove('active'));
    if (dots[index]) dots[index].classList.add('active');
  }

  function scrollCarousel(direction) {
    const slideWidth = carousel.offsetWidth;
    carousel.scrollBy({ left: direction * slideWidth, behavior: 'smooth' });

    // Update currentSlide index
    currentSlide += direction;
    if (currentSlide < 0) currentSlide = dots.length - 1;
    if (currentSlide >= dots.length) currentSlide = 0;

    updateDots(currentSlide);
  }

  function goToSlide(index) {
    const slideWidth = carousel.offsetWidth;
    carousel.scrollTo({ left: index * slideWidth, behavior: 'smooth' });
    currentSlide = index;
    updateDots(index);
  }

  function autoScroll() {
    scrollCarousel(1);
  }

  // Auto-scroll every 5 seconds
  setInterval(autoScroll, 5000);

  // Optional: detect scroll and update dots manually (for mobile swipes)
  carousel.addEventListener('scroll', () => {
    const index = Math.round(carousel.scrollLeft / carousel.offsetWidth);
    currentSlide = index;
    updateDots(index);
  });
