def check_recruitment_contribution_eligibility(user, job_role, *, participation_confirmed=False):
    """
    Canonical Business Rule 2: Recruitment Contribution Eligibility.
    Fail-closed: unconfigured programme lists or missing internship/PPO graduation years
    are rejected rather than treated as unrestricted.
    Returns (eligible: bool, reason: str).
    """
    if not user or not user.is_authenticated:
        return False, "Authentication is required to contribute an interview experience."

    if not user.is_verified_contributor:
        return False, "Institutional @dau.ac.in verification is required."

    if not user.academic_onboarding_completed_at or not user.academic_programme_id:
        return False, "Complete your academic programme onboarding before contributing."

    eligible_prog_ids = list(job_role.eligible_programmes.values_list("id", flat=True))
    if not eligible_prog_ids:
        return False, "This job role has no eligible academic programmes configured yet."
    if user.academic_programme_id not in eligible_prog_ids:
        return False, "Your academic programme is not listed as eligible for this job role."

    grad_year = user.expected_graduation_year
    if not grad_year:
        return False, "Your expected graduation year could not be determined."

    if job_role.role_type == "FULL_TIME":
        if grad_year != job_role.campus_drive.recruitment_year:
            return (
                False,
                f"Full-time role eligibility requires expected graduation year {job_role.campus_drive.recruitment_year} (yours is {grad_year}).",
            )
    else:
        explicit_years = job_role.eligible_graduation_years or []
        if not explicit_years:
            return (
                False,
                f"This {job_role.get_role_type_display().lower()} role has no eligible graduation years configured.",
            )
        if grad_year not in explicit_years:
            return (
                False,
                f"This {job_role.get_role_type_display().lower()} role is restricted to graduation years {explicit_years}.",
            )

    if participation_confirmed is not True:
        return False, "You must confirm actual participation in this recruitment process."

    return True, "Eligible"
