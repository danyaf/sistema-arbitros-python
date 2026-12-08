from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import PagoForm, RegistroArbitroForm
from .models import Pago


def registro(request):
    if request.method == "POST":
        form = RegistroArbitroForm(request.POST, request.FILES, label_suffix="")
        if form.is_valid():
            form.save()
            return redirect("registro_exitoso")
    else:
        form = RegistroArbitroForm(label_suffix="")
    return render(request, "arbitros/registro.html", {"form": form})


def registro_exitoso(request):
    return render(request, "arbitros/registro_exitoso.html")


@login_required
def cuenta(request):
    arbitro = getattr(request.user, "arbitro", None)
    cargos = []
    pagos = []
    if arbitro:
        cargos = arbitro.cargos.all()
        pagos = (
            Pago.objects.filter(cargo__arbitro=arbitro)
            .select_related("cargo")
            .order_by("-fecha_subida")
        )
    return render(request, "arbitros/cuenta.html", {
        "arbitro": arbitro, "cargos": cargos, "pagos": pagos,
    })


@login_required
def subir_pago(request):
    arbitro = getattr(request.user, "arbitro", None)
    if arbitro is None:
        return redirect("cuenta")

    if request.method == "POST":
        form = PagoForm(request.POST, request.FILES, arbitro=arbitro, label_suffix="")
        if form.is_valid():
            form.save()
            messages.success(request, "Tu pago se envió y está pendiente de revisión.")
            return redirect("cuenta")
    else:
        form = PagoForm(arbitro=arbitro, label_suffix="")
    return render(request, "arbitros/subir_pago.html", {"form": form})