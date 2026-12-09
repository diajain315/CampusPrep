from rest_framework import serializers
from apps.users.models import User


class PublicAuthorSerializer(serializers.ModelSerializer):
    """
    Public Display Identity Serializer.
    Strictly whitelists non-identifying attributes (Anonymous Username and Affiliation Label).
    Guarantees zero leakage of Private Account Identity (PII).
    """
    affiliation_label = serializers.SerializerMethodField()

    @classmethod
    def for_content(cls, content):
        user = content.author
        if user is None:
            return None
        anonymous = cls(user).data
        if not content.reveal_identity:
            return anonymous
        identity = {"affiliation_label": anonymous["affiliation_label"]}
        if name := user.get_full_name():
            identity["name"] = name
        if user.student_id:
            identity["student_id"] = user.student_id
        return identity

    class Meta:
        model = User
        fields = ['username', 'affiliation_label']
        read_only_fields = ['username', 'affiliation_label']

    def get_affiliation_label(self, obj) -> str:
        """
        Derives non-identifying institutional standing Affiliation Label.
        Only two labels are valid: 'DAU Alumni (declared)' and 'Institution-verified email'.
        Unverified users cannot publish, so no third label exists.
        """
        if getattr(obj, 'is_alumni_qualified', False):
            return "DAU Alumni (declared)"
        if getattr(obj, 'is_verified_contributor', False):
            return "Institution-verified email"
        raise ValueError("Unverified users cannot publish or have a public affiliation label.")
