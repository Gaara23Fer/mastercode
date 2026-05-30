from flask import Flask, render_template, request, jsonify, redirect, session
import pymysql
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "mastercode_secret")

# Lee la URL de MySQL desde variable de entorno (Railway la provee automáticamente)
# Formato: mysql://user:password@host:port/dbname
MYSQL_URL = os.environ.get("MYSQL_URL") or os.environ.get("DATABASE_URL")

def get_db():
    if MYSQL_URL:
        from urllib.parse import urlparse
        u = urlparse(MYSQL_URL)
        return pymysql.connect(
            host=u.hostname,
            port=u.port or 3306,
            user=u.username,
            password=u.password,
            db=u.path.lstrip("/"),
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor
        )
    # Fallback local
    return pymysql.connect(
        host="localhost", user="root", password="",
        db="mastercode", charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )

def get_progreso():
    """Devuelve el progreso del usuario actual desde la sesión."""
    return session.get('progreso', {
        'puntos': 0,
        'niveles_completados': [],
        'aciertos_vistos': []
    })

def save_progreso(p):
    session['progreso'] = p
    session.modified = True

# =========================
# PÁGINAS BASE
# =========================
@app.route('/')
def inicio():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')
    p = get_progreso()
    return render_template('dashboard.html', user=session['user'], puntos=p['puntos'])

# =========================
# REGISTRO
# =========================
@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        nombre   = request.form['nombre']
        correo   = request.form['correo']
        password = request.form['password']
        con = get_db(); cur = con.cursor()
        cur.execute("SELECT id FROM usuarios WHERE correo=%s", [correo])
        if cur.fetchone():
            con.close()
            return render_template('registro.html', error="❌ Correo ya registrado")
        cur.execute("INSERT INTO usuarios(nombre, correo, password) VALUES(%s,%s,%s)", (nombre, correo, password))
        con.commit(); con.close()
        return render_template('login.html', success="✅ Registro exitoso. Ya puedes iniciar sesión.")
    return render_template('registro.html')

# =========================
# LOGIN
# =========================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        correo   = request.form['correo']
        password = request.form['password']
        con = get_db(); cur = con.cursor()
        cur.execute("SELECT id, nombre, rol FROM usuarios WHERE correo=%s AND password=%s", (correo, password))
        user = cur.fetchone(); con.close()
        if not user:
            return render_template('login.html', error="❌ Correo o contraseña incorrectos")
        # Limpiar sesión anterior completamente y arrancar fresco
        session.clear()
        session['user'] = {"id": user['id'], "nombre": user['nombre'], "rol": user['rol']}
        session['progreso'] = {'puntos': 0, 'niveles_completados': [], 'aciertos_vistos': []}

        # Asegurar que el usuario aparece en el ranking desde el primer login
        if user['rol'] == 'estudiante':
            con2 = get_db(); cur2 = con2.cursor()
            cur2.execute("SELECT id FROM ranking WHERE usuario_id=%s", [user['id']])
            if not cur2.fetchone():
                cur2.execute(
                    "INSERT INTO ranking(usuario_id, puntos, nivel_max) VALUES(%s, 0, 0)",
                    [user['id']]
                )
                con2.commit()
            con2.close()

        if user['rol'] == 'docente':
            return redirect('/admin')
        return redirect('/dashboard')
    return render_template('login.html')

# =========================
# API: SUMAR PUNTO (llamada Ajax desde correcto.html)
# =========================
@app.route('/api/sumar_punto', methods=['POST'])
def sumar_punto():
    if 'user' not in session:
        return jsonify({"error": "no autenticado"}), 401
    data = request.json
    key  = data.get('key', '')   # clave única del acierto (ej: "nivel1_p2")
    p = get_progreso()
    if key and key not in p['aciertos_vistos']:
        p['aciertos_vistos'].append(key)
        p['puntos'] += 10
        save_progreso(p)
        # Actualizar ranking en tiempo real
        con = get_db(); cur = con.cursor()
        cur.execute("UPDATE ranking SET puntos=%s WHERE usuario_id=%s",
                    (p['puntos'], session['user']['id']))
        con.commit(); con.close()
    return jsonify({"puntos": p['puntos']})

# =========================
# API: OBTENER PUNTOS
# =========================
@app.route('/api/puntos')
def api_puntos():
    if 'user' not in session:
        return jsonify({"puntos": 0})
    return jsonify({"puntos": get_progreso()['puntos']})

