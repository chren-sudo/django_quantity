def navigation_context(request):
    if not request.user.is_authenticated:
        return {}
    return {
        "can_review": request.user.has_perm("assessments.review_assessment"),
        "can_export": request.user.has_perm("assessments.export_assessments"),
    }

