from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import check_password
from django.contrib.auth import authenticate, login
from .models import Imagenes, Usuarios, Calificacion_tributaria, Factores, Mercado, Clientes
from .forms import CargaFactorForm
from datetime import datetime
import pandas as pd
import math
import unicodedata


# ----------------- Helpers -----------------

def _parse_fecha_flexible(s: str):
    """
    Acepta: 'YYYY-MM-DD HH:MM:SS', 'YYYY-MM-DD', 'DD/MM/YYYY'
    Devuelve date o None si no es parseable.
    """
    if not s:
        return None
    s = str(s).strip()
    formatos = ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%d/%m/%Y']
    for f in formatos:
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            continue
    return None


def _norm_key(s: str) -> str:
    """
    Normaliza claves de Excel: minúsculas, sin tildes, sin espacios/guiones/underscores.
    'Valor Historico' -> 'valorhistorico', 'Fec_pago' -> 'fecpago'
    """
    if s is None:
        return ""
    s = str(s).strip().lower()
    s = ''.join(
        c for c in unicodedata.normalize('NFD', s)
        if unicodedata.category(c) != 'Mn'
    )
    for ch in [' ', '_', '-', '.']:
        s = s.replace(ch, '')
    return s


def _resolver_mercado(valor):
    """
    Acepta ID o nombre. Tolerante a 'Accion'/'Acciones', 'Renta Variable', etc.
    Estrategia:
      1) Alias normalizado -> nombre destino ('Acciones'/'Bonos')
      2) Buscar por PK exacta y PK normalizada
      3) Buscar por nombre exacto y por icontains
      4) Fallback: crear/asegurar M01/M02 si corresponde al alias
    """
    if valor is None:
        return None

    s = str(valor).strip()
    if not s:
        return None

    # limpia caracteres invisibles
    s = s.replace('\u200b', '')

    # normalización sin tildes, minúsculas, sin espacios/_,-
    import unicodedata
    def _norm_key_local(x: str) -> str:
        x = str(x).strip().lower()
        x = ''.join(c for c in unicodedata.normalize('NFD', x)
                    if unicodedata.category(c) != 'Mn')
        for ch in [' ', '_', '-', '.']:
            x = x.replace(ch, '')
        return x

    key = _norm_key_local(s)

    # -------- Alias destino (por nombre) --------
    alias_to_nombre = {
        'accion': 'Acciones',
        'acciones': 'Acciones',
        'rentavariable': 'Acciones',
        'equity': 'Acciones',

        'bono': 'Bonos',
        'bonos': 'Bonos',
        'rentafija': 'Bonos',
        'fixedincome': 'Bonos',
    }

    # Si es alias conocido, intenta por ese nombre primero
    if key in alias_to_nombre:
        destino = alias_to_nombre[key]
        m = Mercado.objects.filter(nombre_mercado__iexact=destino).first()
        if m:
            return m

    # -------- Búsquedas estándar --------
    # 1) PK exacta
    m = Mercado.objects.filter(pk=s).first()
    if m:
        return m

    # 2) PK normalizada (mayúsculas/sin espacios)
    m = Mercado.objects.filter(pk=s.replace(' ', '').upper()).first()
    if m:
        return m

    # 3) Nombre exacto
    m = Mercado.objects.filter(nombre_mercado__iexact=s).first()
    if m:
        return m

    # 4) Nombre contiene
    m = Mercado.objects.filter(nombre_mercado__icontains=s).first()
    if m:
        return m

    # -------- Fallback con autocreación controlada --------
    # Si venía un alias conocido, garantizamos M01/M02
    default_map = {
        'Acciones': ('M01', 'Acciones'),
        'Bonos':    ('M02', 'Bonos'),
    }
    if key in alias_to_nombre:
        destino = alias_to_nombre[key]
        pk_def, nombre_def = default_map[destino]

        # Si ya existe por nombre, devuélvelo
        m = Mercado.objects.filter(nombre_mercado__iexact=nombre_def).first()
        if m:
            return m

        # Si ya existe por PK, devuélvelo (y opcionalmente sincroniza nombre si quieres)
        m = Mercado.objects.filter(pk=pk_def).first()
        if m:
            # Si quieres, asegura nombre consistente:
            if m.nombre_mercado != nombre_def:
                m.nombre_mercado = nombre_def
                m.save(update_fields=['nombre_mercado'])
            return m

        # Si no existe ninguno, créalo:
        try:
            m = Mercado.objects.create(id_mercado=pk_def, nombre_mercado=nombre_def)
            return m
        except Exception:
            # Último intento por si hay restricciones raras en Oracle
            return Mercado.objects.filter(nombre_mercado__iexact=nombre_def).first()

    # Sin alias y sin coincidencias
    return None



