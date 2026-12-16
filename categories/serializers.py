from django.db.models import Max
from rest_framework import serializers

from nominees.models import Nominee
from nominees.serializers import NomineeSerializer

from .models import Category


class CategorySerializer(serializers.ModelSerializer):
    nominees = NomineeSerializer(many=True, read_only=True)
    thumbnail = serializers.ImageField(read_only=True)

    class Meta:
        model = Category
        fields = '__all__'


class CategoryWriteSerializer(serializers.ModelSerializer):
    nominees = serializers.PrimaryKeyRelatedField(many=True, queryset=Nominee.objects.all())

    class Meta:
        model = Category
        fields = ('code', 'name', 'nominee_type', 'description', 'nominees')

    def validate(self, attrs):
        if self.instance:
            self.instance.ensure_editable()
        nominee_type = attrs.get('nominee_type', getattr(self.instance, 'nominee_type', None))
        nominees = attrs.get('nominees', [])
        mismatched_names = [nominee.name for nominee in nominees if nominee.type != nominee_type]
        if mismatched_names:
            mismatched_list = ', '.join(mismatched_names)
            raise serializers.ValidationError(
                {'nominees': f'Estos nominados no son del tipo de la categoría: {mismatched_list}.'}
            )
        return attrs

    def create(self, validated_data):
        last_display_order = Category.objects.aggregate(Max('display_order'))['display_order__max']
        validated_data['display_order'] = (last_display_order or 0) + 1
        return super().create(validated_data)

    def to_representation(self, instance):
        return CategorySerializer(instance, context=self.context).data


class CategoryOrderSerializer(serializers.Serializer):
    categories = serializers.ListField(child=serializers.IntegerField())


class CategoryImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('image',)
        extra_kwargs = {'image': {'required': True, 'allow_null': False}}

    def to_representation(self, instance):
        return CategorySerializer(instance, context=self.context).data
