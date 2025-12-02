from django.db import models

class SkinCondition(models.Model):
    """
    Medical knowledge base: acne, pigmentation, dark circles, wrinkles, etc.
    """
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField()
    symptoms = models.JSONField(default=list, blank=True)
    causes = models.JSONField(default=list, blank=True)
    recommended_ingredients = models.JSONField(default=list, blank=True)
    avoid_ingredients = models.JSONField(default=list, blank=True)
    severity = models.CharField(
        max_length=20,
        choices=[("mild", "Mild"), ("moderate", "Moderate"), ("severe", "Severe")],
        default="mild"
    )

    def __str__(self):
        return self.name


class ScanReport(models.Model):
    """
    Store results from face scanning.
    """
    username = models.CharField(max_length=100)
    image = models.ImageField(upload_to="derma/scans/")
    detected_conditions = models.JSONField(default=dict)
    recommended_routine = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Scan Report - {self.username} ({self.created_at.date()})"


from django.db import models

class SkinProblem(models.Model):
    # Name of the disease/problem
    name = models.CharField(max_length=255)

    # Detailed description of causes, symptoms, etc.
    description = models.TextField()

    # Symptoms recorded by expert system (comma-separated list)
    symptoms = models.TextField()
    causes = models.TextField(blank=True, null=True)
    solution = models.TextField(blank=True, null=True)


    # Scientific ingredients recommended by dermatologist logic
    recommended_ingredients = models.TextField()   # <-- THIS FIELD WAS MISSING

    # Additional instructions (patch test, precautions, routine, etc.)
    precautions = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name