# ----------------- Vistas -----------------

def index(request):
    context = {}
    imagenes = Imagenes.objects.all()

    try:
        imagen_superior = Imagenes.objects.get(id=1)
    except Imagenes.DoesNotExist:
        imagen_superior = None

    imagenes_restantes = imagenes.exclude(id=1)
    context['imagen_superior'] = imagen_superior
    context['imagenes_restantes'] = imagenes_restantes
    return render(request, "index.html", context)


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        if 'intentos_login' not in request.session:
            request.session['intentos_login'] = 0

        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.is_active:
                login(request, user)
                request.session['intentos_login'] = 0
                return redirect('/admin/')
            else:
                return redirect('admin_block')
        else:
            try:
                usuario = Usuarios.objects.get(usuario_login=username, activo=True)
                if usuario.block:
                    return redirect('user_block')
                elif check_password(password, usuario.password):
                    request.session['usuario_id'] = usuario.id_usuario
                    request.session['rol'] = usuario.id_rol_id
                    request.session['intentos_login'] = 0
                    if usuario.id_rol_id == "1AT":
                        return redirect('calificaciones')
                elif not request.user.is_authenticated:
                    request.session['intentos_login'] += 1
                    if request.session['intentos_login'] >= 3:
                        usuario.block = True
                        usuario.save()
                        return redirect('user_block')
                    else:
                        intento = request.session['intentos_login']
                        return render(request, 'login.html', {'error': f'Contraseña incorrecta. Intento {intento} de 3.'})
            except Usuarios.DoesNotExist:
                return render(request, 'login.html', {'error': 'Usuario no encontrado o inactivo'})
    return render(request, 'login.html')


def admin_block(request):
    return render(request, 'login.html', {'error': 'Cuenta de administrador bloqueada. Contacte al soporte.'})


def user_block(request):
    return render(request, 'login.html', {'error': 'Cuenta bloqueada. Contacte al administrador.'})


def calificaciones(request):
    context = {}
    calificaciones = Calificacion_tributaria.objects.all()
    context['calificaciones'] = calificaciones
    return render(request, 'calificaciones.html', context)


def logout_view(request):
    request.session.flush()
    return redirect('login')


