document.addEventListener("DOMContentLoaded", function () {
    function updateFields() {
        const methodSelect = document.getElementById("id_return_method");

        const bankName = document.getElementById("id_bank_name")?.closest(".form-row");
        const accountNumber = document.getElementById("id_account_number")?.closest(".form-row");
        const accountHolder = document.getElementById("id_account_holder")?.closest(".form-row");
        const phoneNumber = document.getElementById("id_phone_number")?.closest(".form-row");
        const qrImage = document.getElementById("id_qr_image")?.closest(".form-row");

        if (!methodSelect) return;

        const method = methodSelect.value;

        // Reset all (hide first)
        [bankName, accountNumber, accountHolder, phoneNumber, qrImage].forEach(f => {
            if (f) f.style.display = "none";
        });

        // Bank Transfer → show bank fields
        if (method === "Bank Transfer") {
            if (bankName) bankName.style.display = "";
            if (accountNumber) accountNumber.style.display = "";
            if (accountHolder) accountHolder.style.display = "";
            if (phoneNumber) phoneNumber.style.display = "";
        }

        // QR → show only QR field
        else if (method === "QR") {
            if (qrImage) qrImage.style.display = "";
        }

        // Other methods → show nothing
    }

    updateFields(); // run on page load

    const methodSelect = document.getElementById("id_return_method");
    if (methodSelect) {
        methodSelect.addEventListener("change", updateFields);
    }
});
