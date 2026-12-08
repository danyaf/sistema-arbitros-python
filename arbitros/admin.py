from decimal import Decimal

from django import forms
from django.contrib import admin, messages
from django.contrib.auth.models import User
from django.db.models import DecimalField, F, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.template.response import TemplateResponse
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Arbitro, Cargo, Pago

DEC = DecimalField(max_digits=12, decimal_places=2)
CERO = Value(Decimal("0"), output_field=DEC)
UN_CENTAVO = Decimal("0.01")


class AsignarCargoForm(forms.Form):
    concepto = forms.CharField(
        label="Concepto", max_length=100,
        help_text="Ejemplo: Mensualidad enero 2027. Incluye el mes o periodo en el nombre.",
    )
    monto = forms.DecimalField(
        label="Monto", max_digits=10, decimal_places=2, min_value=UN_CENTAVO,
    )
    fecha_limite = forms.DateField(
        label="Fecha límite", required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )


class EstatusPagoFilter(admin.SimpleListFilter):
    title = "estatus de pago"
    parameter_name = "estatus_pago"

    def lookups(self, request, model_admin):
        return [
            ("pendiente", "Pendiente (debe)"),
            ("pagado", "Pagado (al corriente)"),
            ("sin_cargos", "Sin cargos"),
        ]

    def queryset(self, request, queryset):
        if self.value() == "pendiente":
            return queryset.filter(saldo_sum__gte=UN_CENTAVO)
        if self.value() == "pagado":
            return queryset.filter(cargos_sum__gt=0, saldo_sum__lt=UN_CENTAVO)
        if self.value() == "sin_cargos":
            return queryset.filter(cargos_sum__lte=0)
        return queryset


class CargoInline(admin.TabularInline):
    """Permite agregar cargos desde la ficha del propio árbitro."""
    model = Cargo
    extra = 1
    fields = ("concepto", "monto", "fecha_limite")


@admin.register(Arbitro)
class ArbitroAdmin(admin.ModelAdmin):
    list_display = (
        "codigo", "nombre", "apellido_paterno", "apellido_materno",
        "curp", "asociacion", "cargos_total", "pagado", "debe", "estatus_pago",
    )
    search_fields = ("codigo", "nombre", "apellido_paterno", "curp")
    list_filter = (EstatusPagoFilter, "asociacion", "sexo")
    inlines = [CargoInline]
    actions = ["asignar_cargo"]

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))
        if obj is not None:          # árbitro ya existente: el usuario queda bloqueado
            readonly.append("usuario")
        return readonly

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        # Solo existe el campo al crear; ahí se ofrecen únicamente usuarios sin ficha
        if "usuario" in form.base_fields:
            form.base_fields["usuario"].queryset = (
                User.objects.filter(arbitro__isnull=True).order_by("username")
            )
        return form

    def get_queryset(self, request):
        # Calcula los totales en la propia consulta (rápido, aunque haya muchos árbitros)
        cargos = (
            Cargo.objects.filter(arbitro=OuterRef("pk"))
            .order_by().values("arbitro").annotate(t=Sum("monto")).values("t")
        )
        pagado = (
            Pago.objects.filter(cargo__arbitro=OuterRef("pk"), estatus=Pago.APROBADO)
            .order_by().values("cargo__arbitro").annotate(t=Sum("monto")).values("t")
        )
        return (
            super().get_queryset(request)
            .annotate(
                cargos_sum=Coalesce(Subquery(cargos, output_field=DEC), CERO, output_field=DEC),
                pagado_sum=Coalesce(Subquery(pagado, output_field=DEC), CERO, output_field=DEC),
            )
            .annotate(saldo_sum=F("cargos_sum") - F("pagado_sum"))
        )

    @admin.display(description="Cargos", ordering="cargos_sum")
    def cargos_total(self, obj):
        return f"${obj.cargos_sum:,.2f}"

    @admin.display(description="Pagado", ordering="pagado_sum")
    def pagado(self, obj):
        return f"${obj.pagado_sum:,.2f}"

    @admin.display(description="Debe", ordering="saldo_sum")
    def debe(self, obj):
        return f"${obj.saldo_sum:,.2f}"

    @admin.display(description="Estatus", ordering="saldo_sum")
    def estatus_pago(self, obj):
        if obj.cargos_sum <= 0:
            return "⚪ Sin cargos"
        if obj.saldo_sum >= UN_CENTAVO:
            return "🔴 Pendiente"
        return "🟢 Pagado"

    @admin.action(description="Asignar un cargo a los árbitros seleccionados")
    def asignar_cargo(self, request, queryset):
        if "aplicar" in request.POST:
            form = AsignarCargoForm(request.POST)
            if form.is_valid():
                datos = form.cleaned_data
                ids = list(queryset.values_list("pk", flat=True))

                # Evita duplicar: se omiten los que ya tienen un cargo con ese mismo concepto
                ya_lo_tienen = set(
                    Cargo.objects.filter(arbitro_id__in=ids, concepto__iexact=datos["concepto"])
                    .values_list("arbitro_id", flat=True)
                )
                nuevos = [
                    Cargo(
                        arbitro_id=pk,
                        concepto=datos["concepto"],
                        monto=datos["monto"],
                        fecha_limite=datos["fecha_limite"],
                    )
                    for pk in ids if pk not in ya_lo_tienen
                ]
                Cargo.objects.bulk_create(nuevos)

                self.message_user(
                    request,
                    f"Se asignó «{datos['concepto']}» a {len(nuevos)} árbitro(s).",
                    messages.SUCCESS,
                )
                if ya_lo_tienen:
                    self.message_user(
                        request,
                        f"{len(ya_lo_tienen)} árbitro(s) ya tenían ese concepto y se omitieron.",
                        messages.WARNING,
                    )
                return None  # vuelve a la lista
        else:
            form = AsignarCargoForm()

        contexto = {
            **self.admin_site.each_context(request),
            "title": "Asignar cargo",
            "form": form,
            "arbitros": queryset,
            "opts": self.model._meta,
        }
        return TemplateResponse(request, "arbitros/asignar_cargo.html", contexto)


