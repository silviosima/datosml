# -*- encoding: utf-8 -*-

from flask import Flask, render_template, request, redirect, session, make_response, url_for, flash
from flask_mail import Mail, Message
import hashlib
import sqlite3
from datetime import datetime
from datetime import timedelta
from datetime import date
from dateutil import parser
from dateutil.parser import parse
import requests
from requests.structures import CaseInsensitiveDict
import time
import json
import pandas as pd
import locale
import mercadopago

class precio(object):
    def __init__(self, bronce, plata, platino, oro, a_cobrar, metal):
        self.bronce = bronce
        self.plata = plata
        self.platino = platino
        self.oro = oro
        self.a_cobrar = a_cobrar
        precio.metal = metal

# definimos Precios de la Aplicación *****************************
precio.bronce = 8000
precio.plata = 15000
precio.platino = 20000
precio.oro = 30000
# *****************************************************************

class Usuario(object):
    def __init__(self, us_codigo, us_user, us_nom, us_pass, us_fec, us_modo, us_client_id, us_client_secret, us_redirect_uri, us_access_token, us_refresh_token, us_expire_in, us_expire_at, us_nick, us_user_id, us_logo, base_ventas, base_public, us_cuit, us_razon, us_condicion):

        self.us_codigo = us_codigo  # codigo en panel
        self.us_user = us_user  # email
        self.us_nom = us_nom    # nombre
        self.us_pass = us_pass  # password
        self.us_fec = us_fec    # fecha de registro
        self.us_modo = us_modo  # modo gratis pago
        self.us_client_id = us_client_id  # id de la app
        self.us_client_secret = us_client_secret  # client secret de la app
        self.us_redirect_uri = us_redirect_uri    # redirect uri THMl
        self.us_access_token = us_access_token   # token
        self.us_refresh_token = us_refresh_token   # ref token
        self.us_expire_in = us_expire_in  # segundo para expire
        self.us_expire_at = us_expire_at    # segundos en que expira
        self.us_nick = us_nick   # nick de mercado libre
        self.us_user_id = us_user_id  # id del usuario
        self.us_logo = us_logo # logo
        self.base_ventas = base_ventas
        self.base_public = base_public
        self.us_cuit = us_cuit
        self.us_condicion= us_condicion
        self.us_razon=us_razon

app = Flask(__name__)
app.secret_key = "sotad86912090amis"  # Clave secreta para manejo de sesiones

# configurar mail
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 465
app.config['MAIL_USE_SSL'] = True
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USERNAME'] = 'datosml.info@gmail.com'
app.config['MAIL_PASSWORD'] = 'tres uxhl rtzm mljb'
mail = Mail(app)
locale.setlocale(locale.LC_TIME, 'es_ES')

# datos de la Aplicacion
Usuario.us_client_id = '8577508899565354'
Usuario.us_client_secret = 'Swe4tIJXac8rsnJNE1Y8hTpc6y79Y936'
Usuario.us_redirect_uri = 'https://datosml.pythonanywhere.com/panel.html'

# Funcion Activo
def activo():
    if Usuario.us_modo == 0:
        # si es gratuita se verifica la fecha
        fecha_actual = date.today()
        fech = parser.parse(str(Usuario.us_fec))
        diferencia = fecha_actual - fech.date()
        if diferencia.days > 15:
            mensaje = "Pasado"
        else:
            mensaje = "Prueba Gratuita  día " + \
                str(diferencia.days)+" de 15 días"
    if Usuario.us_modo == 1:
        # si es de pago
        mensaje = "Activo"
    if Usuario.us_modo == 2:
        # si es de pago
        mensaje = "Atrasado"
    if Usuario.us_modo == 3:
        # dado de baja
        mensaje = "Baja"
    if Usuario.us_modo == 4:
        # dado de baja
        mensaje = "Sin Datos"  
    return(mensaje)

# funcion bases para procesar las ventas
def bases_vent(pase):
    df = pd.DataFrame()
    o = pd.DataFrame()
    s = pd.DataFrame()
    datos_dicc = []
    items_orden = []
    for element in pase:
        if element['fulfilled'] != False:
            elem1 = element['payments']
            elem2 = elem1[0]
            orden_id = element['id']
            env_num = element['shipping']['id']
            buyer = element['buyer']
            buyer_id = buyer['id']
            fecha = elem2['date_approved']
            fecha_entrega = element['manufacturing_ending_date']
            tags = ''
            print (env_num)
            if env_num == None:
                tags= 'Retira en Comercio'
            else:
                if element['fulfilled'] == True:
                    tags = 'Entregada'
                else:
                    # pedir datos de envio
                    url = "https://api.mercadolibre.com/orders/" + \
                        str(orden_id)+"/shipments"
                    headers = CaseInsensitiveDict()
                    headers["Authorization"] = "Bearer " + \
                        str(Usuario.us_access_token)
                    env = requests.get(url, headers=headers)
                    env = env.json()
                    for ite in env:
                        if ite == 'status_history':
                            status = env['status_history']
                            if status['date_shipped'] != None:
                                tags = 'En Transito'
                            else:
                                tags = 'Por Enviar'
            datos_ventas = {'Orden id': orden_id, 'Fecha_Aprobada': fecha, 'id Comprador': buyer_id, 'Envio_Num': str(
                env_num), 'Estado': tags, 'Fecha_Entrega': fecha_entrega}
            print(datos_ventas)
            datos_dicc.append(datos_ventas)

            orden = element['order_items']
            for x in orden:
                orden1 = x
                items = orden1['item']
                cantidad = orden1['quantity']
                precio = orden1['unit_price']
                it_id = items['id']
                it_titulo = items['title']
                it_categ = items['category_id']
                datos_orden = {'Orden id': orden_id, 'Cantidad': cantidad, 'Precio': precio,
                               'Producto': it_titulo, 'id producto': it_id, 'Categoria': it_categ}
                items_orden.append(datos_orden)
            s = pd.DataFrame(datos_dicc)
            o = pd.DataFrame(items_orden)
            df = pd.merge(s, o, on='Orden id')
    return(df)

# funcion de bases para  obener las publicaciones del Usuario
def basas(pase):
    df = pd.DataFrame()
    datos_dicc = []
    for element in pase:
        aid = element['id']
        aprecio = element['price']
        acant = element['available_quantity']
        athumb = element['thumbnail']
        acateg = element['category_id']
        # acceder al nombre de la categoria **************************************
        url = "https://api.mercadolibre.com/categories/"+str(acateg)
        headers = CaseInsensitiveDict()
        headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
        cats = requests.get(url, headers=headers)
        cat = cats.json()
        path = cat['path_from_root']
        pat2 = ''
        for items in path:
            pat1 = items['name']
            pat2 = pat2+'/'+str(pat1)
        ncat = pat2
        # Fin acceder al nombre de la categoria **************************************
        link = element['permalink']
        titulo = element['title']
        condicion = element['attributes'][1]['value_name']
        # vendidas = element['available_quantity']
        vendidas = ncat
        datos_articulos = {'id producto': aid, 'Precio': aprecio, 'Cant Stock': acant, 'Imagen': athumb, 'Categoria': acateg,
                           'Ncategoria': ncat, 'link': link, 'titulo': titulo, 'condicion': condicion, 'vendidas': vendidas}
        datos_dicc.append(datos_articulos)
        df = pd.DataFrame(datos_dicc)
    return(df)

# Función para conectar a la base de datos
def conectar_db():
    conexion = sqlite3.connect("usuarios.db")
    # conexion.row_factory = sqlite3.Row
    return conexion

# Función para cifrar la contraseña
def cifrar_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Llamados a la api de  meli  ***************************************
# comprobar si expiro el token ????
def valid_token():
    if Usuario.us_expire_at > int(time.time()):
        # token  no expiro
        return Usuario.us_expire_at > time.time()  # 1681103668   1681083754
    else:
        # token expiro
        return None

# Funcion pedir token
def pedir_token(codigo):
    body = {'grant_type': 'authorization_code', 'client_id': Usuario.us_client_id, 'client_secret': Usuario.us_client_secret,
            'code': codigo, 'redirect_uri': Usuario.us_redirect_uri}
    url = "https://api.mercadolibre.com/oauth/token"
    headers = CaseInsensitiveDict()
    headers["accept"] = "application/json"
    headers["content-type"] = "application/x-www-form-urlencoded"
    data = "grant_type=authorization_code&client_id=$APP_ID&client_secret=$SECRET_KEY&code=$SERVER_GENERATED_AUTHORIZATION_CODE&redirect_uri=$REDIRECT_URI"
    resp = requests.post(url, headers=headers, data=body)
    return(resp)

# Funcion pedir refresh token
def refresh_token():
    body = {'grant_type': 'refresh_token', 'client_id': Usuario.us_client_id,
            'client_secret': Usuario.us_client_secret, 'refresh_token': Usuario.us_refresh_token}
    r = requests.post('https://api.mercadolibre.com/oauth/token', data=body)
    if r.status_code != 200:
        return render_template('/error.html', titulo='error al actualizar el token')
    # set token
    rf = r.json()
    Usuario.us_access_token = rf['access_token']
    Usuario.us_refresh_token = rf['refresh_token']
    Usuario.us_expire_in = rf['expires_in']
    Usuario.us_expire_at = rf['expires_in'] + int(time.time())
    Usuario.us_user_id = rf['user_id']
    conexion = conectar_db()
    # actualizar datos a la base SQL
    consulta = """UPDATE datos SET CODIGO= ?, TOKEN= ?, REFRESH= ?, EXPIRE= ?, EXPIREAT= ? WHERE CODIGO = ?"""
    conexion.execute(consulta, (Usuario.us_user_id, Usuario.us_access_token,
                     Usuario.us_refresh_token, Usuario.us_expire_in, Usuario.us_expire_at, Usuario.us_user_id))
    conexion.commit()
    return(r)

# Funcion pedir datos del usuario
def pedir_user():
    url = "https://api.mercadolibre.com/users/"+str(Usuario.us_user_id)
    headers = CaseInsensitiveDict()
    headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
    cli = requests.get(url, headers=headers)
    return(cli)

# pedir todas las ventas del vendedor
def todas_ventas():
    url = 'https://api.mercadolibre.com/orders/search?seller=' + str(Usuario.us_user_id)
    headers = CaseInsensitiveDict()
    headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
    ventas = requests.get(url, headers=headers)
    return(ventas)

# ordenes con mensajes pendientes
def orden_mensaje_pendiente():
    url = 'https://api.mercadolibre.com/messages/unread?tag=post_sale'
    headers = CaseInsensitiveDict()
    headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
    op = requests.get(url, headers=headers)
    op = op.json()
    return(op)

# Buscar ordenes Recientes
def ordenes_recientes():
    url = 'https://api.mercadolibre.com/orders/search/recent?seller=' + \
        str(Usuario.us_user_id)
    headers = CaseInsensitiveDict()
    headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
    pend = requests.get(url, headers=headers)
    pend1 = pend.json()
    return(pend1)

# Buscar ordenes pendientes
def ordenes_pendientes():
    url = 'https://api.mercadolibre.com/orders/search/pending?seller=' + \
        str(Usuario.us_user_id)
    headers = CaseInsensitiveDict()
    headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
    pendi = requests.get(url, headers=headers)
    pendi = pendi.json()
    return(pendi)

# Pedir los articulos del usuario con link de foto
def public_del_usuario():
    url = 'https://api.mercadolibre.com/sites/MLA/search?nickname=' + \
        str(Usuario.us_nick)
    headers = CaseInsensitiveDict()
    headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
    artic = requests.get(url, headers=headers)
    return(artic)

# *****************************************************************************
# Ruta para la página principal ***********************************************
@app.route("/")
def inicio():
    # Si el usuario ha iniciado sesión
    if "username" in session:
        session.pop("username", None)
        return redirect(url_for('login'))
    # Si no, se muestra la página de inicio
    else:
        Usuario.us_nick=""
        return render_template('index.html')

