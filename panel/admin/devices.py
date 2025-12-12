from django.contrib import admin


class DeviceAdmin(admin.ModelAdmin):
    list_display = ('name', 'order',)
    list_filter = ()
    search_fields = ('name',)
    list_editable = ('order',)
    list_per_page = 30
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': ('name', 'order')}),
    )


class ModelDeviceAdmin(admin.ModelAdmin):
    list_display = ('name', 'device', 'order',)
    list_filter = ('device',)
    search_fields = ('name',)
    list_editable = ('order',)
    list_per_page = 30
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': ('name', 'device', 'order')}),
        ('Контекст для ИИ', {
            'fields': ('device_context_pdf',),
            'description': 'PDF файл с контекстом устройства для ИИ чата. Если не загружен, будет автоматически сгенерирован из горячих клавиш.'
        }),
    )


class TagAdmin(admin.ModelAdmin):
    list_display = ('name',)
    list_filter = ()
    search_fields = ('name',)
    list_editable = ()
    list_per_page = 30
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': ('name',)}),
    )


class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)
    list_filter = ()
    search_fields = ('name',)
    list_editable = ()
    list_per_page = 30
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': ('name',)}),
    )


class HotKeyAdmin(admin.ModelAdmin):
    list_display = ('name_id', 'name', 'mode', 'model_device', 'order',)
    list_filter = ('model_device', 'mode')
    search_fields = ('name', 'name_id', 'combination')
    list_editable = ('order',)
    list_per_page = 30
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': (
            'model_device',
        )}),
        ('⚙️ Настройки', {'fields': (
            'name_id',
            'name',
            'mode',
            'combination',
            'description_ru',
            'description_en',
            'info_ru',
            'info_en',
            'order',
            'tags',
            'category',
            'photo_path',
        )}),
    )