import base64
import io
import json
import os
import qrcode
import requests

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import FileSystemStorage

from Derma.models import ScanReport
from Derma.expert_engine import DermaExpertEngine


# ================================
#  FACE++ ENDPOINT
# ================================
FACEPP_SKIN_URL = "https://api-us.faceplusplus.com/facepp/v1/skinanalyze"


# ================================
#  Face++ Helper
# ================================
def call_facepp_analyze(image_bytes):
    files = {
        "image_file": ("image.jpg", image_bytes, "image/jpeg")
    }

    data = {
        "api_key": settings.FACE_API_KEY,
        "api_secret": settings.FACE_API_SECRET
    }

    try:
        resp = requests.post(
            FACEPP_SKIN_URL,
            data=data,
            files=files,
            timeout=30
        )
    except Exception as e:
        return 500, {"error": "request_failed", "details": str(e)}

    try:
        return resp.status_code, resp.json()
    except:
        return resp.status_code, {"error": "invalid_json", "raw_text": resp.text}


# ================================
#  Ensure session exists
# ================================
def ensure_session(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


# ================================
#  Questionnaire
# ================================
def questionnaire(request):
    if request.method == "POST":
        request.session["skin_texture"] = request.POST.get("skin_texture")
        request.session["skin_sensitivity"] = request.POST.get("skin_sensitivity")
        request.session["skin_concerns"] = request.POST.getlist("concerns")
        return redirect("Derma:scan")

    return render(request, "Derma/questionnaire.html")


# ====================================================================
#  NEW SCAN — Webcam + QR + Mobile
# ====================================================================
def scan_page(request):
    session_id = ensure_session(request)
    mobile_url = request.build_absolute_uri(f"/Derma/mobile_scan/{session_id}/")

    return render(
        request,
        "Derma/scan.html",
        {
            "session_id": session_id,
            "mobile_url": mobile_url,
        }
    )


# ================================
#  QR Code Generator
# ================================
def qr_code(request, session_id):
    url = request.build_absolute_uri(f"/Derma/mobile_scan/{session_id}/")
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    buf.seek(0)
    return HttpResponse(buf.getvalue(), content_type="image/png")


# ================================
#  Mobile Camera Page
# ================================
def mobile_scan_page(request, session_id):
    return render(request, "Derma/mobile_scan.html", {"session_id": session_id})


# ================================
#  Mobile Upload Base64
# ================================
@csrf_exempt
def mobile_upload(request, session_id):
    try:
        data = json.loads(request.body)
        image_b64 = data.get("image")

        if not image_b64:
            return JsonResponse({"error": "no_image"}, status=400)

        image_bytes = base64.b64decode(image_b64)

        request.session["scan_ready"] = True

        status, result = call_facepp_analyze(image_bytes)

        request.session["analysis"] = result
        request.session["analysis_status"] = status

        # Store uploaded image for result page
        request.session["scan_image_b64"] = image_b64

        return JsonResponse({"status": "ok"})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ====================================================================
#  Laptop Webcam Capture
# ====================================================================
@csrf_exempt
def upload_capture(request):
    if request.method != "POST":
        return JsonResponse({"status": "error", "msg": "Invalid method"})

    try:
        data = json.loads(request.body)
        b64 = data.get("image")

        if not b64:
            return JsonResponse({"status": "error", "msg": "No image"})

        img_bytes = base64.b64decode(b64)

        # Save image locally
        save_dir = os.path.join(settings.MEDIA_ROOT, "scan")
        os.makedirs(save_dir, exist_ok=True)
        file_path = os.path.join(save_dir, "laptop_capture.jpg")

        with open(file_path, "wb") as f:
            f.write(img_bytes)

        # Store path and BASE64 image for result preview
        request.session["scan_image"] = "scan/laptop_capture.jpg"
        request.session["scan_image_b64"] = b64
        request.session["scan_ready"] = True

        # 🚀 Instantly scan with Face++
        status, result = call_facepp_analyze(img_bytes)
        request.session["analysis"] = result
        request.session["analysis_status"] = status

        return JsonResponse({"status": "ok"})

    except Exception as e:
        return JsonResponse({"status": "error", "msg": str(e)})


# ================================
#  Polling from frontend
# ================================
def check_scan(request):
    ready = bool(request.session.get("scan_ready", False))
    return JsonResponse({"ready": ready})


# ====================================================================
#  Manual analyze button
# ====================================================================
def analyze_now(request):
    scan_image = request.session.get("scan_image")
    if not scan_image:
        return JsonResponse({"status": "error", "msg": "No image found"})

    image_path = os.path.join(settings.MEDIA_ROOT, scan_image)

    with open(image_path, "rb") as f:
        status, result = call_facepp_analyze(f.read())

    request.session["analysis"] = result
    request.session["analysis_status"] = status

    return redirect("Derma:result_page")


from django.db.models import Q
from Derma.models import SkinProblem
from shop.models import Product, Category
def result_page(request):
    face = request.session.get("analysis")
    scan_image_b64 = request.session.get("scan_image_b64")

    if not face:
        return render(request, "Derma/result.html", {"error": "No analysis data."})

    detected_raw = face.get("result", {})

    # STEP 1 → Convert Face++ results → Problem Names
    detected_list = []
    for key, data in detected_raw.items():
        if isinstance(data, dict) and data.get("value") == 1:
            detected_list.append(key)

    clean_names = [name.replace("_", " ").title() for name in detected_list]

    # STEP 2 → Fetch matching DB conditions
    problems = SkinProblem.objects.filter(name__in=clean_names)

    # STEP 3 → Build nice clean result blocks
    problem_details = []
    for p in problems:
        problem_details.append({
            "name": p.name,
            "description": p.description,
            "symptoms": p.symptoms.split(","),
            "causes": p.causes.split(",") if p.causes else [],
            "solution": p.solution,
            "recommended_ingredients": p.recommended_ingredients.split(","),
            "precautions": p.precautions,
        })

    # STEP 4 → Build AREA-MAPPING (FOREHEAD, CHEEK, NOSE etc.)
    # You can expand later
    face_areas = {
        "acne": ["cheeks", "forehead"],
        "blackheads": ["nose", "chin"],
        "dark circles": ["under-eye"],
        "pigmentation": ["cheeks", "jawline"],
        "wrinkles": ["forehead", "eye-corners"],
    }

    area_map = {}
    for p in clean_names:
        kebab = p.lower()
        if kebab in face_areas:
            area_map[p] = face_areas[kebab]

    # STEP 5 → Send to template
    result_data = {
        "scan_image": f"data:image/jpeg;base64,{scan_image_b64}",
        "detected_problems": clean_names,
        "problem_details": problem_details,
        "area_map": area_map,
    }

    return render(request, "Derma/result.html", {"result": result_data})
from django.db.models import Q
from django.shortcuts import render
from shop.models import Product
from Derma.models import SkinProblem
import re

# Utility: normalize text
def norm(s):
    return (s or "").lower()

# Utility: extract words from comma/list fields
def split_items(field):
    if not field:
        return []
    if isinstance(field, (list, tuple)):
        return [str(x).strip() for x in field if str(x).strip()]
    return [x.strip() for x in str(field).split(",") if x.strip()]


def result_page(request):
    face = request.session.get("analysis")
    scan_image_b64 = request.session.get("scan_image_b64")

    # fallback local dev image
    fallback_local_image = "/mnt/data/Screenshot 2025-11-23 221302.png"

    if not face:
        return render(request, "Derma/result.html", {"error": "No analysis data."})

    detected_raw = face.get("result", {})

    # -------------------------------------------
    # 1) Extract detected problems from Face++
    # -------------------------------------------
    detected_list = []
    for key, data in detected_raw.items():
        if isinstance(data, dict) and data.get("value") == 1:
            detected_list.append(key)

    clean_names = [x.replace("_", " ").title() for x in detected_list]

    # -------------------------------------------
    # 2) Keyword map (for product matching)
    # -------------------------------------------
    keyword_map = {
        "acne": ["acne", "pimple", "salicylic", "benzoyl", "niacinamide"],
        "blackheads": ["blackhead", "charcoal", "clay", "bha", "salicylic"],
        "dark circles": ["dark circle", "eye", "caffeine", "peptide"],
        "wrinkles": ["wrinkle", "retinol", "peptide", "collagen"],
        "pigmentation": ["vitamin c", "niacinamide", "azelaic", "arbutin", "kojic"],
        "dry skin": ["hyaluronic", "ceramide", "squalane", "moisturizer"],
        "oily skin": ["oil control", "matte", "zinc", "niacinamide"],
        "sensitive skin": ["cica", "centella", "aloe", "panthenol", "ceramide"],
    }

    # -------------------------------------------
    # 3) Build search keywords
    # -------------------------------------------
    search_keywords = []
    for prob in clean_names:
        key = prob.lower()
        if key in keyword_map:
            search_keywords += keyword_map[key]
        else:
            search_keywords.append(key)

    if not search_keywords:
        search_keywords = ["skin", "care", "face"]

    # -------------------------------------------
    # 4) Query all skincare products that match
    # -------------------------------------------
    q_obj = Q()
    for kw in search_keywords:
        q_obj |= Q(name__icontains=kw) | Q(description__icontains=kw)

    products_qs = Product.objects.filter(q_obj).distinct()

    # -------------------------------------------
    # 5) Ingredient recommendations (SkinProblem model + fallback)
    # -------------------------------------------
    recommended_ingredients = []

    try:
        problems_db = SkinProblem.objects.filter(name__in=clean_names)
        for pd in problems_db:
            recommended_ingredients += split_items(pd.recommended_ingredients)
    except Exception:
        problems_db = []

    if not recommended_ingredients:
        for prob in clean_names:
            recommended_ingredients += keyword_map.get(prob.lower(), [])

    recommended_ingredients = list({x.lower() for x in recommended_ingredients if x})

    # -------------------------------------------
    # 6) Product scoring & ranking
    # -------------------------------------------
    ranked_products = []

    for p in products_qs:
        score = 0

        # Combine searchable text
        text_to_search = " ".join([
            norm(getattr(p, "name", "")),
            norm(getattr(p, "description", "")),
            norm(getattr(p, "short_benefit", "")) if hasattr(p, "short_benefit") else "",
        ])

        # Keyword score
        for kw in search_keywords:
            if kw.lower() in text_to_search:
                score += 5

        # Ingredient matching
        try:
            if hasattr(p, "ingredients"):
                product_ings = [norm(x.name) for x in p.ingredients.all()]
            else:
                product_ings = []
        except:
            product_ings = []

        if not product_ings:
            product_ings = re.findall(r"[a-zA-Z\-]{3,}", text_to_search)

        ing_matches = 0
        for ri in recommended_ingredients:
            if ri in text_to_search or ri in " ".join(product_ings):
                ing_matches += 1

        score += ing_matches * 8

        # Rating boost (optional)
        try:
            if hasattr(p, "get_average_rating"):
                rating = p.get_average_rating() or 0
                score += float(rating) * 1.5
        except:
            pass

        ranked_products.append((score, p, ing_matches))

    ranked_products.sort(key=lambda x: x[0], reverse=True)

    top_products = [item[1] for item in ranked_products[:12]]

    # -------------------------------------------
    # 7) Routine builder (Cleanser, Serum, Moisturizer, Sunscreen)
    # -------------------------------------------
    routine_slots = {
        "cleanser": ["cleanser", "wash", "face wash"],
        "serum": ["serum", "essence", "ampoule"],
        "moisturizer": ["moisturiz", "cream", "lotion"],
        "sunscreen": ["spf", "sunscreen", "sunblock"],
    }

    def find_slot(keywords):
        for score, prod, ing in ranked_products:
            txt = norm(prod.name) + " " + norm(prod.description)
            if any(k in txt for k in keywords):
                return prod
        return None

    routine = {
        "cleanser": find_slot(routine_slots["cleanser"]),
        "serum": find_slot(routine_slots["serum"]),
        "moisturizer": find_slot(routine_slots["moisturizer"]),
        "sunscreen": find_slot(routine_slots["sunscreen"]),
    }

    # -------------------------------------------
    # 8) Detected Problems Text (FIXED)
    # -------------------------------------------
    detected_problems_text = ", ".join(clean_names) if clean_names else "No problems detected"

    # -------------------------------------------
    # 9) Face image
    # -------------------------------------------
    if scan_image_b64:
        face_image = f"data:image/jpeg;base64,{scan_image_b64}"
    else:
        saved = request.session.get("scan_image")
        face_image = f"/media/{saved}" if saved else fallback_local_image

    # -------------------------------------------
    # 10) Result data to template
    # -------------------------------------------
    result_data = {
        "face_image": face_image,
        "problems": clean_names,
        "detected_problems_text": detected_problems_text,   # ★ FIXED
        "recommended_ingredients": recommended_ingredients,
        "ranked_products": [{
            "score": round(score, 2),
            "product": p,
            "matched_ingredients": ingm
        } for score, p, ingm in ranked_products[:12]],
        "top_products": top_products,
        "routine": routine,
    }

    return render(request, "Derma/result.html", {"result": result_data})






def upload_scan(request):
    if request.method == "POST" and request.FILES.get("image"):

        image = request.FILES["image"]
        fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, "derma/scans"))
        filename = fs.save(image.name, image)
        image_path = fs.path(filename)

        engine = DermaExpertEngine()
        result = engine.full_analysis(image_path)

        report = ScanReport.objects.create(
            username=request.POST.get("username", "Guest"),
            image=f"derma/scans/{filename}",
            detected_conditions=result["detected_conditions"],
            recommended_routine=result["routine"]
        )

        request.session["report_id"] = report.id
        return redirect("Derma:result")

    return render(request, "Derma/upload_scan.html")