# ******************************************************************************
# Ruta para la página de registro   ********************************************
@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        # Se obtienen los datos enviados por el usuario
        # usuario = Usuario.from_input(request.form)
        username = request.form["username"]
        Usuario.us_user = username
        password = request.form["password"]
        if Usuario.us_nick =="":
            return render_template('/permiso.html')
        if username == "" or password == "":
            return redirect(url_for('registro'))
        # Se verifica que el nombre de usuario no esté ya en la base de datos
        conexion = conectar_db()
        cursor = conexion.execute(
            "SELECT * FROM usuarios WHERE username = ?", [username])
        if cursor.fetchone():
            # Si el nombre de usuario ya existe, se muestra un mensaje de error
            error = "Ese usuario ya está en uso. Por favor, elige otro."
            return render_template("/registro.html", error=error)
        else:
            # Si el nombre de usuario no existe, se agrega el nuevo usuario a la base de datos
            password_hash = hashlib.sha256(
                password.encode('utf-8')).hexdigest()
            Usuario.us_pass = password_hash
            fecha_actual = date.today()
            Usuario.us_fec = fecha_actual
            Usuario.us_modo = 0
            conexion.execute("INSERT INTO usuarios (fecha, modo, nombre, username, password, codigo) VALUES (?, ?, ?, ?, ?, ?)", [
                             Usuario.us_fec, Usuario.us_modo, Usuario.us_nick, Usuario.us_user, password_hash, Usuario.us_user_id])
            conexion.commit()
            # Se inicia sesión con el nuevo usuario y se redirige a la página de bienvenida
            session["username"] = Usuario.us_user
            return redirect(url_for('update'))
    # Si el método es GET, se muestra la página de registro
    return render_template('registro.html')

# ***********************************************************************************
# Ruta para la página de inicio de sesión *******************************************
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # Se obtienen los datos enviados por el usuario
        username = request.form["username"]
        password = request.form["password"]
        if username == "" or password == "":
            return redirect(url_for('login'))
        password_cifrada = cifrar_password(password)
        # Se verifica que el usuario exista en la base de datos y que la contraseña sea correcta
        conexion = conectar_db()
        cursor = conexion.execute(
            "SELECT * FROM usuarios WHERE username = ? AND password = ?", [username, password_cifrada])
        usuario = cursor.fetchone()
        conexion.commit()
        if usuario:
            # Si el usuario y la contraseña son correctos, se inicia sesión
            session["username"] = usuario[0]
            Usuario.us_user = usuario[0]
            Usuario.us_modo = usuario[4]
            Usuario.us_fec = usuario[3]
            Usuario.us_user_id = usuario[5]
            Usuario.us_nom = usuario[1]
            Usuario.us_nick= usuario[1]
            Usuario.us_condicion=usuario[6]
            Usuario.us_cuit=usuario[7]
            Usuario.us_razon=usuario[8]
            conexion = conectar_db()
            cursor = conexion.execute(
                "SELECT * FROM datos WHERE CODIGO = ?", [Usuario.us_user_id])
            datos = cursor.fetchone()
            conexion.commit()
            Usuario.us_access_token = datos[1]
            Usuario.us_refresh_token = datos[2]
            Usuario.us_expire_in = datos[3]
            Usuario.us_expire_at = datos[4] + int(time.time())
            Usuario.base_ventas = pd.read_csv('/home/datosml/scv/'+str(Usuario.us_user_id)+'v.scv')
            Usuario.base_public = pd.read_csv('/home/datosml/scv/'+str(Usuario.us_user_id)+'p.scv')
            try:
                df = pd.read_csv('/home/datosml/scv/notif_ventas.scv')
                df['user_id'] = df['user_id'].astype(str)
                # Buscar todas las filas que contienen el valor a buscar
                filas_coincidentes = df[df['user_id'] == str(Usuario.us_user_id)]
                num_filas = len(filas_coincidentes)
                if num_filas > 0:
                    # borrar las filas de num_filas
                    final = df[df['user_id'] != str(Usuario.us_user_id)]
                    final.to_csv('/home/datosml/scv/notif_ventas.scv')
                    refresh_token()
                    return redirect('/bienvenido')
                else:
                    return redirect('/usuario')
            except:
                return redirect('/usuario')
        else:
            # Si el usuario o la contraseña son incorrectos, se muestra un mensaje de error
            error = "Usuario o contraseña incorrectos"
            return render_template('/login.html', error=error)
    # Si el método es GET, se muestra la página de inicio de sesión
    return render_template('/login.html')

# *******************************************************************************
# Ruta para la página de logout *************************************************
@app.route("/logout")
def logout():
    # Se cierra la sesión del usuario y se redirige a la página de inicio
    session.pop("username", None)
    return redirect('login')

# *******************************************************************************
# Panel - permiso de Meli   *****************************************************
@app.route('/panel.html', methods=['GET'])
def panel():
    codigo = request.args.get('code')
    Usuario.codigo = codigo
    code = codigo[-8:]
    pt = pedir_token(codigo)
    if pt.status_code != 400:
        user = pt.json()
        Usuario.us_codigo = codigo
        Usuario.us_access_token = user['access_token']
        Usuario.us_user_id = user['user_id']
        Usuario.us_refresh_token = user['refresh_token']
        Usuario.us_expire_in = user['expires_in']
        Usuario.us_expire_at = user['expires_in'] + int(time.time())
        conexion = conectar_db()
        cursor = conexion.execute(
            "SELECT * FROM datos WHERE CODIGO = ?", [Usuario.us_user_id])
        if cursor.fetchone():
            # Si ya estan acentados los datos pasamos al login
            return redirect(url_for('login'))
        else:
            conexion.execute("INSERT INTO datos (CODIGO,TOKEN,REFRESH,EXPIRE,EXPIREAT) VALUES (?, ?, ?, ?,? )", [
                             Usuario.us_user_id, Usuario.us_access_token, Usuario.us_refresh_token, Usuario.us_expire_in, Usuario.us_expire_at])
            conexion.commit()
            cli = pedir_user()
            cli1 = cli.json()
            Usuario.us_nick = cli1['nickname']
            return redirect(url_for('registro'))
    return redirect(url_for('login'))

# *****************************************************************************
# Usuario  ********************************************************************
@app.route('/usuario')
def user():
    if "username" not in session:
        return redirect('/login.html')
    if valid_token() != None:
        
        cli = pedir_user()
        if cli.status_code == 200:
            datcli = cli.json()
            # logo nick y fecha de inicio
            try:
                logo = datcli["thumbnail"]["picture_url"]
                Usuario.us_logo = logo
            except:
                logo='https://www.pythonanywhere.com/user/datosml/files/home/datosml/mysite/static/iconos/sina.png'
                Usuario.us_logo = logo
            id = datcli['id']
            nick = datcli['nickname']
            Usuario.us_nick = nick
            fechadesde = datcli['registration_date']
            # Datos personales
            nombre = datcli['first_name']
            apellido = datcli['last_name']
            email = datcli['email']
            ident_tipo = datcli['identification']['type']
            ident_num = datcli['identification']['number']
            # Ubicacion
            direccion = datcli['address']['address']
            ciudad = datcli['address']['city']
            codpos = datcli['address']['zip_code']
            telefono = datcli['phone']['area_code'] + \
                '-' + datcli['phone']['number']
            telalt = datcli['alternative_phone']['area_code'] + \
                '-' + datcli['alternative_phone']['number']
            # perfil de Mercado Libre
            perfil = 'https://myaccount.mercadolibre.com.ar/profile'
            rep = datcli['seller_reputation']['level_id']
            if rep== None:
                reputacion = 'Sin Reputación'
                repu = '0'
            else:
                repu = rep[0:1]
                if repu == '1':
                    reputacion = repu + ' Rojo'
                elif repu == '2':
                    reputacion = repu + ' Naranja'
                elif repu == '3':
                    reputacion = repu + ' Amarilo'
                elif repu == '4':
                    reputacion = repu + ' Verde Claro'
                elif repu == '5':
                    reputacion = repu + ' Verde'
            url = "https://api.mercadolibre.com/users/" + \
                str(Usuario.us_user_id)+'/addresses'
            headers = CaseInsensitiveDict()
            headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
            direstado = requests.get(url, headers=headers)
            direst = direstado.json()
            if len(direst) > 0:
                estado = direst[0]['state']['name']
            else:
                estado = ""
            Usuario.us_nick = nick
            experiencia = datcli['seller_experience']
            fechadesde = datcli['registration_date']
            fecha = datetime.fromisoformat(fechadesde)
            fecha_formateada = fecha.strftime("%d, %B %Y")
            fechados = datetime.strptime(fechadesde[:19], "%Y-%m-%dT%H:%M:%S")
            fecha_fordos = fechados.strftime("%d, %m %y")
            fecha_actual = date.today()
            fech = parser.parse(fecha_fordos)
            diferencia = fecha_actual.year - fech.date().year
            anios = str(diferencia)
            metricas = datcli['seller_reputation']['metrics']

            # Sales Ventas
            ventap1 = metricas['sales']['period']
            if ventap1 == None:
                ventac = 'Aun no tines Ventas'
                ventap = 'Aún No tienes Ventas'
            else:
                ventap = ventap1[0:3]
                ventac = metricas['sales']['completed']

            # claims Reclamos
            reclamosp = metricas['claims']['period']
            reclamosr = metricas['claims']['rate']
            reclamosr = reclamosr * 100
            reclamosv = metricas['claims']['value']

            # Atrasos en las entregas
            atrasop = metricas['delayed_handling_time']['period']
            atrasor = metricas['delayed_handling_time']['rate']
            atrasor = atrasor * 100
            atrasov = metricas['delayed_handling_time']['value']

            # Cancelaciones
            cancelp = metricas['cancellations']['period']
            cancelr = metricas['cancellations']['rate']
            cancelr = cancelr * 100
            cancelv = metricas['cancellations']['value']

            # transacciones
            transac = datcli['seller_reputation']['transactions']

            transca = transac['canceled']
            transco = transac['completed']
            transto = transac['total']

            ratine = transac['ratings']['negative']
            ratine = ratine * 100
            ratinu = transac['ratings']['neutral']
            ratinu = ratinu * 100
            ratipo = transac['ratings']['positive']
            ratipo = ratipo * 100

            # pedir cantidad de visitas en los ultimos 30 dias
            fecha_hoy = date.today()
            fecha_anterior = date.today() - timedelta(days=30)
            url = "https://api.mercadolibre.com/users/" + \
                str(Usuario.us_user_id)+"/items_visits?date_from=" + \
                str(fecha_anterior)+"&date_to="+str(fecha_hoy)
            headers = CaseInsensitiveDict()
            headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
            visitas_met = requests.get(url, headers=headers)
            visitas = visitas_met.json()
            mevisitas = visitas['total_visits']

            mensaje = activo()
            if mensaje == "Pasado":
                return redirect('/fin_prueba')
            if mensaje == "Atrasado":
                return redirect('/contratar')
            if mensaje == "Baja":
                return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
            if mensaje == "Sin Datos":
                return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')

            return render_template("datos.html", nombre=nick, id=id, logo=logo, f_nombre=nombre, apellido=apellido, email=email, estado=estado, telalter=telalt, dni=ident_tipo, dninum=ident_num, direccion=direccion, ciudad=ciudad, cp=codpos, area=telefono, fecha=fecha_formateada, perfil=perfil, nivel=reputacion, nivel_color=repu, experiencia=experiencia, anios=anios, ventasp=ventap, ventasc=ventac, ventas=transco, canceldas=transca, ventastotal=transto, positivas=ratipo, negativas=ratine, neutrales=ratinu, reclamosp=reclamosp[0:3], reclamosr=reclamosr, reclamosv=reclamosv, atrasop=atrasop[0:3], atrasor=atrasor, atrasov=atrasov, cancelp=cancelp[0:3], cancelr=cancelr, cancelv=cancelv, visitas=mevisitas, menu='datos', mensaje=mensaje)
        else:
            refresh_token()
            return redirect('/usuario')
    else:
        refresh_token()
        return redirect('/usuario')

# **************************************************************************
# perfil  ******************************************************************
@app.route('/perfil')
def perfil():
    if "username" not in session:
        return redirect('login.html')
    if valid_token() != None:
        cli = pedir_user()
        if cli.status_code == 200:
            datcli = cli.json()
            # logo nick y fecha de inicio
            logo = Usuario.us_logo
            id = datcli['id']
            nick = datcli['nickname']
            Usuario.us_nick = nick
            fechadesde = datcli['registration_date']
            # Datos personales
            nombre = datcli['first_name']
            apellido = datcli['last_name']
            email = datcli['email']
            # perfil de Mercado Libre
            Usuario.us_nick = nick
            mensaje = activo()
            if mensaje == "Pasado":
                return redirect('/fin_prueba')
            if mensaje == "Atrasado":
                return redirect('/contratar')
            if mensaje == "Baja":
                return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
            if mensaje == "Sin Datos":
                return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')

            if Usuario.us_razon ==None:
                flash("Por favor cargar datos de facturación")
            return render_template("perfil.html", nombre=nick, id=id, logo=logo, f_nombre=nombre, apellido=apellido, email=email, mensaje=mensaje, cuit=Usuario.us_cuit, razon= Usuario.us_razon, condicion=Usuario.us_condicion)
        else:
            refresh_token()
            return redirect('/perfil')
    else:
        refresh_token()
        return redirect('/perfil')

