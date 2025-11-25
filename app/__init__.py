from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import os

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.secret_key = 'clave_secreta_para_flask'

    DB_PATH = os.path.join(os.path.dirname(__file__), "..", "minibanco.db")

    def conectar_bd():
        conexion = sqlite3.connect(DB_PATH)
        conexion.row_factory = sqlite3.Row
        return conexion

    # --- RUTA PRINCIPAL ---
    @app.route('/')
    def index():
        conexion = conectar_bd()
        cursor = conexion.cursor()
        cursor.execute("SELECT * FROM usuarios")
        usuarios = cursor.fetchall()
        conexion.close()
        return render_template('index.html', usuarios=usuarios)

    # Puedes añadir tus otras rutas (cuentas, transacciones, etc.)
    # Ejemplo:
    # @app.route('/cuentas')
    # def cuentas():
    #     return render_template('cuentas.html')

    return app
