from django.contrib import admin


class TomAdmin(admin.ModelAdmin):
    list_display = ('name', 'order',)
    list_filter = ()
    search_fields = ('name',)
    list_editable = ('order',)
    list_per_page = 30
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': ('name', 'description_ru', 'description_en', 'order')}),
    )


class StyleTomAdmin(admin.ModelAdmin):
    list_display = ('name', 'tom', 'order',)
    list_filter = ('tom',)
    search_fields = ('name',)
    list_editable = ('order',)
    list_per_page = 30
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': ('name', 'tom', 'description_ru', 'description_en', 'order')}),
    )


class PatternAdmin(admin.ModelAdmin):
    list_display = ('name', 'style_tom', 'order',)
    list_filter = ('style_tom',)
    search_fields = ('name', 'step_sequence', 'link_download',)
    list_editable = ('order',)
    list_per_page = 30
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': (
            'style_tom',
        )}),
        ('⚙️ Настройки', {'fields': (
            'name',
            'step_sequence',
            'description_ru',
            'description_en',
            'link_download',
            'example_link',
            'window_sequence',
            'photo_path',
            'order',
        )}),
    )