# ***************************************************************************
# baja de la Aplicación  ****************************************************
@app.route('/baja')
def baja():
    if "username" not in session:
        return redirect('login.html')
    if valid_token() != None:
        cli = pedir_user()
        if cli.status_code == 200:
            datcli = cli.json()
            # logo nick y fecha de inicio
            logo = Usuario.us_logo
            id = datcli['id']
            nick = datcli['nickname']
            Usuario.us_nick = nick
            fechadesde = datcli['registration_date']
            fechadesde = datcli['registration_date']
            fecha = datetime.fromisoformat(fechadesde)
            fecha_formateada = fecha.strftime("%d de  %B de %Y")
            flash("Está seguro de darse de baja de Datos ?")
            return render_template("baja.html", nombre=nick, id=id, logo=logo, fecha=fecha_formateada, perfil=perfil, menu='baja')
        else:
            refresh_token()
            return redirect('/baja')
    else:
        refresh_token()
        return redirect('/baja')

# ***********************************************************************
# confirmar_baja  *******************************************************
@app.route('/confirmar_baja')
def confirmar_baja():
    if "username" not in session:
        return redirect('login.html')
    if valid_token() != None:
        url = 'https://api.mercadolibre.com/users/' + str(Usuario.us_user_id)+'/applications/' + str(Usuario.us_client_id)
        headers = CaseInsensitiveDict()
        headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
        direstado = requests.delete(url, headers=headers)
        baja = direstado.json()
        flash("Tu cuenta se ha dado de Baja")
        # poner en base de datos Usuario un 3 (dado de baja)
        Usuario.us_modo = 4
        conexion = conectar_db()
        conexion.execute("UPDATE usuarios SET modo= ? WHERE codigo=?", [3, Usuario.us_user_id])
        conexion.commit()
        Usuario.us_modo=3
        return render_template("baja_fin.html")
    else:
        refresh_token()
        return redirect('/confirmar_baja')

# ***************************************************************************
# Update  actualiza los datos de meli ***************************************
@app.route('/update')
def update():
    if "username" not in session:
        return redirect(url_for('login'))
    # vamos a llamar a las demas funciones para recavar mas datos
    if valid_token() != None:
        venta = todas_ventas()
        ventasj = venta.json()
        print("ventas")
        print(ventasj)
        # articulo = public_del_usuario()
        # procesar ventas ******************** Sacar print ***********************
        ventar = ventasj['results']
        ventasp = ventasj['paging']
        venpp = ventasp['total']
        if venpp != 0:
            df_final = bases_vent(ventar)
            indice = 50
            while indice <= venpp:
                url = 'https://api.mercadolibre.com/orders/search?seller=' + \
                    str(Usuario.us_user_id)+'&offset='+str(indice)
                headers = CaseInsensitiveDict()
                headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
                ventas1 = requests.get(url, headers=headers)
                ventas2 = ventas1.json()
                ventas3 = ventas2['results']
                dbf1 = bases_vent(ventas3)
                df_final = pd.concat([df_final, dbf1], axis=0)
                indice += 50
            dg = df_final.copy()
            # orden_final = dg.drop_duplicates()
            orden_final=df_final.copy()
            # base con datos de la orden y desde donde se compró
            envios = orden_final.copy()
            codigo_list = envios['Envio_Num'].tolist()
            envios1 = []
            for x in codigo_list:
                if x != 'None':
                    url = 'https://api.mercadolibre.com/shipments/'+str(x)
                    headers = CaseInsensitiveDict()
                    headers["Authorization"] = "Bearer " + \
                        str(Usuario.us_access_token)
                    lugar1 = requests.get(url, headers=headers)
                    lugar2 = lugar1.json()
                    lugar = lugar2['receiver_address']
                    ciudad = lugar['city']
                    provinc = lugar['state']
                    r_name = lugar['receiver_name']
                    datos_env = {'Envio_Num': x, 'Nombre_comprad': r_name, 'Direccion': lugar['address_line'],'Ciudad': ciudad[
                        'name'], 'Cod_Post': lugar['zip_code'], 'Provincia': provinc['name'], 'Latitud': lugar['latitude'], 'Longitud': lugar['longitude']}
                    envios1.append(datos_env)
                else: # aqui cargar en envios1 datos vacios
                    
                    datos_env = {'Envio_Num': 'No Hay Envio', 'Nombre_comprad': 'xxxx', 'Direccion': 'xxxx','Ciudad':'xxxx', 'Cod_Post': 'xxxx', 'Provincia': 'xxxx', 'Latitud': 'xxxx', 'Longitud': 'xxxx'}
                    envios1.append(datos_env)
            envios_final = pd.DataFrame(envios1)
            envios_final.reset_index()
            bases = pd.merge(orden_final, envios_final, on="Envio_Num")
            bases['Fecha_Aprobada'].fillna(bases['Fecha_Entrega'], inplace=True)
            bases['Precio'] = bases['Precio'] * bases['Cantidad']
            # multiplicar precio x cantidad
        else:
            bases = pd.DataFrame()
        # publicaciones del usuario
        url = 'https://api.mercadolibre.com/sites/MLA/search?nickname=' + \
            str(Usuario.us_nick)
        headers = CaseInsensitiveDict()
        headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
        artic = requests.get(url, headers=headers)
        articulo = artic.json()
        arti2 = articulo['results']
        arti1 = articulo['paging']
        venpp1 = arti1['total']
        if venpp1 > 0:
            art_final = basas(arti2)
            indice = 50
            while indice <= venpp1:
                url = 'https://api.mercadolibre.com/sites/MLA/search?nickname=' + \
                    str(Usuario.us_nick)+'&offset='+str(indice)
                headers = CaseInsensitiveDict()
                headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
                artic2 = requests.get(url, headers=headers)
                artic3 = artic2.json()
                artic4 = artic3['results']
                dbf2 = basas(artic4)
                art_final = pd.concat([art_final, dbf2], axis=0)
                indice += 50
        else:
            art_final = pd.DataFrame()
        # Guardar los datos de las bases de datos del Usuario
        try:
            bases.to_csv('/home/datosml/scv/' + str(Usuario.us_user_id)+'v.scv', index=False)
            art_final.to_csv('/home/datosml/scv/' + str(Usuario.us_user_id)+'p.scv', index=False)
            Usuario.base_ventas = pd.read_csv('/home/datosml/scv/'+str(Usuario.us_user_id)+'v.scv')
            Usuario.base_public = pd.read_csv('/home/datosml/scv/'+str(Usuario.us_user_id)+'p.scv')
            return redirect('/usuario')
        except:
            Usuario.us_modo = 4
            conexion = conectar_db()
            conexion.execute("UPDATE usuarios SET modo= ? WHERE codigo=?", [Usuario.us_modo, Usuario.us_user_id])
            conexion.commit()
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
    else:
        refresh_token()
        return redirect("/update")

# ****************************************************************************
# Publicaciones  *************************************************************
@app.route('/publicaciones', methods=["GET", "POST"])
def publicaciones():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        if request.method == "POST":
            mensaje = activo()
            if mensaje == "Pasado":
                return redirect('/fin_prueba')
            if mensaje == "Atrasado":
                return redirect('/contratar')
            if mensaje == "Baja":
                return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
            if mensaje == "Sin Datos":
                return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
            buscar = request.form["buscar"]
            dfp = Usuario.base_public
            dfb = dfp[dfp['titulo'].str.contains(buscar, case=False)]
            # convierte el dataframe en json para pasar al html
            js = dfb.to_json(orient='records')
            js = json.loads(js)
            return render_template('publicaciones.html', publica=js, logo=Usuario.us_logo, nombre=Usuario.us_nick, mensaje=mensaje)
        else:
            base_public = Usuario.base_public
            # convierte el dataframe en json para pasar al html
            js = base_public.to_json(orient='records')
            js = json.loads(js)
            mensaje = activo()
            if mensaje == "Pasado":
                return redirect('/fin_prueba')
            if mensaje == "Atrasado":
                return redirect('/contratar')
            if mensaje == "Baja":
                return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
            if mensaje == "Sin Datos":
                return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
            return render_template('publicaciones.html', publica=js, logo=Usuario.us_logo, nombre=Usuario.us_nick, mensaje=mensaje)
    else:
        refresh_token()
        return redirect('/publicaciones')
    

