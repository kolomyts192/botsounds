from django.contrib import admin

from .users import UserAdmin
from .tickets import TicketAdmin  # Импортируем для регистрации через декоратор
from .devices import (
    DeviceAdmin,
    HotKeyAdmin,
    ModelDeviceAdmin,
    TagAdmin,
    CategoryAdmin
)
from .drum_patterns import (
    TomAdmin,
    StyleTomAdmin,
    PatternAdmin
)
from .subscription import SubscriptionPlanAdmin
from .settings import SettingsAdmin  # Импортируем для регистрации через декоратор
from panel.models import (
    User,
    Device,
    HotKey,
    ModelDevice,
    Tag,
    Category,
    Tom,
    StyleTom,
    Pattern,
    SubscriptionPlan
)

admin.site.register(User, UserAdmin)
# Ticket регистрируется через @admin.register в tickets.py
admin.site.register(Tag, TagAdmin)
admin.site.register(Category, CategoryAdmin)
admin.site.register(ModelDevice, ModelDeviceAdmin)
admin.site.register(HotKey, HotKeyAdmin)
admin.site.register(Device, DeviceAdmin)
admin.site.register(Tom, TomAdmin)
admin.site.register(StyleTom, StyleTomAdmin)
admin.site.register(Pattern, PatternAdmin)
admin.site.register(SubscriptionPlan, SubscriptionPlanAdmin)