@admin.register(Cargo)
class CargoAdmin(admin.ModelAdmin):
    list_display = ("arbitro", "concepto", "monto", "pagado_ok", "saldo_pend", "fecha_limite")
    list_filter = ("concepto", "fecha_limite")
    search_fields = ("arbitro__nombre", "arbitro__apellido_paterno", "concepto")
    autocomplete_fields = ("arbitro",)
    list_select_related = ("arbitro",)

    @admin.display(description="Pagado")
    def pagado_ok(self, obj):
        return f"${obj.pagado:,.2f}"

    @admin.display(description="Falta")
    def saldo_pend(self, obj):
        return f"${obj.saldo:,.2f}"


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ("arbitro", "cargo", "monto", "fecha_pago", "estatus", "fecha_subida")
    list_filter = ("estatus", "fecha_pago")
    search_fields = ("cargo__arbitro__nombre", "cargo__arbitro__apellido_paterno", "cargo__concepto")
    list_select_related = ("cargo__arbitro",)
    actions = ["aprobar", "rechazar"]

    @admin.display(description="Árbitro")
    def arbitro(self, obj):
        return obj.cargo.arbitro

    @admin.action(description="Marcar como aprobados")
    def aprobar(self, request, queryset):
        n = queryset.update(estatus=Pago.APROBADO, motivo_rechazo="")
        self.message_user(request, f"{n} pago(s) aprobado(s).")

    @admin.action(description="Marcar como rechazados")
    def rechazar(self, request, queryset):
        n = queryset.update(estatus=Pago.RECHAZADO)
        self.message_user(request, f"{n} pago(s) rechazado(s). Puedes escribir el motivo abriendo cada pago.")

admin.site.unregister(User)
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Muestra solo usuarios sin ficha de árbitro (administración)."""

    def get_queryset(self, request):
        return super().get_queryset(request).filter(arbitro__isnull=True)

admin.site.site_header = "Sistema de Árbitros"
admin.site.site_title = "Sistema de Árbitros"
admin.site.index_title = "Panel de administración"