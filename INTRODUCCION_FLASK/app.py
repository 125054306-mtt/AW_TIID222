from flask import Flask, render_template, redirect, request, url_for, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True

# Configuración de la conexión a dbflask
app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root"
app.config["MYSQL_PASSWORD"] = ""
app.config["MYSQL_DB"] = "dbflask"
# Si en XAMPP tu MySQL usa otro puerto distinto a 3306, descomenta y cámbialo abajo:
# app.config["MYSQL_PORT"] = 3307

app.secret_key = "mysecretkey"

mysql = MySQL(app)


# INICIO
@app.route("/")
def home():
    return render_template("login.html")


# INICIO DE SESIÓN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        correo = request.form.get("correo", "").strip()
        # Soporta tanto name="password" como name="password_hash" en login.html
        password = request.form.get("password") or request.form.get("password_hash", "")

        cursor = mysql.connection.cursor()
        sql = """
            SELECT
                usuarios.id,
                usuarios.nombre,
                usuarios.apellido_p,
                usuarios.apellido_m,
                usuarios.correo,
                usuarios.password_hash,
                roles.nombre
            FROM usuarios
            INNER JOIN roles
                ON usuarios.id_rol = roles.id_rol
            WHERE usuarios.correo = %s
        """
        cursor.execute(sql, (correo,))
        usuario = cursor.fetchone()
        cursor.close()

        # Comprobar correo y contraseña
        if usuario and check_password_hash(usuario[5], password):
            rol_usuario = usuario[6].strip().lower()

            session["id_usuario"] = usuario[0]
            session["nombre"] = usuario[1]
            session["rol"] = rol_usuario

            if rol_usuario == "administrador":
                return redirect(url_for("admin"))

            return redirect(url_for("usuario"))

        flash("Correo o contraseña incorrectos")
        return render_template("login.html", error="Correo o contraseña incorrectos")

    return render_template("login.html")


# PANEL DE ADMINISTRADOR
@app.route("/admin")
def admin():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "administrador":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()
    con.execute("""
        SELECT usuarios.id,
               usuarios.nombre,
               usuarios.apellido_p,
               usuarios.apellido_m,
               usuarios.correo,
               roles.nombre
        FROM usuarios
        INNER JOIN roles
            ON usuarios.id_rol = roles.id_rol
    """)
    conUsuarios = con.fetchall()
    con.close()

    return render_template(
        "administrador.html",
        nombre=session["nombre"],
        listUsers=conUsuarios
    )


# REGISTRO DE USUARIOS
@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        apellido_p = request.form.get("apellido_p", "").strip()
        apellido_m = request.form.get("apellido_m", "").strip()
        correo = request.form.get("correo", "").strip()
        password = request.form.get("password", "")

        con = mysql.connection.cursor()

        # Comprobar si el correo ya existe
        con.execute("SELECT id FROM usuarios WHERE correo = %s", (correo,))
        if con.fetchone():
            con.close()
            flash("El correo ya está registrado")
            if session.get("rol") == "administrador":
                return redirect(url_for("admin"))
            return redirect(url_for("registro"))

        # Determinar el rol según quién registra
        if session.get("rol") == "administrador":
            id_rol = request.form.get("id_rol")
        else:
            con.execute("SELECT id_rol FROM roles WHERE LOWER(nombre) = %s", ("usuario",))
            rol = con.fetchone()
            if not rol:
                con.close()
                flash("No se encontró el rol usuario")
                return redirect(url_for("registro"))
            id_rol = rol[0]

        password_hash = generate_password_hash(password)

        con.execute("""
            INSERT INTO usuarios
            (nombre, apellido_p, apellido_m, correo, password_hash, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            nombre,
            apellido_p,
            apellido_m,
            correo,
            password_hash,
            id_rol
        ))

        mysql.connection.commit()
        con.close()

        flash("El usuario fue agregado correctamente")

        if session.get("rol") == "administrador":
            return redirect(url_for("admin"))

        return redirect(url_for("login"))

    return render_template("registro.html")


# EDITAR CONTRASEÑA DE USUARIO
@app.route("/editar/<int:id>", methods=["POST"])
def editar(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "administrador":
        return "Acceso denegado", 403

    nueva_password = request.form.get("password", "")
    password_hash = generate_password_hash(nueva_password)

    con = mysql.connection.cursor()
    con.execute(
        "UPDATE usuarios SET password_hash = %s WHERE id = %s",
        (password_hash, id)
    )
    mysql.connection.commit()
    con.close()

    flash("La contraseña fue actualizada correctamente")
    return redirect(url_for("admin"))


# ELIMINAR USUARIO
@app.route("/eliminar/<int:id>")
def eliminar(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "administrador":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()
    con.execute("DELETE FROM usuarios WHERE id = %s", (id,))
    mysql.connection.commit()
    con.close()

    flash("El usuario fue eliminado correctamente")
    return redirect(url_for("admin"))


# PANEL DE USUARIO
@app.route("/usuario")
def usuario():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "usuario":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()
    con.execute("SELECT * FROM tb_autos")
    conAutos = con.fetchall()
    con.close()

    return render_template(
        "usuarios.html",
        nombre=session["nombre"],
        listAutos=conAutos
    )


# GUARDAR AUTO
@app.route("/guardar", methods=["POST"])
def guardar():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "usuario":
        return "Acceso denegado", 403

    marca = request.form["txtMarca"]
    modelo = request.form["txtModelo"]
    anio = request.form["txtAnio"]

    con = mysql.connection.cursor()
    con.execute(
        "INSERT INTO tb_autos(marca, modelo, anio) VALUES(%s, %s, %s)",
        (marca, modelo, anio)
    )
    mysql.connection.commit()
    con.close()

    flash("El auto se registró con éxito")
    return redirect(url_for("usuario"))


# ACTUALIZAR AUTO
@app.route("/actualizar_auto/<int:id>", methods=["POST"])
def actualizar_auto(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "usuario":
        return "Acceso denegado", 403

    marca = request.form["txtMarca"]
    modelo = request.form["txtModelo"]
    anio = request.form["txtAnio"]

    con = mysql.connection.cursor()
    con.execute(
        "UPDATE tb_autos SET marca=%s, modelo=%s, anio=%s WHERE id=%s",
        (marca, modelo, anio, id)
    )
    mysql.connection.commit()
    con.close()

    flash("Se actualizó el auto " + marca)
    return redirect(url_for("usuario"))


# ELIMINAR AUTO
@app.route("/eliminar_auto/<int:id>", methods=["POST"])
def eliminar_auto(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "usuario":
        return "Acceso denegado", 403

    marca = request.form["txtMarca"]

    con = mysql.connection.cursor()
    con.execute("DELETE FROM tb_autos WHERE id=%s", (id,))
    mysql.connection.commit()
    con.close()

    flash("Se eliminó el auto " + marca)
    return redirect(url_for("usuario"))


# CERRAR SESIÓN
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(port=5000, debug=True)