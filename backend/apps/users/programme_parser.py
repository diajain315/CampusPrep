from __future__ import annotations

from apps.universities.models import AcademicProgramme

PROGRAMME_CODE_MAP: dict[str, tuple[str, str, int]] = {
    "02": ("BE", "B.E.", 4),
    "03": ("BTECH_MNC", "B.Tech (MnC)", 4),
    "04": ("BTECH_EVD", "B.Tech (EVD)", 4),
    "11": ("MTECH_ICT", "M.Tech ICT", 2),
    "12": ("IT", "M.Sc (IT)", 2),
    "13": ("MSC_ICT_ARD", "M.Sc (ICT-ARD)", 2),
    "14": ("MDES", "M.Des (CD/IUXD)", 2),
    "15": ("MTECH_EC_CSML", "M.Tech (EC / CS&ML)", 2),
    "16": ("MTECH_DS", "M.Tech (CS - Data Science)", 2),
    "17": ("MTECH_IS", "M.Tech (CS - Information Security)", 2),
    "18": ("MSC_DS", "M.Sc (DS)", 2),
    "19": ("MSC_AA", "M.Sc (AA)", 2),
    "21": ("PHD", "Ph.D", 5),
}


def parse_programme_spec(student_id: str | None) -> tuple[str, str, int] | None:
    """
    Parse (code, name, duration_years) from a DAU student_id formatted as
    YYYY + 2-digit programme code + 3-digit serial (e.g. 202411034).
    Code 01 uses the 3-digit discriminator 014 for B.Tech ICT (CS Minor).
    """
    if not student_id or len(student_id) < 7 or not student_id[:7].isdigit():
        return None
    prog_digits = student_id[4:6]
    if prog_digits == "01":
        if student_id[4:7] == "014":
            return ("BTECH_ICT_CS", "B.Tech ICT (CS Minor)", 4)
        return ("BTECH_ICT", "B.Tech ICT", 4)
    return PROGRAMME_CODE_MAP.get(prog_digits)


def resolve_programme_from_student_id(student_id: str | None) -> AcademicProgramme | None:
    spec = parse_programme_spec(student_id)
    if not spec:
        return None
    code, name, duration_years = spec
    programme = AcademicProgramme.objects.filter(code=code, is_active=True).first()
    if programme:
        return programme
    programme, _ = AcademicProgramme.objects.get_or_create(
        code=code,
        defaults={"name": name, "duration_years": duration_years, "is_active": True},
    )
    return programme
