from django.db import models

class Imagenes(models.Model):
    nombre = models.CharField(max_length=100)
    Imagen = models.CharField(max_length=255)
    
    def __str__(self):
        return self.nombre
    

class Log(models.Model):
    id_log = models.AutoField(primary_key=True)
    timestamp = models.DateField()
    accion = models.CharField(max_length=255)
    tabla_afectada = models.CharField(max_length=50)
    id_factor_afectado = models.CharField(max_length=50)  # ← agregado max_length
    id_usuario = models.ForeignKey('Usuarios', on_delete=models.PROTECT)

    def __str__(self):
        return str(self.id_log)
    
    
class Usuarios(models.Model): 
    id_usuario = models.AutoField(primary_key=True)
    nombre_usuario = models.CharField(max_length=50)
    apellido_usuario = models.CharField(max_length=50)
    email = models.EmailField(max_length=100)
    usuario_login = models.CharField(max_length=50)
    password = models.CharField(max_length=255)
    activo = models.BooleanField(default=True)
    block = models.BooleanField(default=False)
    id_rol = models.ForeignKey('Roles', on_delete=models.PROTECT)

    def __str__(self):
        return str(self.id_usuario)


class Roles(models.Model):
    id_rol = models.CharField(max_length=20, primary_key=True, unique=True)  # ← agregado max_length
    nombre_rol = models.CharField(max_length=50)

    def __str__(self):
        return self.id_rol
    

class Calificacion_tributaria(models.Model):
    id_calificacion = models.AutoField(primary_key=True)
    ejercicio_fiscal = models.IntegerField()
    instrumento = models.CharField(max_length=50)
    fecha_pago = models.DateField()
    secuencia_evento = models.IntegerField()
    descripcion = models.CharField(max_length=100)
    acogida_isfut = models.CharField(max_length=15, null=True, blank=True)
    dividendo = models.IntegerField()
    valor_historico = models.FloatField(max_length=8)
    factor_actualizacion = models.IntegerField()
    id_mercado = models.ForeignKey('Mercado', on_delete=models.PROTECT)
    id_factores = models.ForeignKey('Factores', on_delete=models.PROTECT, null=True, blank=True)
    id_usuario = models.ForeignKey('Usuarios', on_delete=models.PROTECT)
    id_cliente = models.ForeignKey('Clientes', on_delete=models.PROTECT)

    def __str__(self):
        return str(self.id_calificacion)
    

class Mercado(models.Model):
    id_mercado = models.CharField(max_length=20, primary_key=True, unique=True)  # ← agregado max_length
    nombre_mercado = models.CharField(max_length=100)

    def __str__(self):
        return self.id_mercado
    

class Clientes(models.Model):
    id_cliente = models.AutoField(primary_key=True)
    rut_cliente = models.CharField(max_length=20)
    nombre_cliente = models.CharField(max_length=200)
    tipo_cliente = models.CharField(max_length=50)

    def __str__(self):
        return str(self.id_cliente)
    

class Factores(models.Model):
    id_factores = models.AutoField(primary_key=True)
    F08 = models.FloatField(max_length=8)
    F09 = models.FloatField(max_length=8)
    F10 = models.FloatField(max_length=8)
    F11 = models.FloatField(max_length=8)
    F12 = models.FloatField(max_length=8)
    F13 = models.FloatField(max_length=8)
    F14 = models.FloatField(max_length=8)
    F15 = models.FloatField(max_length=8)
    F16 = models.FloatField(max_length=8)
    F17 = models.FloatField(max_length=8)
    F18 = models.FloatField(max_length=8)
    F19 = models.FloatField(max_length=8)
    F20 = models.FloatField(max_length=8)
    F21 = models.FloatField(max_length=8)
    F22 = models.FloatField(max_length=8)
    F23 = models.FloatField(max_length=8)
    F24 = models.FloatField(max_length=8)
    F25 = models.FloatField(max_length=8)
    F26 = models.FloatField(max_length=8)
    F27 = models.FloatField(max_length=8)
    F28 = models.FloatField(max_length=8)
    F29 = models.FloatField(max_length=8)
    F30 = models.FloatField(max_length=8)
    F31 = models.FloatField(max_length=8)
    F32 = models.FloatField(max_length=8)
    F33 = models.FloatField(max_length=8)
    F34 = models.FloatField(max_length=8)
    F35 = models.FloatField(max_length=8)
    F36 = models.FloatField(max_length=8)
    F37 = models.FloatField(max_length=8)

    def __str__(self):
        return str(self.id_factores)
