from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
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


class MomentDetailsWriteSerializer(serializers.ModelSerializer):
    people = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Nominee.objects.filter(type=NomineeType.PERSON)
    )

    class Meta:
        model = MomentDetails
        fields = ('happened_on', 'people')


NOMINEE_DETAILS_WRITE_SERIALIZERS = {
    NomineeType.PERSON: PersonDetailsSerializer,
    NomineeType.MOMENT: MomentDetailsWriteSerializer,
}


class NomineeWriteSerializer(serializers.ModelSerializer):
    details = serializers.JSONField(required=False, allow_null=True)

    class Meta:
        model = Nominee
        fields = ('type', 'name', 'description', 'details')

    def validate(self, attrs):
        nominee_type = attrs.get('type', getattr(self.instance, 'type', None))
        if self.instance and nominee_type != self.instance.type:
            raise serializers.ValidationError({'type': 'The type of a nominee cannot change.'})

        details_serializer_class = NOMINEE_DETAILS_WRITE_SERIALIZERS.get(nominee_type)
        details = attrs.pop('details', None)
        if details_serializer_class is None or details is None:
            return attrs

        details_serializer = details_serializer_class(data=details)
        if not details_serializer.is_valid():
            raise serializers.ValidationError({'details': details_serializer.errors})
        attrs['details'] = details_serializer.validated_data
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        details = validated_data.pop('details', None)
        nominee = Nominee.objects.create(**validated_data)
        self.save_details(nominee, details)
        return nominee

    @transaction.atomic
    def update(self, instance, validated_data):
        details = validated_data.pop('details', None)
        nominee = super().update(instance, validated_data)
        self.save_details(nominee, details)
        return nominee

    def save_details(self, nominee, details):
        if details is None:
            return
        details_model = NOMINEE_DETAILS_WRITE_SERIALIZERS[nominee.type].Meta.model
        people = details.pop('people', None)
        saved_details, _ = details_model.objects.update_or_create(nominee=nominee, defaults=details)
        if people is not None:
            saved_details.people.set(people)

    def to_representation(self, instance):
        return NomineeSerializer(instance, context=self.context).data


class NomineeMainImageSerializer(serializers.Serializer):
    image = serializers.ImageField()
