from django.db.models import (
    Model,
    CharField,
    ForeignKey,
    CASCADE,
    TextField,
    ImageField,
    IntegerField
)
import os


class Tom(Model):
    name = CharField(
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
    focus = CharField(
        max_length=1000,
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
        db_table = 'toms'
        ordering = ['order', 'id']


class StyleTom(Model):
    tom = ForeignKey(Tom, on_delete=CASCADE)
    name = CharField(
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
    order = IntegerField(
        default=0,
        help_text="Порядок отображения в пагинации (меньше = выше)"
    )
    
    def __str__(self) -> str:
        return f'{self.name}'
    
    class Meta:
        db_table = 'styles'
        ordering = ['order', 'id']


def pattern_photo_path(instance, filename):
    return os.path.join('drum_patterns', 'patterns', f'pattern_{instance.id}', filename)


class Pattern(Model):
    style_tom = ForeignKey(StyleTom, on_delete=CASCADE)
    name = CharField(
        max_length=100,
        null=True,
        blank=True,
    )
    step_sequence = TextField(
        max_length=1000,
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
    link_download = CharField(
        max_length=3000,
        null=True,
        blank=True,
    )
    example_link = CharField(
        max_length=3000,
        null=True,
        blank=True,
        help_text="Ссылка на пример для прослушивания"
    )
    window_sequence = TextField(
        max_length=2000,
        null=True,
        blank=True,
    )
    photo_path = ImageField(
        upload_to=pattern_photo_path,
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
        db_table = 'styles_tom'
        ordering = ['order', 'id']