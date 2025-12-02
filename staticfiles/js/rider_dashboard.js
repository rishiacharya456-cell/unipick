function showSection(id, event) {
  document.querySelectorAll('.section').forEach(sec => sec.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  document.querySelectorAll('.sidebar li').forEach(li => li.classList.remove('active'));
  event.target.classList.add('active');
}

function initMap() {
  const map = new google.maps.Map(document.getElementById("mapContainer"), {
    zoom: 14,
    center: { lat: 12.9716, lng: 77.5946 },
  });

  if (navigator.geolocation) {
    navigator.geolocation.watchPosition(
      (pos) => {
        const riderPos = { lat: pos.coords.latitude, lng: pos.coords.longitude };
        new google.maps.Marker({ position: riderPos, map: map });
        map.setCenter(riderPos);
      },
      () => alert("Unable to fetch your location.")
    );
  }
}

window.onload = initMap;

function updateStatus(id, status) {
  fetch(`/update-delivery-status/${id}/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": document.querySelector('[name=csrfmiddlewaretoken]').value
    },
    body: JSON.stringify({ status }),
  }).then(() => location.reload());
}