# ***********************************************************************    
# Ventas por precios ***************************************************************
@app.route('/ventas')
def ventas():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Aprobada")
        #  calculos ultimos 1 dias ****************************************************
        fecha_actual = datetime.now()
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_actual)]
        hoy_cantidad = dff['Precio'].count()
        hoy_importe = dff['Precio'].sum()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # preparo las base para el grafico de 1 dia
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        hoy_fecha = []
        hoy_precio = []
        for index, row in adia_df.iterrows():
            hoy_fecha.append(row["fecha"])
            hoy_precio.append(row['Precio'])
        #  calculos ultimos 7 dias ****************************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=7)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        cantidad_siete = dff['Precio'].count()
        importe_siete = dff['Precio'].sum()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # convierte el dataframe en json para pasar al html
        js = dff2.to_json(orient='records')
        js7 = json.loads(js)
        # preparo la base para el grafico de 7 dias
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_fecha = []
        siete_precio = []
        for index, row in adia_df.iterrows():
            siete_fecha.append(row["fecha"])
            siete_precio.append(row['Precio'])
        #  calculos ultimos 30 dias ****************************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        mes_cantidad = dff['Precio'].count()
        mes_importe = dff['Precio'].sum()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # convierte el dataframe en json para pasar al html
        js = dff2.to_json(orient='records')
        js30 = json.loads(js)
        #  preparo la base para el grafico chart
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        mes_fecha = []
        mes_precio = []
        for index, row in adia_df.iterrows():
            mes_fecha.append(row["fecha"])
            mes_precio.append(row['Precio'])
        #  calculos ultimo año **********************************************************
        # fecha_actual = datetime.now()
        # fecha_7 = fecha_actual - timedelta(days=370)
        # dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        dff = df.copy()
        ano_cantidad = dff['Precio'].count()
        ano_importe = dff['Precio'].sum()
        ano_promedio = dff['Precio'].mean()
        # Preparo las fechas a(%d-%m-%Y)
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        df3 = dff.copy()
        df3['fecha'] = pd.to_datetime(df3['fecha']).dt.strftime('%d-%m-%Y')
        # calculo el importe total vendido de cada mes durante un año
        df3["mes"] = pd.to_datetime(df3["Fecha_Aprobada"]).dt.to_period("M")
        ventas_mes = df3.groupby("mes")["Precio"].sum().round(2)
        vmes_df = ventas_mes.reset_index()
        # convierte el dataframe en json para pasar al html
        js = df3.to_json(orient='records')
        js1a = json.loads(js)
        texto_menu = 'último Año'
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        ano_fecha = []
        ano_precio = []
        for index, row in adia_df.iterrows():
            ano_fecha = vmes_df['mes'].dt.strftime('%m-%Y').tolist()
            ano_precio = vmes_df['Precio'].tolist()
        texto_menu = 'ventas'
        return render_template('ventas.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, mensaje=mensaje, hoy_fecha=hoy_fecha, hoy_precio=hoy_precio, siete_fecha=siete_fecha, siete_precio=siete_precio, js7=js7, mes_fecha=mes_fecha, mes_precio=mes_precio, js30=js30, ano_fecha=ano_fecha, ano_precio=ano_precio, js1a=js1a, ano_cantidad=ano_cantidad, ano_importe=ano_importe, ano_promedio=ano_promedio, hoy_cantidad=hoy_cantidad, hoy_importe=hoy_importe, cantidad_siete=cantidad_siete, importe_siete=importe_siete, mes_cantidad=mes_cantidad, mes_importe=mes_importe, texto_menu=texto_menu)
    else:
        refresh_token()
        return redirect('/ventas')
    

# **********************************************************************************  
# Ventas por precios ***************************************************************
@app.route('/ventas_cant')
def ventas_cant():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Aprobada")
        #  calculos ultimos 1 dias ****************************************************
        fecha_actual = datetime.now()
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_actual)]
        hoy_cantidad = dff['Cantidad'].count()
        hoy_importe = dff['Precio'].sum()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # preparo las base para el grafico de 1 dia
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Cantidad"].count()
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        hoy_fecha = []
        hoy_precio = []
        for index, row in adia_df.iterrows():
            hoy_fecha.append(row["fecha"])
            hoy_precio.append(row['Cantidad'])
        #  calculos ultimos 7 dias ****************************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=7)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        cantidad_siete = dff['Cantidad'].count()
        importe_siete = dff['Precio'].sum()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # convierte el dataframe en json para pasar al html
        js = dff2.to_json(orient='records')
        js7 = json.loads(js)
        # preparo la base para el grafico de 7 dias
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Cantidad"].count()
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_fecha = []
        siete_precio = []
        for index, row in adia_df.iterrows():
            siete_fecha.append(row["fecha"])
            siete_precio.append(row['Cantidad'])
        #  calculos ultimos 30 dias ****************************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        mes_cantidad = dff['Cantidad'].count()
        mes_importe = dff['Precio'].sum()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # convierte el dataframe en json para pasar al html
        js = dff2.to_json(orient='records')
        js30 = json.loads(js)
        #  preparo la base para el grafico chart
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Cantidad"].count()
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        mes_fecha = []
        mes_precio = []
        for index, row in adia_df.iterrows():
            mes_fecha.append(row["fecha"])
            mes_precio.append(row['Cantidad'])
        #  calculos ultimo año **********************************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=370)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        dff = df.copy()
        ano_cantidad = dff['Cantidad'].count()
        ano_importe = dff['Precio'].sum()
        ano_promedio = dff['Precio'].mean()
        # Preparo las fechas a(%d-%m-%Y)
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        df3 = dff.copy()
        df3['fecha'] = pd.to_datetime(df3['fecha']).dt.strftime('%d-%m-%Y')
        # calculo el importe total vendido de cada mes durante un año
        df3["mes"] = pd.to_datetime(df3["Fecha_Aprobada"]).dt.to_period("M")
        ventas_mes = df3.groupby("mes")["Cantidad"].count()
        vmes_df = ventas_mes.reset_index()
        # convierte el dataframe en json para pasar al html
        js = df3.to_json(orient='records')
        js1a = json.loads(js)
        texto_menu = 'último Año'
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        ano_fecha = []
        ano_precio = []
        for index, row in adia_df.iterrows():
            ano_fecha = vmes_df['mes'].dt.strftime('%m-%Y').tolist()
            ano_precio = vmes_df['Cantidad'].tolist()
        texto_menu = 'ventas'
        return render_template('ventas_cantidad.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, mensaje=mensaje, hoy_fecha=hoy_fecha, hoy_precio=hoy_precio, siete_fecha=siete_fecha, siete_precio=siete_precio, js7=js7, mes_fecha=mes_fecha, mes_precio=mes_precio, js30=js30, ano_fecha=ano_fecha, ano_precio=ano_precio, js1a=js1a, ano_cantidad=ano_cantidad, ano_importe=ano_importe, ano_promedio=ano_promedio, hoy_cantidad=hoy_cantidad, hoy_importe=hoy_importe, cantidad_siete=cantidad_siete, importe_siete=importe_siete, mes_cantidad=mes_cantidad, mes_importe=mes_importe, texto_menu=texto_menu)
    else:
        refresh_token()
        return redirect('/ventas_cant')


# ************************************************************************
# Por enviar   ***********************************************************
@app.route('/por_enviar')
def ordenes():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Entrega")
        dff = df.loc[df['Estado'] == 'Por Enviar']
        cantidad_precios = dff['Precio'].count()
        suma_precios = dff['Precio'].sum()
        promedio_precios = dff['Precio'].mean()
        # Preparo las fechas
        dff['Fecha_Entrega'] = pd.to_datetime(dff['Fecha_Entrega'])
        dff = dff.sort_values(by="Fecha_Entrega")
        dff['fecha'] = dff['Fecha_Entrega'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # convierte el dataframe en json para pasar al html
        js = dff2.to_json(orient='records')
        js = json.loads(js)
        # calculo el importe total vendido de cada dia durante un mes
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m-%Y')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        afecha = []
        aprecio = []
        for index, row in adia_df.iterrows():
            afecha.append(row["fecha"])
            aprecio.append(row['Precio'])
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'enviar'
        return render_template('por_enviar.html', ventasp=js, logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, cp=cantidad_precios, sp=suma_precios, pp=promedio_precios, mensaje=mensaje, afecha=afecha, aprecio=aprecio)
    else:
        refresh_token()
        return redirect('/por_enviar')


# ********************************************************************
# En Transito   ******************************************************
@app.route('/en_transito')
def ordenest():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Entrega")
        dff = df.loc[df['Estado'] == 'En Transito']
        cantidad_precios = dff['Precio'].count()
        suma_precios = dff['Precio'].sum()
        promedio_precios = dff['Precio'].mean()
        # Preparo las fechas
        dff['Fecha_Entrega'] = pd.to_datetime(dff['Fecha_Entrega'])
        dff = dff.sort_values(by="Fecha_Entrega")
        dff['fecha'] = dff['Fecha_Entrega'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # convierte el dataframe en json para pasar al html
        js = dff2.to_json(orient='records')
        js = json.loads(js)
        # calculo el importe total vendido de cada dia durante un mes
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m-%Y')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        afecha = []
        aprecio = []
        for index, row in adia_df.iterrows():
            afecha.append(row["fecha"])
            aprecio.append(row['Precio'])
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'transito'
        return render_template('en_transito.html', ventasp=js, logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, cp=cantidad_precios, sp=suma_precios, pp=promedio_precios, mensaje=mensaje, afecha=afecha, aprecio=aprecio)
    else:
        refresh_token()
        return redirect('/en_transito')
    
# *******************************************************************************
# Provincias   ******************************************************************
@app.route('/provincias')
def ordenesp():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Entrega")
        dff = df.groupby("Provincia").agg({"Cantidad": "sum", "Precio": "sum"})
        dff = dff.reset_index()
        # ordeno por mas ventas
        dff = dff.sort_values(by="Precio", ascending=False)
        # convierte el dataframe en json para pasar al html
        js = dff.to_json(orient='records')
        js = json.loads(js)
        #  Crea una lista de diccionarios que contenga los datos de Provincia y precio  y cantidad para chartjs
        aprov = []
        aprecio = []
        acant = []
        for index, row in dff.iterrows():
            aprov.append(row["Provincia"])
            aprecio.append(row['Precio'])
            acant.append(row['Cantidad'])
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'provincias'
        return render_template('provincias.html', ventasp=js, logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, aprov=aprov, aprecio=aprecio, acant=acant)
    else:
        refresh_token()
        return redirect('/provincias')


# *******************************************************************************
# Categorías   ******************************************************************
@app.route('/categorias')
def categorias():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js = pd.merge(base_ventas, base_public[[
                      "id producto", "Imagen", "Ncategoria"]], on="id producto")
        df = js.sort_values(by="Fecha_Aprobada")
        js1 = df.to_json(orient='records')
        #  calculos ultimos 1 dias ****************************************************
        fecha_actual = datetime.now()
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_actual)]
        hoy_cantidad = dff['Precio'].count()
        hoy_importe = dff['Precio'].sum()
        # preparo las base para el grafico de 1 dia
        adia = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        #  Crea una lista de diccionarios que contenga los datos de Categoria y precio para chartjs
        hoy_fecha = []
        hoy_precio = []
        hoy_fecha = adia_df['Ncategoria'].tolist()
        hoy_precio = adia_df['Precio'].tolist()
        #  calculos ultimos 7 dias ****************************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=7)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        cantidad_siete = dff['Precio'].count()
        importe_siete = dff['Precio'].sum()
        # convierte el dataframe en json para pasar al html
        js = dff.to_json(orient='records')
        js7 = json.loads(js)
        # preparo la base para el grafico de 7 dias
        adia = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_fecha = []
        siete_precio = []
        for index, row in adia_df.iterrows():
            siete_fecha.append(row["Ncategoria"])
            siete_precio.append(row['Precio'])
        #  calculos ultimos 30 dias ****************************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        mes_cantidad = dff['Precio'].count()
        mes_importe = dff['Precio'].sum()
        # convierte el dataframe en json para pasar al html
        js = dff.to_json(orient='records')
        js30 = json.loads(js)
        #  preparo la base para el grafico chart
        adia = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        mes_fecha = []
        mes_precio = []
        for index, row in adia_df.iterrows():
            mes_fecha.append(row['Ncategoria'])
            mes_precio.append(row['Precio'])
        #  calculos ultimo año **********************************************************
        # fecha_actual = datetime.now()
        # fecha_7 = fecha_actual - timedelta(days=370)
        # dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        dff=df.copy()
        ano_cantidad = dff['Precio'].count()
        ano_importe = dff['Precio'].sum()
        ano_promedio = dff['Precio'].mean()
        # calculo el importe total vendido de cada mes durante un año
        dff["mes"] = pd.to_datetime(dff["Fecha_Aprobada"]).dt.to_period("M")
        ventas_mes = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        vmes_df = ventas_mes.reset_index()
        # convierte el dataframe en json para pasar al html
        js = dff.to_json(orient='records')
        js1a = json.loads(js)
        texto_menu = 'último Año'
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        ano_fecha = []
        ano_precio = []
        ano_fecha = vmes_df['Ncategoria'].tolist()
        ano_precio = vmes_df['Precio'].tolist()
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'categorias'
        # preparar grafico
        return render_template('categorias.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, mensaje=mensaje, hoy_fecha=hoy_fecha, hoy_precio=hoy_precio, siete_fecha=siete_fecha, siete_precio=siete_precio, js7=js7, mes_fecha=mes_fecha, mes_precio=mes_precio, js30=js30, ano_fecha=ano_fecha, ano_precio=ano_precio, js1a=js1a, ano_cantidad=ano_cantidad, ano_importe=ano_importe, ano_promedio=ano_promedio, hoy_cantidad=hoy_cantidad, hoy_importe=hoy_importe, cantidad_siete=cantidad_siete, importe_siete=importe_siete, mes_cantidad=mes_cantidad, mes_importe=mes_importe, texto_menu=texto_menu)
    else:
        refresh_token()
        return redirect('/categorias')


# *******************************************************************************
# tablas  por año ***************************************************************
@app.route('/tablas')
def tablas():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Entrega")
        # fecha_actual = datetime.now()
        # fecha_7 = fecha_actual - timedelta(days=370)
        # dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        dff=df.copy()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        cont_cantidad = dff['Precio'].count()
        cont_importe = dff['Precio'].sum().round(2)
        # Convierte el DataFrame a una lista de diccionarios
        datos = dff.to_dict('records')
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'tablas'
        return render_template('tablas.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos=datos, cont_cantidad=cont_cantidad, cont_importe=cont_importe)
    else:
        refresh_token()
        return redirect('/tablas')
    

# ******************************************************************************
# tabla mes   ******************************************************************
@app.route('/tabla_mes')
def tabla_mes():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Entrega")
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        cont_cantidad = dff['Precio'].count()
        cont_importe = dff['Precio'].sum().round(2)
        # Convierte el DataFrame a una lista de diccionarios
        datos = dff.to_dict('records')
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'tabla_mes'
        return render_template('tabla_mes.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos=datos, cont_cantidad=cont_cantidad, cont_importe=cont_importe)
    else:
        refresh_token()
        return redirect('/tabla_mes')
    
# *******************************************************************************
# tabla semana   ****************************************************************
@app.route('/tabla_semana')
def tabla_semana():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Entrega")
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=7)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        cont_cantidad = dff['Precio'].count()
        cont_importe = dff['Precio'].sum().round(2)
        # Convierte el DataFrame a una lista de diccionarios
        datos = dff.to_dict('records')
        texto_menu = 'tabla_semana'
        return render_template('tabla_semana.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos=datos, cont_cantidad=cont_cantidad, cont_importe=cont_importe)
    else:
        refresh_token()
        return redirect('/tabla_semana')


# *****************************************************************************
# tabla Categorías   **********************************************************
@app.route('/tabla_categorias')
def tabla_categorias():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen", "Ncategoria"]], on="id producto")
        df = js1.sort_values(by="Fecha_Entrega")
        # 7 días *************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=7)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        cont_cantidad = dff['Precio'].count()
        cont_importe = dff['Precio'].sum().round(2)
        # preparo la base para los datos por categoria
        adia = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        # Convierte el DataFrame a una lista de diccionarios
        datos7 = adia_df.to_dict('records')
        # fin de 7 dias ********************************************************
        # 30 días *************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        cont_cantidad = dff['Precio'].count()
        cont_importe = dff['Precio'].sum().round(2)
        # preparo la base para los datos por categoria
        adia = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        # Convierte el DataFrame a una lista de diccionarios
        datos30 = adia_df.to_dict('records')
        # fin de 30 dias ********************************************************
        # 360 días *************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        cont_cantidad = dff['Precio'].count()
        cont_importe = dff['Precio'].sum().round(2)
        # preparo la base para los datos por categoria
        adia = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        # Convierte el DataFrame a una lista de diccionarios
        datos360 = adia_df.to_dict('records')
        # fin de 360 dias **********************************
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'tabla_categorias'
        return render_template('tabla_categorias.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos7=datos7, datos30=datos30, datos360=datos360, cont_cantidad=cont_cantidad, cont_importe=cont_importe)
    else:
        refresh_token()
        return redirect('/tabla_categorias')


# ******************************************************************************
# tabla Provincias   ***********************************************************
@app.route('/tabla_provincias')
def tabla_provincias():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Entrega")
        dff = df.groupby("Provincia").agg({"Cantidad": "sum", "Precio": "sum"})
        dff = dff.reset_index()
        # ordeno por mas ventas
        dff = dff.sort_values(by="Precio", ascending=False)
        cont_cantidad = dff['Precio'].count()
        cont_importe = dff['Precio'].sum().round(2)
        # Convierte el DataFrame a una lista de diccionarios
        datos = dff.to_dict('records')
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'tabla_provincias'
        return render_template('tabla_provincias.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos=datos, cont_cantidad=cont_cantidad, cont_importe=cont_importe)
    else:
        refresh_token()
        return redirect('/tabla_provincias')


# ******************************************************************************
# grafico **********************************************************************
@app.route('/grafico')
def grafico():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen", "Ncategoria"]], on="id producto")
        df = js1.sort_values(by="Fecha_Aprobada")
        #  calculos ultimos 7 dias ****************************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=7)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        cantidad_siete = dff['Precio'].count()
        importe_siete = dff['Precio'].sum()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # convierte el dataframe en json para pasar al html
        js = dff2.to_json(orient='records')
        js7 = json.loads(js)
        # preparo la base para el grafico de 7 dias fecha y precio
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_fecha = []
        siete_precio = []
        for index, row in adia_df.iterrows():
            siete_fecha.append(row["fecha"])
            siete_precio.append(row['Precio'])
        # preparo la base para el grafico de 7 dias fecha y precio
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adio = dff.groupby("Producto")["Cantidad"].sum().round(2)
        adio_df = adio.reset_index()
        adio1 = adio_df.head(5)
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_prod = []
        siete_prec = []
        for index, row in adio1.iterrows():
            siete_prod.append(row["Producto"])
            siete_prec.append(row['Cantidad'])
        # **************************************************
        #  calculos ultimos 7 dias Categorias *************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=7)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        # preparo la base para el grafico de 7 dias
        adia1 = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        adia1_df = adia1.reset_index()
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_cat = []
        siete_pre = []
        for index, row in adia1_df.iterrows():
            siete_cat.append(row["Ncategoria"])
            siete_pre.append(row['Precio'])
        # ***********************************************
        #  calculo de provincias con mas ventas últimos 7 dias
        fecha_actualp = datetime.now()
        fecha_7p = fecha_actualp - timedelta(days=7)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7p)]
        dffp = dff.groupby("Provincia").agg({"Cantidad": "sum", "Precio": "sum"})
        dffp = dffp.reset_index()
        # ordeno por mas ventas
        dffp = dffp.sort_values(by="Precio", ascending=False).head(5)
        #  Crea una lista de diccionarios que contenga los datos de Provincia y precio  y cantidad para chartjs
        pprov = []
        pprecio = []
        for index, row in dffp.iterrows():
            pprov.append(row["Provincia"])
            pprecio.append(row['Precio'])
        texto_menu = "últimos 7 Días"
        return render_template('/graficos.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, cantidad_siete=cantidad_siete, importe_siete=importe_siete, siete_fecha=siete_fecha, siete_precio=siete_precio, siete_prod=siete_prod, siete_prec=siete_prec, siete_cat=siete_cat, siete_pre=siete_pre, pprov=pprov, pprecio=pprecio, mensaje=mensaje)
    else:
        refresh_token()
        return redirect('/grafico')


# *****************************************************************************
# graficos 30 dias   **********************************************************
@app.route('/graficos_30_dias')
def grafico30():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen", "Ncategoria"]], on="id producto")
        df = js1.sort_values(by="Fecha_Aprobada")
        #  calculos ultimos Año ****************************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        cantidad_siete = dff['Precio'].count()
        importe_siete = dff['Precio'].sum()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # convierte el dataframe en json para pasar al html
        js = dff2.to_json(orient='records')
        js7 = json.loads(js)
        # preparo la base para el grafico de 30 dias fecha y precio
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adia = dff.groupby("fecha")["Precio"].sum().round(2)
        adia_df = adia.reset_index()
        adia_df['fecha'] = pd.to_datetime(adia_df['fecha']).dt.strftime('%d-%m')
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_fecha = []
        siete_precio = []
        for index, row in adia_df.iterrows():
            siete_fecha.append(row["fecha"])
            siete_precio.append(row['Precio'])
        # aca Cambiar a Cantidad !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
        # preparo la base para el grafico de 30 dias  Producto y precio
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adio = dff.groupby("Producto")["Cantidad"].sum().round(2)
        adio_df = adio.reset_index()
        adio1 = adio_df.head(5)
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_prod = []
        siete_prec = []
        for index, row in adio1.iterrows():
            siete_prod.append(row["Producto"])
            siete_prec.append(row['Cantidad'])
        # **************************************************
        #  calculos ultimos 30 dias Categorias *************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        # preparo la base para el grafico de 7 dias
        adia1 = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        adia1_df = adia1.reset_index()
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_cat = []
        siete_pre = []
        for index, row in adia1_df.iterrows():
            siete_cat.append(row["Ncategoria"])
            siete_pre.append(row['Precio'])
        # ***********************************************
        #  calculo de provincias con mas ventas últimos 30 dias
        fecha_actualp = datetime.now()
        fecha_7p = fecha_actualp - timedelta(days=30)
        dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7p)]
        dffp = dff.groupby("Provincia").agg({"Cantidad": "sum", "Precio": "sum"})
        dffp = dffp.reset_index()
        # ordeno por mas ventas
        dffp = dffp.sort_values(by="Precio", ascending=False).head(5)
        #  Crea una lista de diccionarios que contenga los datos de Provincia y precio  y cantidad para chartjs
        pprov = []
        pprecio = []
        for index, row in dffp.iterrows():
            pprov.append(row["Provincia"])
            pprecio.append(row['Precio'])
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = "últimos 30 Días"
        return render_template('/graficos_30_dias.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, cantidad_siete=cantidad_siete, importe_siete=importe_siete, siete_fecha=siete_fecha, siete_precio=siete_precio, siete_prod=siete_prod, siete_prec=siete_prec, siete_cat=siete_cat, siete_pre=siete_pre, pprov=pprov, pprecio=pprecio, mensaje=mensaje)
    else:
        refresh_token()
        return redirect('/graficos_30_dias')


# *****************************************************************************
# graficos del año   **********************************************************
@app.route('/graficos_año')
def graficoaño():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[
                       "id producto", "Imagen", "Ncategoria"]], on="id producto")
        df = js1.sort_values(by="Fecha_Aprobada")
        #  calculos ultimos 365 dias ****************************************************
        # fecha_actual = datetime.now()
        # fecha_7 = fecha_actual - timedelta(days=370)
        # dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        dff=df.copy()
        cantidad_siete = dff['Precio'].count()
        importe_siete = dff['Precio'].sum()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff2 = dff.copy()
        dff2['fecha'] = pd.to_datetime(dff2['fecha']).dt.strftime('%d-%m-%Y')
        # convierte el dataframe en json para pasar al html
        js = dff2.to_json(orient='records')
        js7 = json.loads(js)
        # ***************************************************************
        # preparo la base para el grafico de 365 dias Productos mas vendidos
        dff['fecha'] = pd.to_datetime(dff['fecha'])
        adio = dff.groupby("Producto")["Cantidad"].sum().round(2)
        adio_df = adio.reset_index()
        adio1 = adio_df.head(5)
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_prod = []
        siete_prec = []
        for index, row in adio1.iterrows():
            siete_prod.append(row["Producto"])
            siete_prec.append(row['Cantidad'])
        # **************************************************
        #  calculos ultimos 365 dias Categorias *************************
        # fecha_actual = datetime.now()
        # fecha_7 = fecha_actual - timedelta(days=370)
        # dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        dff=df.copy()
        # preparo la base para el grafico de 365 dias
        adia1 = dff.groupby("Ncategoria")["Precio"].sum().round(2)
        adia1_df = adia1.reset_index()
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_cat = []
        siete_pre = []
        for index, row in adia1_df.iterrows():
            siete_cat.append(row["Ncategoria"])
            siete_pre.append(row['Precio'])
        # ***********************************************
        #  calculo de provincias con mas ventas últimos 365 dias
        # fecha_actualp = datetime.now()
        # fecha_7p = fecha_actualp - timedelta(days=370)
        # dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7p)]
        dff=df.copy()
        dffp = dff.groupby("Provincia").agg({"Cantidad": "sum", "Precio": "sum"})
        dffp = dffp.reset_index()
        # ordeno por mas ventas
        dffp = dffp.sort_values(by="Precio", ascending=False).head(5)
        #  Crea una lista de diccionarios que contenga los datos de Provincia y precio  y cantidad para chartjs
        pprov = []
        pprecio = []
        for index, row in dffp.iterrows():
            pprov.append(row["Provincia"])
            pprecio.append(row['Precio'])
        #  calculos ultimo año **********************************************************
        # fecha_actual = datetime.now()
        # fecha_7 = fecha_actual - timedelta(days=370)
        # dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7)]
        dff=df.copy()
        # Preparo las fechas a(%d-%m-%Y)
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff = dff.sort_values(by="Fecha_Aprobada")
        dff['fecha'] = dff['Fecha_Aprobada'].dt.date
        dff['fecha'] = pd.to_datetime(dff['fecha']).dt.strftime('%d-%m-%Y')
        # calculo el importe total vendido de cada mes durante un año
        dff["mes"] = pd.to_datetime(dff["Fecha_Aprobada"]).dt.to_period("M")
        ventas_mes = dff.groupby("mes")["Precio"].sum().round(2)
        vmes_df = ventas_mes.reset_index()
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        siete_fecha = []
        siete_precio = []
        for index, row in vmes_df.iterrows():
            siete_fecha = vmes_df['mes'].dt.strftime('%m-%Y').tolist()
            siete_precio = vmes_df['Precio'].tolist()
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = "último Año"
        return render_template('/graficos_año.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, cantidad_siete=cantidad_siete, importe_siete=importe_siete, siete_fecha=siete_fecha, siete_precio=siete_precio, siete_prod=siete_prod, siete_prec=siete_prec, siete_cat=siete_cat, siete_pre=siete_pre, pprov=pprov, pprecio=pprecio, mensaje=mensaje)
    else:
        refresh_token()
        return redirect('/graficos_añs')


# **************************************************************************
# graficos del mapa distribucion por provincias  ***************************
@app.route('/distribucion_por_provincia')
def distrib_prov():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[ "id producto", "Imagen"]], on="id producto")
        df = js1.sort_values(by="Fecha_Aprobada")
        # ***********************************************
        # fecha_actualp = datetime.now()
        # fecha_7p = fecha_actualp - timedelta(days=370)
        # dff = df.loc[df['Fecha_Aprobada'] >= str(fecha_7p)]
        dff=df.copy()
        # Formatear los importes con dos decimales
        dff['Precio'] = dff['Precio'].apply(lambda x: '{:.2f}'.format(x))
        # convierte el dataframe en json para pasar al html
        js7 = dff.to_dict(orient='records')
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = "por provincia"
        return render_template('/distribpp.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, js7=js7)
    else:
        refresh_token()
        return redirect('/distribucion_por_provincia')


# ***********************************************************************
# importes de la aplicacion  ********************************************
@app.route('/precios')
def precios():
    return render_template('precios.html', p_bronce=precio.bronce, p_plata=precio.plata, p_platino=precio.platino, p_oro=precio.oro)
    
    
# ************************************************************************
# fin del periodo de prueba  *********************************************
@app.route('/fin_prueba')
def fin_prueba():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        #  calculos ultimos 30 dias ******************************************
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = base_ventas.loc[base_ventas['Fecha_Aprobada'] >= str(fecha_7)]
        cant_ventas = dff['Precio'].count()
        if cant_ventas <= 100:
            precio.a_cobrar = precio.bronce
            precio.metal = "BRONCE"
        elif cant_ventas <= 250:
            precio.a_cobrar = precio.plata
            precio.metal = "PLATA"
        elif cant_ventas <= 500:
            precio.a_cobrar = precio.platino
            precio.metal = "PLATINO"
        elif cant_ventas > 500:
            precio.a_cobrar = precio.oro
            precio.metal = "ORO"
        return render_template('fin_prueba.html',mail=Usuario.us_user, logo=Usuario.us_logo, nombre=Usuario.us_nick, cant_ventas=cant_ventas, importe_app=precio.a_cobrar, metal=precio.metal, p_bronce=precio.bronce, p_plata=precio.plata, p_platino=precio.platino, p_oro=precio.oro)
    else:
        refresh_token()
        return redirect('/fin_prueba')


# ******************************************************************************
# contratar por pago mensual  **************************************************
@app.route('/contratar')
def contratar():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        # // al contratar mostrar una pagina con importe a pagar y registrar el pago
        base_ventas = Usuario.base_ventas
        if base_ventas.empty== True:
            cant_ventas = 0
        else:
            #  calculos ultimos 30 dias *****************************
            fecha_actual = datetime.now()
            fecha_7 = fecha_actual - timedelta(days=30)
            dff = base_ventas.loc[base_ventas['Fecha_Aprobada'] >= str(fecha_7)]
            cant_ventas = dff['Precio'].count()
        if cant_ventas <= 100:
            importe_app = precio.bronce
            metal = "BRONCE"
        elif cant_ventas <= 250:
            importe_app = precio.plata
            metal = "PLATA"
        elif cant_ventas <= 500:
            importe_app = precio.platino
            metal = "PLATINO"
        elif cant_ventas > 500:
            importe_app = precio.oro
            metal = "ORO"
        # query = f"SELECT fecha, importe FROM pagos WHERE cliente_id = {cliente_id} ORDER BY fecha DESC LIMIT 1"
        conexion = conectar_db()
        cursor = conexion.execute(
            "SELECT  fecha, importe FROM pagos WHERE codigo = ? ORDER BY fecha DESC LIMIT 1", [Usuario.us_user_id])
        pagos = cursor.fetchall()

        if pagos:
            # Si se encontraron datos
            titulo = 'Cuota mes '+ str(pagos)
        else:
            # no se encontraron datos
            titulo= 'Primer Cuota'
        conexion.commit()
        return render_template('mp.html',nombre1=Usuario.us_user,metal=metal, importe= importe_app,logo=Usuario.us_logo, nombre=Usuario.us_nick, titulo=titulo)
    else:
        refresh_token()
        return redirect('/contratar')


# ***************************************************************************
# Contacto  *****************************************************************
@app.route('/contacto', methods=["GET", "POST"])
def contacto():
    if request.method == "POST":
        # Se obtienen los datos enviados por el usuario
        nombre = request.form["nombre"]
        email = request.form["email"]
        mensaje = request.form["mensaje"]
        if nombre == "" or email == "":
            return redirect(url_for('contacto'))
        # Se agregan los datos a la base de datos ******************
        conexion = conectar_db()
        fecha_actual = date.today()
        conexion.execute("INSERT INTO contacto (fecha, nombre, email, mensaje) VALUES (?, ?, ?, ?)", [
                         fecha_actual, nombre, email, mensaje])
        conexion.commit()
        return redirect('/usuario')
    else:
        return render_template('/contacto.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)

# *****************************************************************************
# competencia  ****************************************************************
@app.route('/competencia2')
def competencia2():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        conexion = conectar_db()
        cursor = conexion.execute(
            "SELECT * FROM competencia WHERE codigo = ?", [Usuario.us_user_id])
        comp = cursor.fetchall()
        largo_comp = len(comp)
        conexion.commit()
        if largo_comp == 0:
            return render_template('/competencia_info.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)
        if largo_comp > 3:
            flash("Ya existen los 3 competidores")
            return render_template('/competencia.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)
        # Si 1 2 o 3 leer los nick de los competidores y pasarlos a competencia.html
        art_final = []
        # for row in comp:
        nick1=comp[0][1]
        nick2=""
        nick3=""
        if largo_comp==2:
            nick2=comp[1][1]
            nick3=" "
        if largo_comp==3:
            nick2=comp[1][1]
            nick3=comp[2][1]
        url = 'https://api.mercadolibre.com/sites/MLA/search?nickname='+str(nick3)
        headers = CaseInsensitiveDict()
        headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
        artic= requests.get(url, headers=headers)
        articulo = artic.json()
        seller=articulo['seller']
        # calcular fecha de inicio como vender********************************
        fechadesde = seller['registration_date']
        fecha = datetime.strptime(fechadesde[:19], "%Y-%m-%dT%H:%M:%S")
        fecha_formateada = fecha.strftime("%Y, %m %d")
        fecha_actual = date.today()
        fech = parser.parse(fecha_formateada)
        diferencia = fecha_actual.year - fech.date().year
        anios = str(diferencia)
        #calcular el color de reputacion
        rep = seller['seller_reputation']['level_id']
        repu = rep[0:1]
        if repu == '1':
            reputacion = repu + ' Rojo'
        elif repu == '2':
            reputacion = repu + ' Naranja'
        elif repu == '3':
            reputacion = repu + ' Amarilo'
        elif repu == '4':
            reputacion = repu + ' Verde Claro'
        elif repu == '5':
            reputacion = repu + ' Verde'
        arti2 = articulo['results']
        arti1 = articulo['paging']
        venpp1 = arti1['total']
        art_final=arti2
        indice = 50
        while indice <=venpp1:
            url = 'https://api.mercadolibre.com/sites/MLA/search?nickname='+str(nick3)+'&offset='+str(indice)
            headers = CaseInsensitiveDict()
            headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
            artic2= requests.get(url, headers=headers)
            artic3 = artic2.json()
            artic4 = artic3['results']
            art_final.extend(artic4)
            indice += 50
        compet1 = art_final
        return render_template('/competencia.html',public=venpp1, logo=Usuario.us_logo, nombre=Usuario.us_nick, competidor1=compet1, seller=seller, fecha = anios, reputacion=reputacion,nick1=nick1, nick2=nick2, nick3=nick3, texto_menu ="tres", largo=largo_comp)
    else:
        refresh_token()
        return redirect('/competencia2')


# *****************************************************************************
# competencia  ****************************************************************
@app.route('/competencia1')
def competencia1():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        conexion = conectar_db()
        cursor = conexion.execute(
            "SELECT * FROM competencia WHERE codigo = ?", [Usuario.us_user_id])
        comp = cursor.fetchall()
        largo_comp = len(comp)
        conexion.commit()
        if largo_comp == 0:
            return render_template('/competencia_info.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)
        if largo_comp > 3:
            flash("Ya existen los 3 competidores")
            return render_template('/competencia.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)
        # Si 1 2 o 3 leer los nick de los competidores y pasarlos a competencia.html
        art_final = []
        # for row in comp:
        nick1=comp[0][1]
        nick2=""
        nick3=""
        if largo_comp==2:
            nick2=comp[1][1]
            nick3=" "
        if largo_comp==3:
            nick2=comp[1][1]
            nick3=comp[2][1]
        url = 'https://api.mercadolibre.com/sites/MLA/search?nickname='+str(nick2)
        headers = CaseInsensitiveDict()
        headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
        artic= requests.get(url, headers=headers)
        articulo = artic.json()
        seller=articulo['seller']
        # calcular fecha de inicio como vender********************************
        fechadesde = seller['registration_date']
        fecha = datetime.strptime(fechadesde[:19], "%Y-%m-%dT%H:%M:%S")
        fecha_formateada = fecha.strftime("%Y, %m %d")
        fecha_actual = date.today()
        fech = parser.parse(fecha_formateada)
        diferencia = fecha_actual.year - fech.date().year
        anios = str(diferencia)
        #calcular el color de reputacion
        rep = seller['seller_reputation']['level_id']
        repu = rep[0:1]
        if repu == '1':
            reputacion = repu + ' Rojo'
        elif repu == '2':
            reputacion = repu + ' Naranja'
        elif repu == '3':
            reputacion = repu + ' Amarilo'
        elif repu == '4':
            reputacion = repu + ' Verde Claro'
        elif repu == '5':
            reputacion = repu + ' Verde'
        arti2 = articulo['results']
        arti1 = articulo['paging']
        venpp1 = arti1['total']
        art_final=arti2
        indice = 50
        while indice <=venpp1:
            url = 'https://api.mercadolibre.com/sites/MLA/search?nickname='+str(nick2)+'&offset='+str(indice)
            headers = CaseInsensitiveDict()
            headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
            artic2= requests.get(url, headers=headers)
            artic3 = artic2.json()
            artic4 = artic3['results']
            art_final.extend(artic4)
            indice += 50
        compet1 = art_final
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        return render_template('/competencia.html',public=venpp1, logo=Usuario.us_logo, nombre=Usuario.us_nick, competidor1=compet1, seller=seller, fecha = anios, reputacion=reputacion,nick1=nick1, nick2=nick2, nick3=nick3, texto_menu ="dos", largo=largo_comp)
    else:
        refresh_token()
        return redirect('/competencia1')


# ***************************************************************************
# competencia principal  ****************************************************
@app.route('/competencia')
def competencia():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        conexion = conectar_db()
        cursor = conexion.execute(
            "SELECT * FROM competencia WHERE codigo = ?", [Usuario.us_user_id])
        comp = cursor.fetchall()
        largo_comp = len(comp)
        conexion.commit()
        if largo_comp == 0:
            return render_template('/competencia_info.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)
        if largo_comp > 3:
            flash("a existen los 3 competidores")
            return render_template('/competencia.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)
        # Si 1 2 o 3 leer los nick de los competidores y pasarlos a competencia.html
        art_final = []
        # for row in comp:
        nick1=comp[0][1]
        nick2=""
        nick3=""
        if largo_comp==2:
            nick2=comp[1][1]
            nick3=" "
        if largo_comp==3:
            nick2=comp[1][1]
            nick3=comp[2][1]
        url = 'https://api.mercadolibre.com/sites/MLA/search?nickname='+str(nick1)
        headers = CaseInsensitiveDict()
        headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
        artic= requests.get(url, headers=headers)
        articulo = artic.json()
        seller=articulo['seller']
        # calcular fecha de inicio como vender********************************
        fechadesde = seller['registration_date']
        fecha = datetime.strptime(fechadesde[:19], "%Y-%m-%dT%H:%M:%S")
        fecha_formateada = fecha.strftime("%Y, %m %d")
        fecha_actual = date.today()
        fech = parser.parse(fecha_formateada)
        diferencia = fecha_actual.year - fech.date().year
        anios = str(diferencia)
        #calcular el color de reputacion
        rep = seller['seller_reputation']['level_id']
        repu = rep[0:1]
        if repu == '1':
            reputacion = repu + ' Rojo'
        elif repu == '2':
            reputacion = repu + ' Naranja'
        elif repu == '3':
            reputacion = repu + ' Amarilo'
        elif repu == '4':
            reputacion = repu + ' Verde Claro'
        elif repu == '5':
            reputacion = repu + ' Verde'
        arti2 = articulo['results']
        arti1 = articulo['paging']
        venpp1 = arti1['total']
        art_final=arti2
        indice = 50
        while indice <=venpp1:
            url = 'https://api.mercadolibre.com/sites/MLA/search?nickname='+str(nick1)+'&offset='+str(indice)
            headers = CaseInsensitiveDict()
            headers["Authorization"] = "Bearer "+str(Usuario.us_access_token)
            artic2= requests.get(url, headers=headers)
            artic3 = artic2.json()
            artic4 = artic3['results']
            art_final.extend(artic4)
            indice += 50
        compet1 = art_final
        return render_template('/competencia.html',public=venpp1, logo=Usuario.us_logo, nombre=Usuario.us_nick, competidor1=compet1, seller=seller, fecha = anios, reputacion=reputacion,nick1=nick1, nick2=nick2, nick3=nick3, texto_menu ="uno", largo=largo_comp, mensaje= mensaje)
    else:
        refresh_token()
        return redirect('/competencia')


# *************************************************************************
# competencia agregar competidor ******************************************
@app.route('/competencia_nick')
def competencia_nick():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        return render_template('/competencia_nick.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)
    else:
        refresh_token()
        return redirect('/competencia_nick')


# ***************************************************************************
# competencia eleinar un competidor  ****************************************
@app.route('/eliminar', methods=["POST"])
def eliminar():
    nombre_elim=request.form["elemento_a_borrar"]
    conexion = conectar_db()
    cursor = conexion.execute(
        "DELETE FROM competencia WHERE competidor = ? and codigo = ?", [nombre_elim, Usuario.us_user_id])
    comp = cursor.fetchall()
    if comp:
        flash('No se pudo Borrar el competidor')
    else:
        flash('Competidor '+str(nombre_elim)+' Eliminado')
    conexion.commit()
    return redirect('/competencia')

# ***************************************************************************
# comparar competidor con mis publicaciones  ********************************
@app.route('/comparar', methods=["POST"])
def comparar():
    if request.method == "POST":
        base_public = Usuario.base_public
        # convierte el dataframe en json para pasar al html
        js = base_public.to_json(orient='records')
        compet=request.form["compet"]
        titulo=request.form["titulo"]
        foto=request.form["foto"]
        precio=request.form["precio"] 
        precio_a=float(precio)
        vendidas=request.form["vendidas"]
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        return render_template('comparar_competidor.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, titulo=titulo, foto=foto, precio=precio_a, vendidas=vendidas, compet=compet, js=js)
    else:
        return redirect('/competencia')

# ***************************************************************************
# competidor ver si el nick es valido y agregarlo  ***************************
@app.route('/vernick', methods=["GET", "POST"])
def vernick():
    if "username" not in session:
        return redirect(url_for('login'))
    if request.method == "POST":
        nombre_nick = request.form["nickname"]
        # buscar en la base si esta ya escrito !!!****************************
        conexion = conectar_db()
        cursor = conexion.execute(
            "SELECT * FROM competencia WHERE competidor = ?", [nombre_nick])
        compn = cursor.fetchone()
        conexion.commit()
        if compn:
            flash("Este competidor ya esta agregado")
            return render_template('competencia_nick.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)
        else:
            url = 'https://api.mercadolibre.com/sites/MLA/search?nickname=' + str(nombre_nick)
            response = requests.get(url)
            resultado = response.content
            y = json.loads(resultado)
            try:
                y['seller']
                conexion = conectar_db()
                conexion.execute("INSERT INTO competencia (codigo, competidor) VALUES (?, ?)", [
                                 Usuario.us_user_id, nombre_nick])
                conexion.commit()
                return redirect('/competencia')
            except:
                flash('Este competidor no es valido')
                return render_template('/competencia_nick.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)
    else:
        mensaje = activo()
    if mensaje == "Pasado":
        return redirect('/fin_prueba')
    if mensaje == "Atrasado":
        return redirect('/contratar')
    if mensaje == "Baja":
        return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
    if mensaje == "Sin Datos":
        return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
    return render_template('/competencia_nick.html', logo=Usuario.us_logo, nombre=Usuario.us_nick)

# ***************************************************************************
# clientes  *****************************************************************
@app.route('/clientes')
def clientes():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[ "id producto", "Imagen"]], on="id producto")
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=30)
        dff = js1.loc[js1['Fecha_Aprobada'] >= str(fecha_7)]
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        dff = dff.sort_values(by="Nombre_comprad")
        # convierte el dataframe en json para pasar al html
        js = dff.to_json(orient='records')
        js = json.loads(js)
        #  Crea una lista de diccionarios que contenga los datos de Provincia y precio  y cantidad para chartjs
        cont_cantidad = dff['Precio'].count()
        cont_importe = dff['Precio'].sum().round(2)
        texto_menu = 'mes'
        return render_template('clientes.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos=js, cont_cantidad=cont_cantidad, cont_importe=cont_importe)
    else:
        refresh_token()
        return redirect('/clientes')


# **************************************************************************
# clientes en el año  ******************************************************
@app.route('/clientes_anio')
def clientes_anio():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[ "id producto", "Imagen"]], on="id producto")
        fecha_actual = datetime.now()
        fecha_7 = fecha_actual - timedelta(days=370)
        dff = js1.loc[js1['Fecha_Aprobada'] >= str(fecha_7)]
        # dff=df.copy()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        dff = dff.sort_values(by="Nombre_comprad")
        # convierte el dataframe en json para pasar al html
        js = dff.to_json(orient='records')
        js = json.loads(js)
        #  Crea una lista de diccionarios que contenga los datos de Provincia y precio  y cantidad para chartjs
        cont_cantidad = dff['Precio'].count()
        cont_importe = dff['Precio'].sum().round(2)
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'mes'
        return render_template('clientes_anio.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos=js, cont_cantidad=cont_cantidad, cont_importe=cont_importe)
    else:
        refresh_token()
        return redirect('/clientes_anio')
    

# *************************************************************************
# clientes reincidentes  **************************************************
@app.route('/reincidentes')
def reincidente():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[["id producto", "Imagen"]], on="id producto")
        # fecha_actual = datetime.now()
        # fecha_7 = fecha_actual - timedelta(days=370)
        # dff = js1.loc[js1['Fecha_Aprobada'] >= str(fecha_7)]
        dff=js1.copy()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        def count_compras(x):
            return len(x)
        cms = dff[dff.duplicated(subset='Nombre_comprad', keep=False)]
        cms = cms.sort_values(by='Nombre_comprad')
        # convierte el dataframe en json para pasar al html
        js = cms.to_json(orient='records')
        js = json.loads(js)
        #  Crea una lista de diccionarios que contenga los datos de Provincia y precio  y cantidad para chartjs
        cont_cantidad = cms['Precio'].count()
        cont_importe = cms['Precio'].sum().round(2)
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'reins'
        return render_template('reincidentes.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos=js, cont_cantidad=cont_cantidad, cont_importe=cont_importe)
    else:
        refresh_token()
        return redirect('/reincidentes')


# *****************************************************************************
# clientes ciudad  ************************************************************
@app.route('/clientes_ciudad')
def clientes_ciudad():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[ "id producto", "Imagen"]], on="id producto")
        # fecha_actual = datetime.now()
        # fecha_7 = fecha_actual - timedelta(days=370)
        # dff = js1.loc[js1['Fecha_Aprobada'] >= str(fecha_7)]
        dff=js1.copy()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        ver = dff.groupby("Ciudad").agg(
        Cantidad=("Cantidad", "count"),  # Agrega la cuenta de la columna "Cantidad"
        Provincia=("Provincia", "first"),  # Agrega la primera instancia de la columna "Provincia"
        id=("Orden id", "first")
        ).reset_index()
        ver.sort_values('Cantidad', ascending=False, inplace=True)
        # convierte el dataframe en json para pasar al html
        js = ver.to_json(orient='records')
        js = json.loads(js)
        #  Crea una lista de diccionarios que contenga los datos de Provincia y precio  y cantidad para chartjs
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'ciudad'
        return render_template('clientes_ciudad.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos=js)
    else:
        refresh_token()
        return redirect('/clientes_ciudad')


# *****************************************************************************
# clientes por ciudad  ********************************************************
@app.route('/por_ciudad', methods=['POST'])
def por_ciudad():
    if request.method == "POST":
        ciudad = request.form["Ciudad"]
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[["id producto", "Imagen"]], on="id producto")
        ver1= js1[js1['Ciudad'] == ciudad]
        # Preparo las fechas
        ver1['Fecha_Aprobada'] = pd.to_datetime(ver1['Fecha_Aprobada'])
        ver1['Fecha_Aprobada'] = ver1['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        ver1['fecha'] = ver1['Fecha_Aprobada']
        # convierte el dataframe en json para pasar al html
        js2 = ver1.to_json(orient='records')
        js3 = json.loads(js2)
        cont_cantidad = ver1['Precio'].count()
        cont_importe = ver1['Precio'].sum().round(2)
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'ciudad'
        return render_template('clientes_por_ciudad.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, datos= js3, mensaje=mensaje, cont_cantidad=cont_cantidad, cont_importe=cont_importe, texto_menu= texto_menu, ciuda=ciudad)
    else:
        return redirect('/clientes_ciudad')

# *********************************************************************************
# clientes de provincias  *********************************************************
@app.route('/clientes_provincias')
def clientes_provincia():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[[ "id producto", "Imagen"]], on="id producto")
        # fecha_actual = datetime.now()
        # fecha_7 = fecha_actual - timedelta(days=370)
        # dff = js1.loc[js1['Fecha_Aprobada'] >= str(fecha_7)]
        dff=js1.copy()
        # Preparo las fechas
        dff['Fecha_Aprobada'] = pd.to_datetime(dff['Fecha_Aprobada'])
        dff['Fecha_Aprobada'] = dff['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        dff['fecha'] = dff['Fecha_Aprobada']
        ver = dff.groupby("Provincia").agg({'Ciudad': 'first','Nombre_comprad': 'first','Orden id': 'first','Direccion': 'first', 'Cantidad': 'count'}).reset_index()
        ver.sort_values('Cantidad', ascending=False, inplace=True)
        # convierte el dataframe en json para pasar al html
        js = ver.to_json(orient='records')
        js = json.loads(js)
        #  Crea una lista de diccionarios que contenga los datos de Provincia y precio  y cantidad para chartjs
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'provincias'
        return render_template('clientes_provincia.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, datos=js)
    else:
        refresh_token()
        return redirect('/clientes_provincias')


# *******************************************************************************
# clientes por provincias  ******************************************************
@app.route('/por_provincia', methods=['POST'])
def por_provincia():
    if request.method == "POST":
        prov = request.form["Provincia"]
        base_ventas = Usuario.base_ventas
        base_public = Usuario.base_public
        js1 = pd.merge(base_ventas, base_public[["id producto", "Imagen"]], on="id producto")
        ver1= js1[js1['Provincia'] == prov]
        # Preparo las fechas
        ver1['Fecha_Aprobada'] = pd.to_datetime(ver1['Fecha_Aprobada'])
        ver1['Fecha_Aprobada'] = ver1['Fecha_Aprobada'].dt.strftime('%d %B %Y')
        ver1['fecha'] = ver1['Fecha_Aprobada']
        # convierte el dataframe en json para pasar al html
        js2 = ver1.to_json(orient='records')
        js3 = json.loads(js2)
        cont_cantidad = ver1['Precio'].count()
        cont_importe = ver1['Precio'].sum().round(2)
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'provincias'
        return render_template('clientes_por_provincia.html', logo=Usuario.us_logo, nombre=Usuario.us_nick, datos= js3, mensaje=mensaje, cont_cantidad=cont_cantidad, cont_importe=cont_importe, texto_menu= texto_menu, prov=prov)
    else:
        return redirect('/clientes_provincias')

# **********************************************************************************
# Notificaciones de ventas y pagos *************************************************
@app.route('/notificaciones.html', methods=['POST'])
def notificaciones():
    # Verificar que se reciba un POST correcto
    if request.method == 'POST' and request.json:
        data = request.get_json()
        df = pd.json_normalize(data)
        try:
            if data['topic'] == "orders_v2":
                try:
                    df_existente = pd.read_csv("/home/datosml/scv/notif_ventas.scv")
                except:
                    # Si el archivo no existe, crea un DataFrame vacío
                    df_existente = pd.DataFrame()

                # Concatenar el nuevo DataFrame con el DataFrame existente
                df_final = pd.concat([df_existente, df], ignore_index=True)

                # Guardar el DataFrame resultante en el archivo CSV
                df_final.to_csv("/home/datosml/scv/notif_ventas.scv", index=False)
                response = make_response('Callback received', 200)
                return response
        except:
            try:
                if data['action'] == "payment.created":
                    try:
                        df_existente = pd.read_csv("/home/datosml/scv/notif_pagos.scv")
                    except:
                        # Si el archivo no existe, crea un DataFrame vacío
                        df_existente = pd.DataFrame()

                    # Concatenar el nuevo DataFrame con el DataFrame existente
                    df_final = pd.concat([df_existente, df], ignore_index=True)

                    # Guardar el DataFrame resultante en el archivo CSV
                    df_final.to_csv("/home/datosml/scv/notif_pagos.scv", index=False)
                    response = make_response('Callback received', 200)
                    return response
            except:
                try:
                    df_existente = pd.read_csv("/home/datosml/scv/notificaciones.scv")
                except:
                    # Si el archivo no existe, crea un DataFrame vacío
                    df_existente = pd.DataFrame()
                    # Concatenar el nuevo DataFrame con el DataFrame existente
                    df_final = pd.concat([df_existente, df], ignore_index=True)
                    # Guardar el DataFrame resultante en el archivo CSV
                    df_final.to_csv("/home/datosml/scv/notificacioness.scv", index=False)
                response = make_response('Callback received', 400)
                return response
    else:
        # Si no es un POST válido, retornar un error
        response = make_response('Callback received', 400)
        return response
    
# borrar este
# Notificaciones de pagos  *************************** ver de sacar con las pruebas ****
@app.route('/notificaciones_pagos.html', methods=['POST'])
def notificaciones_cobros():
    # Verificar que se reciba un POST correcto
    if request.method == 'POST' and request.json:
        data = request.get_json()
        df = pd.json_normalize(data)
        # Cargar el archivo CSV existente (si existe)
        try:
            df_existente = pd.read_csv("/home/datosml/scv/notificaciones_pago.csv")
        except:
            # Si el archivo no existe, crea un DataFrame vacío
            df_existente = pd.DataFrame()
        # Concatenar el nuevo DataFrame con el DataFrame existente
        df_final = pd.concat([df_existente, df], ignore_index=True)
        # Guardar el DataFrame resultante en el archivo CSV
        df_final.to_csv("/home/datosml/scv/notificaciones_pago.csv", index=False)
        
        url='https://api.mercadopago.com/v1/payments/'+str(data.id)
        headers = {'Authorization': 'Bearer TEST-8577508899565354-042209-78598c9dac96691b4493ac747a8aa671-10284537'}
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            dato = response.json()
            pagodf = pd.json_normalize(dato)
            pagodf.to_csv("/home/datosml/scv/pagos.csv", index=False)
            #acentar pago
            print("notificaciones")
            print(dato)
        response = make_response('Callback received', 200)
        return response
    else:
        # Si no es un POST válido, retornar un error
        response = make_response('Callback received', 400)
        return response

# **********************************************************************************
# crear preferencias de pago  ******************************************************
@app.route('/create_preference', methods=['POST'])
def create_preference():
    if request.method == 'POST': # and request.json:
        # Add Your credentials
        sdk = mercadopago.SDK("TEST-8577508899565354-042209-78598c9dac96691b4493ac747a8aa671-10284537")
        # Create an item in the preference
        preference_data = {
            "purpose": "wallet_purchase",
            "items": [
                {
                    "id": precio.metal,
                    "title": "Cuota Datos",
                    "quantity": 1,
                    "unit_price": precio.a_cobrar
                }
            ],
            "back_urls": {
                "success": "https://silviomacc.pythonanywhere.com/pago_aprobado",
                "failure": "https://silviomacc.pythonanywhere.com/pago_desaprobado",
                "pending": "https://silviomacc.pythonanywhere.com/pago_desaprobado"
            },
            "auto_return": "approved",
            "binary_mode": True
        }
        
        preference_response = sdk.preference().create(preference_data)
        preference = preference_response["response"] 
        return preference
    else:
        # Si no es un POST válido, retornar un error
        response = make_response('Callback received', 400)
        return response

# ************************************************************************************       
# bienvenido  actualiza los datos de las bases desde meli  ***************************
@app.route('/bienvenido')
def cargando():
    return render_template('/bienvenido.html')

# ************************************************************************************
# olvide la contraseña  **************************************************************
@app.route('/olvide_contraseña')
def olvide_contraseña():
    return render_template('/rec_contraseña_mail.html')

# *************************************************************************************
# html mail  de usuario para enviar el mailcambiar clave ******************************
@app.route('/rec_email', methods=['POST'])
def rec_email():
    if request.method == "POST":
        devol = request.form["username"]
        # verificar si el mail esta en la base de datos
        # si esta eniar un mail con la pagina para colocar las contraseñas nuevas /cambio_contraseña
        conexion = conectar_db()
        cursor = conexion.execute(
            "SELECT * FROM usuarios WHERE username = ?", [devol])
        if cursor.fetchone():
            Usuario.us_user = devol
            return redirect("/enviar_correo_contraseña")
        else:
            return render_template('rec_contraseña_mail.html', error= 'ese mail no esta registrado')
    else:
        return render_template('rec_contraseña_mail.html', error = 'error al procesar intente de nuevo')

# ***************************************************************************************
# cambio de contraseña html *************************************************************
@app.route('/cambio_contraseña') # pasar este link para cambiar la contraseña
def cambio_contraseña():
    return render_template('rec_contraseña.html')

# ***************************************************************************************
# Guradar Contraseña ********************************************************************
@app.route('/guardar_contrasaeña_nueva', methods=['POST'])
def guardar_contraseña_nueva():
    if request.method == "POST":
        contra = request.form["password"]
        contra1 = request.form["password1"]
        if contra == contra1:
            conexion = conectar_db()
            cursor = conexion.execute()
            password_hash = hashlib.sha256(
                contra.encode('utf-8')).hexdigest()
            Usuario.us_pass = password_hash
            conexion.execute("UPDATE usuarios SET password= ? WHERE codigo=?", [password_hash, Usuario.us_user_id])
            conexion.commit()
            return redirect(url_for('login'))
        else:
            return render_template('rec_contraseña_mail.html', error = 'las contraseñas deben ser iguales')
    else:
        return render_template('rec_contraseña_mail.html', error = 'error al procesar intente de nuevo')

# *************************************************************************************
# enviar mail con link para cambiar clave *********************************************
@app.route('/enviar_correo_contraseña')
def enviar_correo_contraseña():
    msg = Message('Cambiar Contraseña', sender='datosml.info@gmail.com', recipients=[Usuario.us_user])
    msg.body = 'https://silviomacc.pythonanywhere.com/cambio_contraseña' #  aviar por aqui el enlace para cambiar contraseña
    # msg.html = render_template('mail_contraseña.html')
    # Envía el correo
    mail.send(msg)
    return render_template('email_salir.html', titulo='Te enviamos un mail', subtitulo= 'Desde el link enviado, puedes cambiar la contraseña')

# *************************************************************************************
# backurl de pago Aprobado ************************************************************
@app.route('/pago_aprobado', methods=['POST'])
def pago_aprobado():
    if request.method == "POST":
        pago = request.get_json()
        if pago.status == 'approved':
            # acentar el pago en las bases de datos
            print("backurl, pago aprobado")
            print(pago)
            return render_template('snippet.html', id = pago.payment_id)
    else:
        return render_template('error.html', titulo= 'error', subtitulo='pago get error', error='llamada get a pago error 022')

# *************************************************************************************
# backurl de pago Desaprobado *********************************************************
@app.route('/pago_desaprobado', methods=['POST'])
def pago_desaprobado():
    if request.method == "POST":
        pago = request.get_json()
        if pago.status != 'approved':
            # mostrar snipped pago rechazado
            return render_template('snippet.html', id = pago.payment_id)
    else:
        return render_template('error.html', titulo= 'error', subtitulo='pago get error', error='llamada get a pago error 023')

# *************************************************************************************
# Formulario de datos de facturacion guardar datos*************************************
@app.route('/datos_facturacion', methods=['POST'])
def datos_facturacion():
    razon = request.form["razon"]
    cuit = request.form["cuit"]
    condicion = request.form["condicion"]
    conexion = conectar_db()
    conexion.execute("UPDATE usuarios SET condicion= ?, cuit=?, razon=? WHERE codigo=?", [condicion, cuit, razon, Usuario.us_user_id])
    conexion.commit()
    Usuario.us_cuit = cuit
    Usuario.us_condicion=condicion
    Usuario.us_razon=razon
    return render_template('/perfil') 

@app.route('/mas_vendidos')
def mas_vendidos():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        df=base_ventas.copy()
        fecha_actual = datetime.now()
        semana = fecha_actual - timedelta(days=7)
        dff=df.loc[df['Fecha_Aprobada'] >= str(semana)]
        res = dff.groupby("Producto").agg({ 'Cantidad': 'count'}).reset_index()
        res.sort_values('Cantidad', ascending=False, inplace=True)
        res= res.head(10)
        # convierte el dataframe en json para pasar al html
        js = res.to_json(orient='records')
        js = json.loads(js)
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        producto = []
        cantidad = []
        for index, row in res.iterrows():
            producto.append(row["Producto"])
            cantidad.append(row['Cantidad'])
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'semana'
        return render_template('mas_semana.html', ventasp=js, logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, producto=producto, cantidad=cantidad, datos=js)   
    else:
        refresh_token()
        return redirect('/mas_vendidos')

@app.route('/mas_vendidos_mes')
def mas_vendidos_mes():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        df=base_ventas.copy()
        fecha_actual = datetime.now()
        semana = fecha_actual - timedelta(days=30)
        dff=df.loc[df['Fecha_Aprobada'] >= str(semana)]
        res = dff.groupby("Producto").agg({ 'Cantidad': 'count'}).reset_index()
        res.sort_values('Cantidad', ascending=False, inplace=True)
        res= res.head(10)
        # convierte el dataframe en json para pasar al html
        js = res.to_json(orient='records')
        js = json.loads(js)
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        producto = []
        cantidad = []
        for index, row in res.iterrows():
            producto.append(row["Producto"])
            cantidad.append(row['Cantidad'])
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'semana'
        return render_template('mas_mes.html', ventasp=js, logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, producto=producto, cantidad=cantidad, datos=js)   
    else:
        refresh_token()
        return redirect('/mas_vendidos_mes')
    
@app.route('/mas_vendidos_año')
def mas_vendidos_año():
    if "username" not in session:
        return redirect(url_for('login'))
    if valid_token() != None:
        base_ventas = Usuario.base_ventas
        df=base_ventas.copy()
        fecha_actual = datetime.now()
        semana = fecha_actual - timedelta(days=365)
        dff=df.loc[df['Fecha_Aprobada'] >= str(semana)]
        res = dff.groupby("Producto").agg({ 'Cantidad': 'count'}).reset_index()
        res.sort_values('Cantidad', ascending=False, inplace=True)
        res= res.head(10)
        # convierte el dataframe en json para pasar al html
        js = res.to_json(orient='records')
        js = json.loads(js)
        #  Crea una lista de diccionarios que contenga los datos de fecha y precio para chartjs
        producto = []
        cantidad = []
        for index, row in res.iterrows():
            producto.append(row["Producto"])
            cantidad.append(row['Cantidad'])
        # activo() me da la cantidad de dias si es de Prueba o Activo si es de pago
        mensaje = activo()
        if mensaje == "Pasado":
            return redirect('/fin_prueba')
        if mensaje == "Atrasado":
            return redirect('/contratar')
        if mensaje == "Baja":
            return render_template('error.html', titulo='Usuario dado de Baja', subtitulo='El Usuario se ha dado de Baja', error='no tenemos nada para mostrar')
        if mensaje == "Sin Datos":
            return render_template('error.html', titulo='No hay Datos', subtitulo='no pudimos acceder a sus datos en Mercado Libre', error='no tenemos nada para mostrar')
        texto_menu = 'semana'
        return render_template('mas_año.html', ventasp=js, logo=Usuario.us_logo, nombre=Usuario.us_nick, texto_menu=texto_menu, mensaje=mensaje, producto=producto, cantidad=cantidad, datos=js)   
    else:
        refresh_token()
        return redirect('/mas_vendidos_año')
    
if __name__ == '__main__':
    app.run(debug=True)
