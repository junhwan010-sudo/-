from django.contrib import admin

from .models import Round, Ticket, WinningNumber


@admin.register(Round)
class RoundAdmin(admin.ModelAdmin):
    list_display = ('round_no', 'draw_date', 'status', 'created_at')
    list_filter = ('status',)
    ordering = ('-round_no',)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'round', 'user', 'numbers_str', 'method',
                    'price', 'purchased_at')
    list_filter = ('method', 'round')
    search_fields = ('user__username',)


@admin.register(WinningNumber)
class WinningNumberAdmin(admin.ModelAdmin):
    list_display = ('round', 'numbers_str', 'bonus', 'drawn_at')
