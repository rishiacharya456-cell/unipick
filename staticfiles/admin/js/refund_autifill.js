document.addEventListener("DOMContentLoaded", function () {
  const riderSelect = document.getElementById("id_assigned_rider");
  if (!riderSelect) return;

  riderSelect.addEventListener("change", function () {
    const riderId = this.value;
    if (!riderId) return;

    fetch(`/admin/shop/refund/get_rider_details/${riderId}/`)
      .then((response) => response.json())
      .then((data) => {
        if (data.success) {
          document.getElementById("id_rider_name").value = data.rider_name || "";
          document.getElementById("id_rider_phone").value = data.rider_phone || "";
          document.getElementById("id_vehicle_number").value = data.vehicle_number || "";
          document.getElementById("id_vehicle_color").value = data.vehicle_color || "";
        }
      })
      .catch((err) => console.error("❌ Rider fetch failed:", err));
  });
});

