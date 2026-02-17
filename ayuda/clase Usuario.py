class Usuario(object):

    def __init__(self, us_codigo, us_user, us_nom, us_pass, us_fec, us_modo, us_client_id, us_client_secret, us_redirect_uri, us_access_token, us_refresh_token, us_expire_in, us_expire_at, us_nick, us_user_id, us_registro):

        self.us_codigo = us_codigo  # codigo en panel
        self.us_user = us_user  # email
        self.us_nom = us_nom    # nombre
        self.us_pass = us_pass  # password
        self.us_fec = us_fec    # fecha de registro
        self.us_modo = us_modo  # modo gratis pago
        self.us_client_id = us_client_id   #id de la app
        self.us_client_secret = us_client_secret  #client secret de la app
        self.us_redirect_uri = us_redirect_uri    # redirect uri THMl
        self.us_access_token = us_access_token   # token
        self.us_refresh_token = us_refresh_token   # ref token
        self.us_expire_in = us_expire_in    #  segundo para expire
        self.us_expire_at = us_expire_at    # segundos en que expira
        self.us_nick = us_nick   # nick de mercado libre
        self.us_user_id = us_user_id  # id del usuario
        self.us_registro = us_registro
        
        
# datos de la Aplicacion
Usuario.us_client_id = '8577508899565354'
Usuario.us_client_secret = 'Swe4tIJXac8rsnJNE1Y8hTpc6y79Y936'
Usuario.us_redirect_uri = 'https://silviomacc.pythonanywhere.com/panel.html'