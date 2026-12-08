from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from django.db import models, transaction
from django.db.models import Sum
from django.db.models.signals import post_delete
from django.dispatch import receiver


def _suma(queryset):
    """Suma el campo monto de un conjunto de registros (0 si no hay)."""
    return queryset.aggregate(total=Sum("monto"))["total"] or Decimal("0")


class Arbitro(models.Model):
    SEXOS = [("M", "Masculino"), ("F", "Femenino")]

    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    codigo = models.CharField("Código de árbitro", max_length=30)

    nombre = models.CharField(max_length=100)
    apellido_paterno = models.CharField(max_length=100)
    apellido_materno = models.CharField(max_length=100, blank=True)

    curp = models.CharField("CURP", max_length=18, unique=True)

    tutor_nombre = models.CharField("Nombre del padre/madre", max_length=100)
    tutor_apellido_paterno = models.CharField("Apellido paterno del padre/madre", max_length=100)
    tutor_apellido_materno = models.CharField("Apellido materno del padre/madre", max_length=100, blank=True)

    lugar_nacimiento = models.CharField(max_length=150)
    fecha_nacimiento = models.DateField()
    sexo = models.CharField(max_length=1, choices=SEXOS)
    correo = models.EmailField()
    telefono = models.CharField(max_length=15)
    asociacion = models.CharField("Asociación", max_length=100)
    colegio_arbitros = models.CharField("Colegio de árbitros", max_length=100, blank=True)

    foto = models.ImageField(upload_to="fotos/")
    acta_nacimiento = models.FileField(
        "Acta de nacimiento (PDF)",
        upload_to="actas/",
        validators=[FileExtensionValidator(["pdf"])],
    )

    acepto_aviso = models.BooleanField("Aceptó el aviso de privacidad", default=False)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nombre} {self.apellido_paterno} ({self.codigo})"

    @property
    def total_cargos(self):
        return _suma(self.cargos.all())

    @property
    def total_pagado(self):
        return _suma(Pago.objects.filter(cargo__arbitro=self, estatus=Pago.APROBADO))

    @property
    def saldo(self):
        return self.total_cargos - self.total_pagado


class Cargo(models.Model):
    """Lo que el árbitro debe pagar (lo define el administrador)."""
    arbitro = models.ForeignKey(Arbitro, on_delete=models.CASCADE, related_name="cargos")
    concepto = models.CharField(max_length=100)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_limite = models.DateField("Fecha límite", null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_creacion"]

    def __str__(self):
        return f"{self.concepto} (${self.monto})"

    @property
    def pagado(self):
        """Solo pagos aprobados."""
        return _suma(self.pagos.filter(estatus=Pago.APROBADO))

    @property
    def comprometido(self):
        """Pagos aprobados + pendientes (los rechazados no cuentan)."""
        return _suma(self.pagos.exclude(estatus=Pago.RECHAZADO))

    @property
    def saldo(self):
        return self.monto - self.pagado

    @property
    def liquidado(self):
        return self.saldo <= 0


class Pago(models.Model):
    """Lo que el árbitro reporta haber pagado (el administrador lo aprueba)."""
    PENDIENTE, APROBADO, RECHAZADO = "P", "A", "R"
    ESTATUS = [
        (PENDIENTE, "Pendiente"),
        (APROBADO, "Aprobado"),
        (RECHAZADO, "Rechazado"),
    ]

    cargo = models.ForeignKey(Cargo, on_delete=models.CASCADE, related_name="pagos")
    monto = models.DecimalField("Monto pagado", max_digits=10, decimal_places=2)
    fecha_pago = models.DateField("Fecha del pago")
    comprobante = models.FileField(
        "Comprobante (PDF o imagen)",
        upload_to="comprobantes/",
        validators=[FileExtensionValidator(["pdf", "jpg", "jpeg", "png"])],
    )
    estatus = models.CharField(max_length=1, choices=ESTATUS, default=PENDIENTE)
    motivo_rechazo = models.CharField(max_length=200, blank=True)
    fecha_subida = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_subida"]

    def __str__(self):
        return f"${self.monto} - {self.get_estatus_display()}"


# ---------------------------------------------------------------------------
# Limpieza al eliminar: usuario y archivos
# ---------------------------------------------------------------------------

@receiver(post_delete, sender=Arbitro)
def borrar_usuario_del_arbitro(sender, instance, **kwargs):
    """Al eliminar un árbitro, elimina también su usuario (salvo cuentas de administración)."""
    usuario = User.objects.filter(pk=instance.usuario_id).first()
    if usuario and not usuario.is_staff and not usuario.is_superuser:
        usuario.delete()


def _borrar_archivo(campo):
    """Borra un archivo del disco, pero solo después de confirmar el borrado en la base de datos."""
    if campo and campo.name:
        almacenamiento, nombre = campo.storage, campo.name
        transaction.on_commit(lambda: almacenamiento.delete(nombre))


@receiver(post_delete, sender=Arbitro)
def borrar_archivos_del_arbitro(sender, instance, **kwargs):
    _borrar_archivo(instance.foto)
    _borrar_archivo(instance.acta_nacimiento)


@receiver(post_delete, sender=Pago)
def borrar_comprobante_del_pago(sender, instance, **kwargs):
    _borrar_archivo(instance.comprobante)