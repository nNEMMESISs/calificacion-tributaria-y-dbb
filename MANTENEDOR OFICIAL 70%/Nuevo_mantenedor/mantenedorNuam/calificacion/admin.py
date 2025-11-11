from django.contrib import admin
from .models import Imagenes, Usuarios, Roles, Calificacion_tributaria, Mercado, Clientes
from .forms import UsuarioForm


admin.site.register(Imagenes)
admin.site.register(Roles)
admin.site.register(Calificacion_tributaria)
admin.site.register(Mercado)
admin.site.register(Clientes)

@admin.register(Usuarios)
class UsuarioAdmin(admin.ModelAdmin):
    form = UsuarioForm
    list_display = ['id_usuario', 'nombre_usuario', 'apellido_usuario', 'email', 'id_rol', 'activo', 'block']
    ordering = ['id_usuario']