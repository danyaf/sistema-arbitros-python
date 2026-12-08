from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from .models import Arbitro, Pago


class RegistroArbitroForm(forms.ModelForm):
    # Campos de la cuenta (no son del modelo Arbitro)
    username = forms.CharField(label="Usuario", max_length=150)
    password1 = forms.CharField(label="Contraseña", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmar contraseña", widget=forms.PasswordInput)

    acepto_aviso = forms.BooleanField(
        label="He leído y acepto el Aviso de Privacidad y la declaración",
        required=True,
    )

    class Meta:
        model = Arbitro
        fields = [
            "codigo", "nombre", "apellido_paterno", "apellido_materno", "curp",
            "tutor_nombre", "tutor_apellido_paterno", "tutor_apellido_materno",
            "lugar_nacimiento", "fecha_nacimiento", "sexo", "correo", "telefono",
            "asociacion", "colegio_arbitros", "foto", "acta_nacimiento", "acepto_aviso",
        ]
        widgets = {
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}),
            "foto": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "acta_nacimiento": forms.ClearableFileInput(attrs={"accept": "application/pdf"}),
        }

    def clean_curp(self):
        # Quita espacios y la pasa a mayúsculas, sin rechazar a nadie
        return self.cleaned_data["curp"].strip().upper()

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Ese usuario ya existe. Elige otro.")
        return username

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        if p1 and p2:
            if p1 != p2:
                self.add_error("password2", "Las contraseñas no coinciden.")
            else:
                try:
                    validate_password(p1)
                except forms.ValidationError as error:
                    self.add_error("password1", error)
        return cleaned

    def save(self, commit=True):
        # Crea el usuario y el árbitro juntos: o se guardan los dos o ninguno
        with transaction.atomic():
            usuario = User.objects.create_user(
                username=self.cleaned_data["username"],
                password=self.cleaned_data["password1"],
                email=self.cleaned_data["correo"],
            )
            arbitro = super().save(commit=False)
            arbitro.usuario = usuario
            if commit:
                arbitro.save()
        return arbitro

class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ["cargo", "monto", "fecha_pago", "comprobante"]
        widgets = {
            "fecha_pago": forms.DateInput(attrs={"type": "date"}),
            "comprobante": forms.ClearableFileInput(attrs={"accept": "application/pdf,image/*"}),
        }

    def __init__(self, *args, arbitro, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo puede elegir sus propios cargos
        self.fields["cargo"].queryset = arbitro.cargos.all()
        self.fields["cargo"].label = "Concepto que estás pagando"

    def clean_monto(self):
        monto = self.cleaned_data["monto"]
        if monto <= 0:
            raise forms.ValidationError("El monto debe ser mayor a cero.")
        return monto

    def clean_comprobante(self):
        archivo = self.cleaned_data["comprobante"]
        if archivo.size > 5 * 1024 * 1024:
            raise forms.ValidationError("El archivo no debe pasar de 5 MB.")
        return archivo

    def clean(self):
        cleaned = super().clean()
        cargo = cleaned.get("cargo")
        monto = cleaned.get("monto")
        if cargo and monto:
            disponible = cargo.monto - cargo.comprometido
            if monto > disponible:
                self.add_error(
                    "monto",
                    f"El monto excede lo que falta por pagar de este concepto (${disponible:,.2f}).",
                )
        return cleaned
        