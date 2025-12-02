import json
from pathlib import Path
from Derma.models import SkinCondition

class DermaExpertEngine:

    def load_conditions(self):
        """
        Load all medical skin conditions from the database.
        """
        return SkinCondition.objects.all()

    def detect_from_scan(self, image_path):
        """
        Fake AI logic. You will later replace this with a real model.
        For now, it identifies the most common conditions based on
        color, shadows, etc. (placeholder rules).
        """

        detected = {}

        # Basic demo logic (you will replace with ML later)
        if "dark" in image_path.lower():
            detected["Dark Circles"] = "moderate"
        if "acne" in image_path.lower():
            detected["Acne (Pustules)"] = "mild"

        if not detected:
            detected["General Skin Fatigue"] = "mild"

        return detected

    def build_routine(self, detected_conditions):
        """
        Build a skincare routine based on medical knowledge.
        """
        routine = []

        for cond, severity in detected_conditions.items():
            try:
                condition = SkinCondition.objects.get(name=cond)
            except SkinCondition.DoesNotExist:
                continue

            routine.append({
                "condition": cond,
                "ingredients": condition.recommended_ingredients,
                "avoid": condition.avoid_ingredients,
                "severity": severity
            })

        return routine

    def full_analysis(self, image_path):
        detected = self.detect_from_scan(image_path)
        routine = self.build_routine(detected)

        return {
            "detected_conditions": detected,
            "routine": routine
        }
