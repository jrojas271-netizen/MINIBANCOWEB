from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import sqlite3
import os

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = 'clave_secreta_para_flask'

# === Base de datos ===
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "app", "minibanco.db")

def conectar_bd():
    return sqlite3.connect(DB_PATH)

# === Crear tablas si no existen ===
with conectar_bd() as conn:
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo_doc TEXT,
        identificacion TEXT UNIQUE,
        primer_nombre TEXT,
        primer_apellido TEXT,
        razon_social TEXT,
        direccion TEXT,
        telefono TEXT,
        correo TEXT
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cuentas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        id_usuario INTEGER,
        tipo TEXT,
        saldo REAL DEFAULT 0,
        FOREIGN KEY(id_usuario) REFERENCES usuarios(id)
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS movimientos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        id_cuenta INTEGER,
        tipo TEXT,
        valor REAL,
        fecha TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(id_cuenta) REFERENCES cuentas(id)
    )
    """)
    conn.commit()


# === Rutas principales ===

@app.route('/')
def index():
    conn = conectar_bd()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios")
    usuarios = cursor.fetchall()
    conn.close()
    return render_template('index.html', usuarios=usuarios)


@app.route('/registrar', methods=['POST'])
def registrar():
    tipo_doc = request.form['TipoDoc']
    identificacion = request.form['numDoc']
    nombres = request.form['nombres']
    apellidos = request.form['apellidos']
    razon = request.form['razon']
    direccion = request.form['direccion']
    telefono = request.form['telefono']
    correo = request.form['correo']

    try:
        conn = conectar_bd()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO usuarios (tipo_doc, identificacion, primer_nombre, primer_apellido, razon_social, direccion, telefono, correo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (tipo_doc, identificacion, nombres, apellidos, razon, direccion, telefono, correo))
        conn.commit()
        flash("✅ Usuario registrado exitosamente")
    except sqlite3.IntegrityError:
        flash("⚠️ Ya existe un usuario con esa identificación.")
    finally:
        conn.close()

    return redirect(url_for('index'))


@app.route('/cuentas', methods=['GET', 'POST'])
def cuentas():
    conn = conectar_bd()
    cursor = conn.cursor()

    if request.method == 'POST':
        id_usuario = request.form.get('id_usuario')
        tipo = request.form.get('tipo')

        if not id_usuario or not tipo:
            flash("❌ Debes ingresar todos los datos.")
        else:
            try:
                cursor.execute("""
                    INSERT INTO cuentas (id_usuario, tipo, saldo)
                    VALUES (?, ?, 0)
                """, (id_usuario, tipo))
                conn.commit()
                flash("✅ Cuenta creada correctamente.")
            except Exception as e:
                flash(f"⚠️ Error al crear cuenta: {e}")

    cursor.execute("""
        SELECT c.id,
               u.primer_nombre || ' ' || u.primer_apellido AS nombre,
               c.tipo,
               c.saldo
        FROM cuentas c
        JOIN usuarios u ON u.id = c.id_usuario
    """)
    cuentas = cursor.fetchall()
    conn.close()

    return render_template('cuentas.html', cuentas=cuentas)


@app.route('/transacciones', methods=['GET', 'POST'])
def transacciones():
    conn = conectar_bd()
    cursor = conn.cursor()

    if request.method == 'POST':
        id_cuenta = request.form['id_cuenta']
        tipo = request.form['tipo']
        valor = float(request.form['valor'])

        cursor.execute("SELECT saldo FROM cuentas WHERE id = ?", (id_cuenta,))
        saldo_actual = cursor.fetchone()

        if not saldo_actual:
            flash("❌ Cuenta no encontrada.")
        else:
            saldo_actual = saldo_actual[0]
            if tipo == "Consignacion":
                nuevo_saldo = saldo_actual + valor
            elif tipo == "Retiro":
                if saldo_actual < valor:
                    flash("❌ Fondos insuficientes.")
                    conn.close()
                    return redirect(url_for('transacciones'))
                nuevo_saldo = saldo_actual - valor

            cursor.execute("UPDATE cuentas SET saldo = ? WHERE id = ?", (nuevo_saldo, id_cuenta))
            cursor.execute("INSERT INTO movimientos (id_cuenta, tipo, valor) VALUES (?, ?, ?)",
                           (id_cuenta, tipo, valor))
            conn.commit()
            flash("✅ Transacción realizada correctamente.")

    cursor.execute("SELECT id, tipo, saldo FROM cuentas")
    cuentas = cursor.fetchall()
    conn.close()
    return render_template('transacciones.html', cuentas=cuentas)


# === API REST ===

@app.route('/api/usuarios', methods=['GET'])
def api_get_usuarios():
    conn = conectar_bd()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios")
    usuarios = cursor.fetchall()
    conn.close()
    return jsonify(usuarios)


@app.route('/api/usuarios', methods=['POST'])
def api_post_usuario():
    data = request.get_json()
    conn = conectar_bd()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO usuarios (tipo_doc, identificacion, primer_nombre, primer_apellido, razon_social, direccion, telefono, correo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get('tipo_doc'),
            data.get('identificacion'),
            data.get('primer_nombre'),
            data.get('primer_apellido'),
            data.get('razon_social'),
            data.get('direccion'),
            data.get('telefono'),
            data.get('correo')
        ))
        conn.commit()
        return jsonify({"mensaje": "Usuario creado correctamente"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "El usuario ya existe"}), 400
    finally:
        conn.close()


@app.route('/api/cuentas/<int:id_usuario>', methods=['GET'])
def api_get_cuentas_usuario(id_usuario):
    conn = conectar_bd()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cuentas WHERE id_usuario = ?", (id_usuario,))
    cuentas = cursor.fetchall()
    conn.close()
    return jsonify(cuentas)


@app.route('/api/cuentas', methods=['POST'])
def api_post_cuenta():
    data = request.get_json()
    conn = conectar_bd()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO cuentas (id_usuario, tipo, saldo)
            VALUES (?, ?, 0)
        """, (data.get('id_usuario'), data.get('tipo')))
        conn.commit()
        return jsonify({"mensaje": "Cuenta creada correctamente"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()


@app.route('/api/movimientos/<int:id_cuenta>', methods=['GET'])
def api_get_movimientos(id_cuenta):
    conn = conectar_bd()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM movimientos WHERE id_cuenta = ?", (id_cuenta,))
    movimientos = cursor.fetchall()
    conn.close()
    return jsonify(movimientos)


# 🔥 IMPORTANTE PARA DEPLOY
# Gunicorn busca esta variable: app
if __name__ == "__main__":
    app.run(debug=True)
