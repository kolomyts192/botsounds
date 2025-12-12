from django.db.models import (
    Model,
    CharField,
    ForeignKey,
    CASCADE,
    ImageField,
    ManyToManyField,
    OneToOneField,
    TextField,
    FileField,
    IntegerField
)


import os


class Device(Model):
    name = CharField(
        max_length=32,
        null=True,
        blank=True,
    )
    order = IntegerField(
        default=0,
        help_text="Порядок отображения в пагинации (меньше = выше)"
    )

    def __str__(self) -> str:
        return f'{self.name}'

    class Meta:
        db_table = 'devices'
        ordering = ['order', 'id']


def device_context_pdf_path(instance, filename):
    return os.path.join('device_contexts', f'model_device_{instance.id}', filename)


class ModelDevice(Model):
    device = ForeignKey(Device, on_delete=CASCADE)
    name = CharField(
        max_length=32,
        null=True,
        blank=True,
    )
    device_context_pdf = FileField(
        upload_to=device_context_pdf_path,
        null=True,
        blank=True,
        help_text="PDF файл с контекстом устройства для ИИ чата. Если не загружен, будет автоматически сгенерирован из горячих клавиш."
    )
    order = IntegerField(
        default=0,
        help_text="Порядок отображения в пагинации (меньше = выше)"
    )
    
    def __str__(self) -> str:
        return f'{self.name}'

    class Meta:
        db_table = 'model_devices'
        ordering = ['order', 'id']


def hotkey_photo_path(instance, filename):
    return os.path.join('hotkeys', f'model_device_{instance.model_device_id}', filename)


class Tag(Model):
    name = CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'tags'


class Category(Model):
    name = CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'categories'


class HotKey(Model):
    model_device = ForeignKey(ModelDevice, on_delete=CASCADE)
    photo_path = ImageField(
        upload_to=hotkey_photo_path,
        null=True,
        blank=True,
    )
    name_id = CharField(
        max_length=32,
        null=True,
        blank=True,
    )
    name = CharField(
        max_length=32,
        null=True,
        blank=True,
    )
    combination = CharField(
        max_length=100,
        null=True,
        blank=True,
    )
    mode = CharField(
        max_length=32,
        null=True,
        blank=True,
    )
    description_ru = TextField(
        max_length=2000,
        null=True,
        blank=True,
    )
    description_en = TextField(
        max_length=2000,
        null=True,
        blank=True,
    )
    info_ru = TextField(
        max_length=1000,
        null=True,
        blank=True,
    )
    info_en = TextField(
        max_length=1000,
        null=True,
        blank=True,
    )
    order = IntegerField(
        default=0,
        help_text="Порядок отображения в пагинации (меньше = выше)"
    )
    tags = ManyToManyField(Tag, blank=True, related_name='hotkeys')
    category = OneToOneField(Category, blank=True, related_name='hotkeys', on_delete=CASCADE, null=True)
    
    @property
    def tag_names(self) -> list[str]:
        return [tag.name for tag in self.tags.all()]

    @property
    def category_name(self) -> str | None:
        return self.category.name if self.category else None
    
    class Meta:
        ordering = ['order', 'id']