# =========================
# NIVELES
# =========================
@app.route('/niveles')
def niveles():
    if 'user' not in session:
        return redirect('/login')
    p = get_progreso()
    return render_template('niveles.html', user=session['user'],
                           completados=p['niveles_completados'],
                           puntos=p['puntos'])

@app.route('/niveles/<int:num>/pregunta/<int:p>')
def pregunta(num, p):
    if 'user' not in session:
        return redirect('/login')
    progreso = get_progreso()
    completados = progreso['niveles_completados']
    if num == 2 and 1 not in completados:
        return redirect('/niveles')
    if num == 3 and 2 not in completados:
        return redirect('/niveles')
    return render_template(f'niveles/nivel{num}/pregunta{p}.html',
                           user=session['user'], puntos=progreso['puntos'])

@app.route('/niveles/<int:num>/correcto')
def correcto(num):
    if 'user' not in session:
        return redirect('/login')
    return render_template(f'niveles/nivel{num}/correcto.html', puntos=get_progreso()['puntos'])

@app.route('/niveles/<int:num>/incorrecto')
def incorrecto(num):
    if 'user' not in session:
        return redirect('/login')
    return render_template(f'niveles/nivel{num}/incorrecto.html')

@app.route('/niveles/<int:num>/final')
def final_nivel(num):
    if 'user' not in session:
        return redirect('/login')
    p = get_progreso()
    if num not in p['niveles_completados']:
        p['niveles_completados'].append(num)
        save_progreso(p)
        # Actualizar nivel_max en ranking
        con = get_db(); cur = con.cursor()
        cur.execute("UPDATE ranking SET nivel_max=%s WHERE usuario_id=%s",
                    (num, session['user']['id']))
        con.commit(); con.close()
    return render_template(f'niveles/nivel{num}/final.html',
                           user=session['user'], puntos=p['puntos'])

# =========================
# GUARDAR RANKING
# =========================
@app.route('/guardar_ranking', methods=['POST'])
def guardar_ranking():
    if 'user' not in session:
        return jsonify({"error": "no autenticado"}), 401
    data       = request.json
    usuario_id = session['user']['id']
    puntos     = data.get('puntos', 0)
    nivel      = data.get('nivel', 1)
    con = get_db(); cur = con.cursor()
    cur.execute("UPDATE ranking SET puntos=%s, nivel_max=%s, fecha=NOW() WHERE usuario_id=%s", (puntos, nivel, usuario_id))
    if cur.rowcount == 0:
        cur.execute("INSERT INTO ranking(usuario_id, puntos, nivel_max) VALUES(%s,%s,%s)", (usuario_id, puntos, nivel))
    con.commit(); con.close()
    return jsonify({"mensaje": "ranking guardado"})

# =========================
# RANKING PÚBLICO
# =========================
@app.route('/api/ranking')
def api_ranking():
    con = get_db(); cur = con.cursor()
    cur.execute("""
        SELECT u.nombre, r.puntos, r.nivel_max
        FROM ranking r JOIN usuarios u ON u.id = r.usuario_id
        ORDER BY r.puntos DESC
    """)
    data = cur.fetchall(); con.close()
    return jsonify(data)

@app.route('/ranking')
def ranking():
    if 'user' not in session:
        return redirect('/login')
    con = get_db(); cur = con.cursor()
    cur.execute("""
        SELECT u.nombre, r.puntos, r.nivel_max
        FROM ranking r JOIN usuarios u ON u.id = r.usuario_id
        ORDER BY r.puntos DESC LIMIT 20
    """)
    data = cur.fetchall(); con.close()
    return render_template('ranking.html', data=data)

# =========================
# PANEL DOCENTE
# =========================
@app.route('/admin')
def admin():
    if 'user' not in session or session['user']['rol'] != 'docente':
        return redirect('/login')
    con = get_db(); cur = con.cursor()
    cur.execute("""
        SELECT u.nombre, r.puntos, r.nivel_max, r.fecha
        FROM ranking r JOIN usuarios u ON u.id = r.usuario_id
        ORDER BY r.puntos DESC
    """)
    data = cur.fetchall(); con.close()
    return render_template('docente.html', data=data, user=session['user'])

@app.route('/limpiar_ranking', methods=['POST'])
def limpiar_ranking():
    if 'user' not in session or session['user']['rol'] != 'docente':
        return jsonify({"error": "no autorizado"}), 403
    con = get_db(); cur = con.cursor()
    cur.execute("DELETE FROM ranking"); con.commit(); con.close()
    return jsonify({"mensaje": "ranking limpiado"})

# =========================
# LOGOUT
# =========================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
