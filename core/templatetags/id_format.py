from django import template

register = template.Library()

DAY_NAMES = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
MONTH_NAMES = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]
MONTH_NAMES_SHORT = [
    "", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
]


@register.filter
def hari_id(value):
    if not value:
        return ""
    return DAY_NAMES[value.weekday()]


@register.filter
def tanggal_id(value):
    if not value:
        return ""
    return f"{value.day} {MONTH_NAMES_SHORT[value.month]}"


@register.filter
def tanggal_lengkap_id(value):
    if not value:
        return ""
    return f"{value.day} {MONTH_NAMES[value.month]} {value.year}"


@register.filter
def bulan_id(value):
    return MONTH_NAMES[int(value)]


@register.filter
def jam(value):
    if not value:
        return "--:--"
    return value.strftime("%H:%M")