def carga_factor(request):
    context = {}
    mostrar_modal = False
    initial_data = {}
    form = None
    error = None

    if request.method == 'POST':
        # --- Ramo: carga de archivo Excel ---
        if 'archivo_excel' in request.FILES:
            archivo = request.FILES['archivo_excel']
            mostrar_modal = True
            try:
                # Leer Excel (dos columnas clave/valor, saltando cabecera)
                df = pd.read_excel(archivo, header=None, skiprows=1)

                # Diccionario crudo y normalizado
                crudos = dict(zip(df[0], df[1]))
                datos = {}
                for k, v in crudos.items():
                    k_norm = _norm_key(k)
                    datos[k_norm] = v

                # Mapa de claves normalizadas -> campos del form
                map_norm = {
                    'ejercicio': 'ejercicio',
                    'mercado': 'mercado',
                    'instrumento': 'nemo',
                    'fecpago': 'fec_pago',
                    'seceve': 'sec_eve',
                    'descripcion': 'descripcion',
                    'dividendo': 'dividendo',
                    'valorhistorico': 'valor_historico',
                    'valor_historico': 'valor_historico',  # tolerancia
                    'factoractualizacion': 'factor_actualizacion',
                    'cliente': 'cliente',
                }

                # Copia cabeceras simples al initial_data (si existen)
                for k_norm, campo_form in map_norm.items():
                    if k_norm in datos and not pd.isna(datos[k_norm]):
                        initial_data[campo_form] = str(datos[k_norm]).strip()

                # Normaliza fecha para el input (yyyy-mm-dd)
                fec_raw = initial_data.get('fec_pago', '')
                fec_parsed = _parse_fecha_flexible(fec_raw)
                if fec_parsed:
                    initial_data['fec_pago'] = fec_parsed.strftime('%Y-%m-%d')

                # Factores F08..F37: coma -> punto y a float
                for i in range(8, 38):
                    k = f'F{i:02}'
                    k_norm = _norm_key(k)  # 'f08'
                    v = crudos.get(k, None)
                    if v is None:
                        v = datos.get(k_norm, '')
                    v_norm = str(v).strip().replace(',', '.').replace(' ', '')
                    try:
                        initial_data[k] = round(float(v_norm), 6)
                    except ValueError:
                        initial_data[k] = 0.0

                form = CargaFactorForm(initial=initial_data)
                messages.success(
                    request,
                    f"Archivo cargado correctamente. Ejercicio: {initial_data.get('ejercicio','')}"
                )
            except Exception as e:
                print("[EXCEL] Error al leer:", e)
                messages.error(request, f"No se pudo leer el archivo: {e}")
                mostrar_modal = False

        # --- Ramo: envío manual (Ingresar) ---
        else:
            # Factores: limpia comas/espacios y convierte
            factores_data = {}
            for i in range(8, 38):
                col = f'F{i:02}'
                valor = request.POST.get(col, '0')
                valor_limpio = str(valor).strip().replace(',', '.').replace(' ', '')
                try:
                    valor_float = round(float(valor_limpio), 6)
                except ValueError:
                    valor_float = 0.0
                factores_data[col] = valor_float

            factores = Factores.objects.create(**factores_data)

            # Cabeceras
            ejercicio = request.POST.get('ejercicio', '')
            instrumento = request.POST.get('nemo', '')
            fecha_pago_raw = request.POST.get('fec_pago', '').strip()
            fecha_pago = _parse_fecha_flexible(fecha_pago_raw)
            secuencia = request.POST.get('sec_eve', '')
            descripcion = request.POST.get('descripcion', '')
            dividendo = request.POST.get('dividendo', '0')
            valor_historico = request.POST.get('valor_historico', '0').replace(',', '.')
            factor_actualizacion = request.POST.get('factor_actualizacion', '0')
            nombre_mercado = request.POST.get('mercado', '')
            tipo_cliente = request.POST.get('cliente', '').strip()

            # Mercado: acepta id_mercado y nombre (con sinónimos)
            mercado = _resolver_mercado(nombre_mercado)
            if not mercado:
                messages.error(request, f"No se guardó: Mercado inválido ('{str(nombre_mercado).strip()}').")

            # Cliente: intenta por tipo_cliente y luego por nombre_cliente
            cliente = Clientes.objects.filter(tipo_cliente__icontains=tipo_cliente).first()
            if not cliente:
                cliente = Clientes.objects.filter(nombre_cliente__icontains=tipo_cliente).first()
            if not cliente:
                messages.error(request, f"No se guardó: Cliente inválido ('{tipo_cliente}').")

            # Usuario autenticado por sesión interna
            usuario_id = request.session.get('usuario_id')
            usuario = Usuarios.objects.filter(id_usuario=usuario_id).first()

            # Guardado
            try:
                if mercado and cliente and fecha_pago:
                    Calificacion_tributaria.objects.create(
                        ejercicio_fiscal=ejercicio,
                        instrumento=instrumento,
                        fecha_pago=fecha_pago,
                        secuencia_evento=secuencia,
                        descripcion=descripcion,
                        acogida_isfut='',
                        dividendo=dividendo,
                        valor_historico=valor_historico,
                        factor_actualizacion=factor_actualizacion,
                        id_mercado=mercado,
                        id_factores=factores,
                        id_usuario=usuario,
                        id_cliente=cliente
                    )
                    messages.success(request, "Calificación ingresada correctamente.")
                else:
                    if not fecha_pago:
                        messages.error(request, "No se guardó: Fecha inválida.")
            except Exception as e:
                print("Error al guardar calificación:", e)
                messages.error(request, f"Error al guardar: {e}")

    context['form'] = form
    context['mostrar_modal'] = mostrar_modal
    context['error'] = error
    context['calificaciones'] = Calificacion_tributaria.objects.all()
    return render(request, 'calificaciones.html', context)
