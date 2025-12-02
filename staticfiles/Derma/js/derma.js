/* ================================
   DERMA EXPERT SYSTEM — JS Logic
================================ */

console.log("Derma Expert JS Loaded");

// ---------- OPTION SELECT ----------
function selectOption(group, value) {
    document.querySelectorAll(`.derma-option[data-group="${group}"]`)
        .forEach(el => el.classList.remove("selected"));

    const selected = document.querySelector(`.derma-option[data-group="${group}"][data-value="${value}"]`);
    if (selected) {
        selected.classList.add("selected");
    }

    window.dermaAnswers[group] = value;
}

// ---------- GLOBAL ANSWER STORAGE ----------
window.dermaAnswers = {
    texture: null,
    type: null,
    concern: null,
    acne_type: null
};

// ---------- SUBMIT BASIC SKIN TEST ----------
async function submitSkinTest() {
    console.log("Submitting:", window.dermaAnswers);

    if (!window.dermaAnswers.texture ||
        !window.dermaAnswers.type ||
        !window.dermaAnswers.concern) {
        alert("Please answer all questions.");
        return;
    }

    alert("Skin test submitted! (Connect API endpoint here)");
}

// ---------- FACE SCAN ----------
async function uploadFaceScan() {
    const fileInput = document.getElementById("faceScanInput");
    const loading = document.getElementById("scanLoading");
    const resultBox = document.getElementById("scanResults");

    if (!fileInput.files.length) {
        alert("Please upload a face image.");
        return;
    }

    const formData = new FormData();
    formData.append("face", fileInput.files[0]);

    loading.style.display = "block";
    resultBox.innerHTML = "";

    try {
        const response = await fetch("/derma/diagnose/", {
            method: "POST",
            body: formData
        });

        const data = await response.json();
        loading.style.display = "none";

        if (data.error) {
            resultBox.innerHTML = `<p style='color:red;'>${data.error}</p>`;
            return;
        }

        // Render detected diseases
        let html = `<h3>Detected Conditions</h3>`;
        data.detected_conditions.forEach(d => {
            html += `<p><strong>${d.name}</strong>: ${d.description}</p>`;
        });

        html += `<h3 style='margin-top:20px;'>Recommended Products</h3>`;
        data.recommended_products.forEach(p => {
            html += `
                <div class="derma-product-card">
                    <div class="derma-product-title">${p.name}</div>
                    <div class="derma-product-ingredient">
                        Key Ingredient: ${p.primary_ingredient?.name || "N/A"}
                    </div>
                </div>
            `;
        });

        resultBox.innerHTML = html;

    } catch (err) {
        loading.style.display = "none";
        alert("Error scanning face.");
        console.error(err);
    }
}
