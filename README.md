Sistema de Árbitros
Sistema web desarrollado con Django para el registro y administración de árbitros deportivos, la asignación de cargos y el control de pagos.

--------------------------------------------------------------------------------------------------------------------------------------

Características

Para árbitros: 
Registro de usuario y datos personales.
Registro de CURP, asociación y colegio de árbitros.
Carga de fotografía y acta de nacimiento.
Consulta de cargos asignados.
Consulta de pagos enviados y su estatus.
Visualización del saldo pendiente.
Carga de comprobantes de pago en PDF o imágenes.

Para administradores
Administración de árbitros, cargos y pagos.
Asignación de cargos individuales o a varios árbitros.
Aprobar o rechazar pagos registrados.
Registro del motivo de rechazo.
Filtros por estatus, asociación y sexo.
Búsqueda por código, nombre, CURP y concepto.
Consulta de totales cargados, pagados y pendientes.

--------------------------------------------------------------------------------------------------------------------------------------

Tecnologías utilizadas

Python
Django
SQLite
HTML
CSS
Django Templates
Bootstrap o estilos personalizados

--------------------------------------------------------------------------------------------------------------------------------------

Requisitos previos

Python 3.10 o superior.
pip
Entorno virtual recomendado.

--------------------------------------------------------------------------------------------------------------------------------------

Instalación

Clonar el repositorio:
git clone https://github.com/usuario/sistema-arbitros.git
cd sistema-arbitros

2 Crear y activar un entorno virtual:
python -m venv venv
venv\Scripts\activate

3 Instalar Django:
pip install django

4 Ejecutar las migraciones:
python manage.py migrate

5 Crear un usuario administrador:
python manage.py createsuperuser

6 Iniciar el servidor:
python manage.py runserver

7 Abrir en el navegador:
http://127.0.0.1:8000/

8 El panel administrativo estará disponible en:
http://127.0.0.1:8000/admin/

--------------------------------------------------------------------------------------------------------------------------------------
Uso del sistema

Registro de árbitros
Los árbitros pueden registrarse desde:
http://127.0.0.1:8000/registro/

Después del inicio de sesión acceden a su cuenta para consultar cargos y registrar pagos.

Asignación de cargos
Desde el panel administrativo se pueden asignar cargos desde:

La ficha de un árbitro.
La acción masiva de selección de varios árbitros.
El registro directo de cargos.
Un cargo contiene:

Árbitro.
Concepto.
Monto.
Fecha límite opcional.
Registro de pagos
El árbitro debe indicar:

Concepto o cargo.
Monto pagado.
Fecha de pago.
Comprobante.
Los formatos permitidos son:

PDF
JPG
JPEG
PNG
El tamaño máximo recomendado del comprobante es de 5 MB.

Estados de pago
Los pagos pueden encontrarse en tres estados:

Pendiente: pago enviado y pendiente de revisión.
Aprobado: pago confirmado por el administrador.
Rechazado: pago no aceptado, con motivo opcional.

--------------------------------------------------------------------------------------------------------------------------------------

ESTRUCTURA DEL PROYECTO 

sistema-arbitros/
├── arbitros/
│   ├── migrations/
│   ├── static/
│   │   └── arbitros/
│   │       └── img/
│   ├── templates/
│   │   └── arbitros/
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── media/
│   ├── actas/
│   ├── comprobantes/
│   └── fotos/
├── db.sqlite3
└── manage.py

--------------------------------------------------------------------------------------------------------------------------------------

Modelos principales
Arbitro
Contiene la información personal y deportiva del árbitro:

Usuario vinculado.
Código.
Nombre completo.
CURP.
Datos del tutor.
Lugar y fecha de nacimiento.
Sexo.
Contacto.
Asociación y colegio.
Fotografía.
Acta de nacimiento.
Aviso de privacidad.
Cargo
Representa una cantidad que debe pagar el árbitro:

Concepto.
Monto.
Fecha límite.
Fecha de creación.
Pago
Representa el comprobante enviado por el árbitro:

Cargo relacionado.
Monto.
Fecha de pago.
Comprobante.
Estatus.
Motivo de rechazo

--------------------------------------------------------------------------------------------------------------------------------------
Autor
R.
