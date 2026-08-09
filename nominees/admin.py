from django.contrib import admin

from .models import MomentDetails, Nominee, NomineeImage, NomineeType, PersonDetails


class NomineeImageInline(admin.TabularInline):
    model = NomineeImage
    extra = 1


class PersonDetailsInline(admin.StackedInline):
    model = PersonDetails
    can_delete = False
    min_num = 1
    max_num = 1


class MomentDetailsInline(admin.StackedInline):
    model = MomentDetails
    fk_name = 'nominee'
    can_delete = False
    min_num = 1
    max_num = 1


DETAIL_INLINES = {
    NomineeType.PERSON: PersonDetailsInline,
    NomineeType.MOMENT: MomentDetailsInline,
}


@admin.register(Nominee)
class NomineeAdmin(admin.ModelAdmin):
    list_display = ('name', 'type')
    search_fields = ('name',)
    list_filter = ('type',)

    def get_inline_instances(self, request, obj=None):
        inline_classes = [NomineeImageInline]

        if obj is not None and obj.type in DETAIL_INLINES:
            inline_classes.append(DETAIL_INLINES[obj.type])

        return [inline_class(self.model, self.admin_site) for inline_class in inline_classes]
