from django.apps import apps
from django.core.exceptions import ValidationError

PUBLICATION_TARGETS = {
    "campusdrive": "drives.CampusDrive",
    "interviewexperience": "experiences.InterviewExperience",
    "companyreview": "reviews.CompanyReview",
    "preparationresource": "resources.PreparationResource",
}
AUDIT_TARGETS = {
    **PUBLICATION_TARGETS,
    "companyproposal": "companies.CompanyProposal",
    "alumniqualificationdeclaration": "users.AlumniQualificationDeclaration",
}
BOOKMARK_TARGETS = {
    "COMPANY": "companies.Company",
    "CAMPUS_DRIVE": "drives.CampusDrive",
    "RESOURCE": "resources.PreparationResource",
}


def resolve_target(mapping, kind, pk):
    if kind not in mapping or not isinstance(pk, int) or pk < 1:
        raise ValidationError("Invalid content target.")
    model = apps.get_model(mapping[kind])
    try:
        return model.objects.get(pk=pk)
    except model.DoesNotExist as error:
        raise ValidationError("Content target does not exist.") from error
