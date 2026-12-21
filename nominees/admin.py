from django.contrib import admin

from .models import ImageDetails, MomentDetails, Nominee, NomineeType, PersonDetails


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


class ImageDetailsInline(admin.StackedInline):
    model = ImageDetails
    fk_name = 'nominee'
    can_delete = False
    min_num = 1
    max_num = 1


DETAIL_INLINES = {
    NomineeType.PERSON: PersonDetailsInline,
    NomineeType.MOMENT: MomentDetailsInline,
    NomineeType.IMAGE: ImageDetailsInline,
}


@admin.register(Nominee)
class NomineeAdmin(admin.ModelAdmin):
    list_display = ('name', 'type')
    search_fields = ('name',)
    list_filter = ('type',)

    def get_inline_instances(self, request, obj=None):
        if obj is None or obj.type not in DETAIL_INLINES:
            return []
        return [DETAIL_INLINES[obj.type](self.model, self.admin_site)]
