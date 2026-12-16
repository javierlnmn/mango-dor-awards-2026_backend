from django import forms
from django.contrib import admin

from nominees.models import Nominee, NomineeType
from voting.models import Vote

from .models import Category


class VoteInline(admin.TabularInline):
    model = Vote
    extra = 1


class CategoryAdminForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if 'nominees' in self.fields and self.instance.pk and self.instance.nominee_type:
            self.fields['nominees'].queryset = Nominee.objects.filter(type=self.instance.nominee_type)

    def clean(self):
        cleaned_data = super().clean()

        nominee_type = cleaned_data.get('nominee_type')
        nominees = cleaned_data.get('nominees')

        if nominee_type and nominees:
            wrong_type = [nominee.name for nominee in nominees if nominee.type != nominee_type]
            if wrong_type:
                label = NomineeType(nominee_type).label
                raise forms.ValidationError({'nominees': f'No son de tipo {label}: {", ".join(wrong_type)}.'})

        return cleaned_data


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    form = CategoryAdminForm
    list_display = ('name', 'code', 'nominee_type', 'voting_status', 'display_order')
    search_fields = ('name', 'code')
    list_filter = ('nominee_type', 'voting_status')
    filter_horizontal = ('nominees',)

    inlines = [VoteInline]

    prepopulated_fields = {'slug': ('name',)}
