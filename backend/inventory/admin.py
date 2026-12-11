from django.contrib import admin

from .models import Lot, InventoryMovement


class InventoryMovementInline(admin.TabularInline):
    model = InventoryMovement
    extra = 0


@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    inlines = [InventoryMovementInline]
