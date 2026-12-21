# 1.- Importar módulos o librerías
import hashlib
import html
import os
from urllib.parse import quote_plus
from fastapi import APIRouter, FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from connection import get_connection


# 2.- Creación de variables
router = APIRouter(prefix="/users", tags=["Usuarios"])
app = FastAPI(title="Personal Finance v1.0 - Mantenimiento de Usuarios")

STATUS_OPTIONS = [
    ("A", "Activo"),
    ("I", "Inactivo"),
]
STATUS_LABELS = dict(STATUS_OPTIONS)


# 3.- Definición de funciones generales
def get_finance_connection():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("USE finance")
    cursor.close()
    return conn


def encrypt_securekey(plain_key: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", plain_key.encode("utf-8"), salt, 100000)
    return f"{salt.hex()}:{dk.hex()}"


def get_roles_options():
    conn = get_finance_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT id_rol, descriptionrol
            FROM rols
            WHERE status = 'A'
            ORDER BY descriptionrol ASC
            """
        )
        return cursor.fetchall()
    except Exception:
        return []
    finally:
        cursor.close()
        conn.close()


def get_all_users():
    conn = get_finance_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT
                u.id_user,
                u.status,
                u.login,
                u.FirstName,
                u.LastName,
                u.email,
                u.securekey,
                u.id_rol,
                COALESCE(r.descriptionrol, '') AS descriptionrol
            FROM Users u
            LEFT JOIN rols r ON u.id_rol = r.id_rol
            ORDER BY u.id_user ASC
            """
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_user_by_id(id_user: int):
    conn = get_finance_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT
                id_user,
                status,
                login,
                FirstName,
                LastName,
                email,
                securekey,
                id_rol
            FROM Users
            WHERE id_user = %s
            """,
            (id_user,),
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def build_users_html(
    users_list,
    roles_list,
    edit_user=None,
    msg: str = "",
    error: str = "",
) -> str:
    is_edit = edit_user is not None
    form_action = f"/users/update/{edit_user['id_user']}" if is_edit else "/users/create"
    form_title = "Editar Usuario" if is_edit else "Agregar Nuevo Usuario"
    submit_label = "Actualizar Usuario" if is_edit else "Guardar Usuario"

    selected_status = str(edit_user.get("status") or "A").strip().upper() if is_edit else "A"
    login_val = html.escape(str(edit_user.get("login") or "")) if is_edit else ""
    firstname_val = html.escape(str(edit_user.get("FirstName") or "")) if is_edit else ""
    lastname_val = html.escape(str(edit_user.get("LastName") or "")) if is_edit else ""
    email_val = html.escape(str(edit_user.get("email") or "")) if is_edit else ""
    selected_rol = edit_user.get("id_rol") if is_edit else None

    status_options_html = []
    for code, label in STATUS_OPTIONS:
        sel = "selected" if selected_status == code else ""
        status_options_html.append(f'<option value="{code}" {sel}>{code} - {label}</option>')

    role_options_html = ['<option value="">-- Seleccionar Rol --</option>']
    for r in roles_list:
        sel = "selected" if selected_rol is not None and str(selected_rol) == str(r["id_rol"]) else ""
        role_options_html.append(
            f'<option value="{r["id_rol"]}" {sel}>{html.escape(str(r["descriptionrol"]))}</option>'
        )

    sk_required = "" if is_edit else "required"
    sk_label = "Secure Key (dejar en blanco para mantener)" if is_edit else "Secure Key"

    alert_html = ""
    if msg:
        alert_html = f'<div class="alert alert-success">{html.escape(msg)}</div>'
    elif error:
        alert_html = f'<div class="alert alert-error">{html.escape(error)}</div>'

    cancel_btn = '<a href="/users/" class="btn btn-secondary">Cancelar</a>' if is_edit else ""

    rows_html = []
    for u in users_list:
        uid = u["id_user"]
        st_code = str(u.get("status") or "").strip().upper()
        st_text = STATUS_LABELS.get(st_code, st_code)
        st_badge = f'<span class="badge {"badge-active" if st_code == "A" else "badge-inactive"}">{html.escape(st_text)}</span>'
        login_txt = html.escape(str(u.get("login") or ""))
        fname_txt = html.escape(str(u.get("FirstName") or ""))
        lname_txt = html.escape(str(u.get("LastName") or ""))
        email_txt = html.escape(str(u.get("email") or ""))
        rol_txt = html.escape(str(u.get("descriptionrol") or u.get("id_rol") or ""))
        sk_masked = "••••••••" if u.get("securekey") else ""

        rows_html.append(
            f"""
            <tr>
                <td class="text-center">{uid}</td>
                <td class="text-center">{st_badge}</td>
                <td>{login_txt}</td>
                <td>{fname_txt}</td>
                <td>{lname_txt}</td>
                <td>{email_txt}</td>
                <td class="text-center">{sk_masked}</td>
                <td>{rol_txt}</td>
                <td class="actions-cell">
                    <a href="/users/?edit_id={uid}" class="btn-sm btn-edit">Editar</a>
                    <form method="post" action="/users/delete/{uid}" style="display:inline;" onsubmit="return confirm('¿Seguro que deseas eliminar este usuario?');">
                        <button type="submit" class="btn-sm btn-delete">Eliminar</button>
                    </form>
                </td>
            </tr>
            """
        )

    table_body = (
        "".join(rows_html)
        if rows_html
        else '<tr><td colspan="9" class="empty-row">No hay usuarios registrados.</td></tr>'
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mantenimiento de Usuarios</title>
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            padding: 18px;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f1f5f9;
            color: #1e293b;
        }}
        .container {{
            max-width: 1280px;
            margin: 0 auto;
        }}
        .card {{
            background-color: #ffffff;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 18px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);
            overflow-x: auto;
        }}
        h1 {{
            margin: 0 0 14px 0;
            font-size: 20px;
            color: #1e3a8a;
        }}
        h2 {{
            margin: 0 0 14px 0;
            font-size: 16px;
            color: #0f172a;
        }}
        .alert {{
            padding: 10px 14px;
            border-radius: 6px;
            margin-bottom: 14px;
            font-size: 13.5px;
        }}
        .alert-success {{
            background-color: #dcfce7;
            color: #166534;
            border: 1px solid #86efac;
        }}
        .alert-error {{
            background-color: #fee2e2;
            color: #991b1b;
            border: 1px solid #fca5a5;
        }}
        .form-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 14px;
        }}
        .form-group {{
            display: flex;
            flex-direction: column;
            gap: 5px;
        }}
        label {{
            font-size: 13px;
            font-weight: 600;
            color: #334155;
        }}
        input[type="text"], input[type="email"], input[type="password"], select {{
            padding: 9px 11px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 13.5px;
            outline: none;
            background-color: #ffffff;
        }}
        input.lowercase-only {{
            text-transform: lowercase;
        }}
        input:focus, select:focus {{
            border-color: #1e3a8a;
            box-shadow: 0 0 0 2px rgba(30, 58, 138, 0.15);
        }}
        .form-actions {{
            margin-top: 16px;
            display: flex;
            gap: 10px;
        }}
        .btn {{
            padding: 9px 16px;
            border: none;
            border-radius: 6px;
            font-size: 13.5px;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
        }}
        .btn-primary {{
            background-color: #1e3a8a;
            color: #ffffff;
        }}
        .btn-secondary {{
            background-color: #64748b;
            color: #ffffff;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 12.5px;
        }}
        thead th {{
            background-color: #1e3a8a;
            color: #ffffff;
            padding: 10px 7px;
            text-align: left;
            white-space: nowrap;
        }}
        tbody td {{
            padding: 8px 7px;
            border-bottom: 1px solid #e2e8f0;
        }}
        tbody tr:nth-child(even) {{
            background-color: #f8fafc;
        }}
        .text-center {{ text-align: center; }}
        .badge {{
            display: inline-block;
            padding: 3px 8px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 600;
        }}
        .badge-active {{
            background-color: #dcfce7;
            color: #166534;
        }}
        .badge-inactive {{
            background-color: #fee2e2;
            color: #991b1b;
        }}
        .actions-cell {{
            white-space: nowrap;
        }}
        .btn-sm {{
            padding: 5px 10px;
            border: none;
            border-radius: 5px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
        }}
        .btn-edit {{
            background-color: #0284c7;
            color: #ffffff;
            margin-right: 4px;
        }}
        .btn-delete {{
            background-color: #dc2626;
            color: #ffffff;
        }}
        .empty-row {{
            text-align: center;
            color: #64748b;
            padding: 18px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="card">
            <h1>Mantenimiento de Usuarios</h1>
            {alert_html}
            <h2>{form_title}</h2>
            <form method="post" action="{form_action}">
                <div class="form-grid">
                    <div class="form-group">
                        <label for="status">Status</label>
                        <select id="status" name="status" required>
                            {''.join(status_options_html)}
                        </select>
                    </div>
                    <div class="form-group">
                        <label for="login">Login (solo minúsculas)</label>
                        <input
                            type="text"
                            id="login"
                            name="login"
                            class="lowercase-only"
                            value="{login_val}"
                            pattern="[^A-Z]+"
                            title="El campo login solo acepta letras en minúscula."
                            oninput="this.value = this.value.toLowerCase();"
                            required
                        >
                    </div>
                    <div class="form-group">
                        <label for="FirstName">FirstName</label>
                        <input type="text" id="FirstName" name="FirstName" value="{firstname_val}" required>
                    </div>
                    <div class="form-group">
                        <label for="LastName">LastName</label>
                        <input type="text" id="LastName" name="LastName" value="{lastname_val}" required>
                    </div>
                    <div class="form-group">
                        <label for="email">Correo Electrónico</label>
                        <input type="email" id="email" name="email" value="{email_val}">
                    </div>
                    <div class="form-group">
                        <label for="securekey">{sk_label}</label>
                        <input type="password" id="securekey" name="securekey" {sk_required}>
                    </div>
                    <div class="form-group">
                        <label for="id_rol">Rol</label>
                        <select id="id_rol" name="id_rol" required>
                            {''.join(role_options_html)}
                        </select>
                    </div>
                </div>
                <div class="form-actions">
                    <button type="submit" class="btn btn-primary">{submit_label}</button>
                    {cancel_btn}
                </div>
            </form>
        </div>

        <div class="card">
            <h2>Listado de Usuarios</h2>
            <table>
                <thead>
                    <tr>
                        <th class="text-center">ID</th>
                        <th class="text-center">Status</th>
                        <th>Login</th>
                        <th>FirstName</th>
                        <th>LastName</th>
                        <th>Email</th>
                        <th class="text-center">Secure Key</th>
                        <th>Rol</th>
                        <th>Acciones</th>
                    </tr>
                </thead>
                <tbody>
                    {table_body}
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>"""


@router.get("/", response_class=HTMLResponse)
def list_users(edit_id: int = None, msg: str = "", error: str = ""):
    try:
        users_list = get_all_users()
        roles_list = get_roles_options()
        edit_user = get_user_by_id(edit_id) if edit_id else None
        return HTMLResponse(
            content=build_users_html(users_list, roles_list, edit_user=edit_user, msg=msg, error=error)
        )
    except Exception as exc:
        return HTMLResponse(content=build_users_html([], [], error=f"Error al cargar los usuarios: {exc}"))


@router.post("/create")
def create_user(
    status: str = Form(...),
    login: str = Form(...),
    FirstName: str = Form(...),
    LastName: str = Form(...),
    email: str = Form(""),
    securekey: str = Form(...),
    id_rol: int = Form(...),
):
    status_clean = status.strip().upper()
    if status_clean not in STATUS_LABELS:
        return RedirectResponse(url="/users/?error=" + quote_plus("El status debe ser A (Activo) o I (Inactivo)."), status_code=303)

    login_clean = login.strip()
    if any(ch.isupper() for ch in login_clean):
        return RedirectResponse(url="/users/?error=" + quote_plus("El campo login solo acepta datos en minúscula."), status_code=303)

    email_val = email.strip() or None

    try:
        encrypted_key = encrypt_securekey(securekey)
        conn = get_finance_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO Users (status, login, FirstName, LastName, email, securekey, id_rol)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (status_clean, login_clean, FirstName.strip(), LastName.strip(), email_val, encrypted_key, id_rol),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()
        return RedirectResponse(url="/users/?msg=" + quote_plus("Usuario creado correctamente"), status_code=303)
    except Exception as exc:
        return RedirectResponse(url="/users/?error=" + quote_plus(f"Error al crear usuario: {exc}"), status_code=303)


@router.post("/update/{id_user}")
def update_user(
    id_user: int,
    status: str = Form(...),
    login: str = Form(...),
    FirstName: str = Form(...),
    LastName: str = Form(...),
    email: str = Form(""),
    securekey: str = Form(""),
    id_rol: int = Form(...),
):
    status_clean = status.strip().upper()
    if status_clean not in STATUS_LABELS:
        return RedirectResponse(url="/users/?error=" + quote_plus("El status debe ser A (Activo) o I (Inactivo)."), status_code=303)

    login_clean = login.strip()
    if any(ch.isupper() for ch in login_clean):
        return RedirectResponse(url="/users/?error=" + quote_plus("El campo login solo acepta datos en minúscula."), status_code=303)

    email_val = email.strip() or None

    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        try:
            if securekey.strip():
                encrypted_key = encrypt_securekey(securekey)
                cursor.execute(
                    """
                    UPDATE Users
                    SET status = %s, login = %s, FirstName = %s, LastName = %s, email = %s, securekey = %s, id_rol = %s
                    WHERE id_user = %s
                    """,
                    (status_clean, login_clean, FirstName.strip(), LastName.strip(), email_val, encrypted_key, id_rol, id_user),
                )
            else:
                cursor.execute(
                    """
                    UPDATE Users
                    SET status = %s, login = %s, FirstName = %s, LastName = %s, email = %s, id_rol = %s
                    WHERE id_user = %s
                    """,
                    (status_clean, login_clean, FirstName.strip(), LastName.strip(), email_val, id_rol, id_user),
                )
            conn.commit()
        finally:
            cursor.close()
            conn.close()
        return RedirectResponse(url="/users/?msg=" + quote_plus("Usuario actualizado correctamente"), status_code=303)
    except Exception as exc:
        return RedirectResponse(url="/users/?error=" + quote_plus(f"Error al actualizar usuario: {exc}"), status_code=303)


@router.post("/delete/{id_user}")
def delete_user(id_user: int):
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM Users WHERE id_user = %s", (id_user,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()
        return RedirectResponse(url="/users/?msg=" + quote_plus("Usuario eliminado correctamente"), status_code=303)
    except Exception as exc:
        return RedirectResponse(url="/users/?error=" + quote_plus(f"Error al eliminar usuario: {exc}"), status_code=303)


# 4.- Ejecución
app.include_router(router)
