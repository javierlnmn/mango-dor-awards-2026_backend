from django.core.exceptions import ObjectDoesNotExist
from rest_framework import serializers

from .models import MomentDetails, Nominee, NomineeImage, NomineeType, PersonDetails


class NomineeImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = NomineeImage
        fields = '__all__'


class NomineeLiteSerializer(serializers.ModelSerializer):
    images = NomineeImageSerializer(many=True, read_only=True)

    class Meta:
        model = Nominee
        fields = (
            'id',
            'type',
            'name',
            'images',
        )


class PersonDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PersonDetails
        exclude = ('id', 'nominee')


class MomentDetailsSerializer(serializers.ModelSerializer):
    people = NomineeLiteSerializer(many=True, read_only=True)

    class Meta:
        model = MomentDetails
        exclude = ('id', 'nominee')


# Nominee types with extra structured data. Types missing from this map
# (e.g. IMAGE) are fully described by the shared Nominee fields.
NOMINEE_DETAILS = {
    NomineeType.PERSON: ('person_details', PersonDetailsSerializer),
    NomineeType.MOMENT: ('moment_details', MomentDetailsSerializer),
}


class NomineeSerializer(serializers.ModelSerializer):
    images = NomineeImageSerializer(many=True, read_only=True)
    details = serializers.SerializerMethodField()

    def get_details(self, obj):
        details_config = NOMINEE_DETAILS.get(obj.type)

        if details_config is None:
            return None

        related_name, serializer_class = details_config

        try:
            details = getattr(obj, related_name)
        except ObjectDoesNotExist:
            return None

        return serializer_class(details, context=self.context).data

    class Meta:
        model = Nominee
        fields = '__all__'
