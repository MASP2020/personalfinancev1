# 1.- Importar módulos o librerías
from datetime import datetime
import html
from typing import Optional
from urllib.parse import quote_plus
from fastapi import APIRouter, FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from connection import get_connection


# 2.- Creación de variables
router = APIRouter(prefix="/roles", tags=["Roles"])
app = FastAPI(title="Personal Finance v1.0 - Mantenimiento de Roles")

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


def format_date_mmddyyyy(value) -> str:
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%m/%d/%Y")
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt).strftime("%m/%d/%Y")
        except ValueError:
            continue
    return text


def get_all_roles():
    conn = get_finance_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT
                id_rol,
                descriptionrol,
                status,
                can_manage_users,
                can_manage_config,
                can_import,
                can_edit_transactions,
                can_view_reports,
                created_at
            FROM rols
            ORDER BY id_rol ASC
            """
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_role_by_id(id_rol: int):
    conn = get_finance_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT
                id_rol,
                descriptionrol,
                status,
                can_manage_users,
                can_manage_config,
                can_import,
                can_edit_transactions,
                can_view_reports,
                created_at
            FROM rols
            WHERE id_rol = %s
            """,
            (id_rol,),
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def bool_badge(value) -> str:
    if int(value or 0) == 1:
        return '<span class="perm perm-yes">Sí</span>'
    return '<span class="perm perm-no">No</span>'


def build_roles_html(
    roles_list,
    edit_role=None,
    msg: str = "",
    error: str = "",
) -> str:
    is_edit = edit_role is not None
    form_action = f"/roles/update/{edit_role['id_rol']}" if is_edit else "/roles/create"
    form_title = "Editar Rol" if is_edit else "Agregar Nuevo Rol"
    submit_label = "Actualizar Rol" if is_edit else "Guardar Rol"

    descriptionrol_val = html.escape(str(edit_role["descriptionrol"])) if is_edit and edit_role.get("descriptionrol") else ""
    selected_status = str(edit_role.get("status") or "A").strip().upper() if is_edit else "A"

    status_options_html = []
    for code, label in STATUS_OPTIONS:
        sel = "selected" if selected_status == code else ""
        status_options_html.append(f'<option value="{code}" {sel}>{code} - {label}</option>')

    chk_users = "checked" if is_edit and int(edit_role.get("can_manage_users") or 0) == 1 else ""
    chk_config = "checked" if is_edit and int(edit_role.get("can_manage_config") or 0) == 1 else ""
    chk_import = "checked" if is_edit and int(edit_role.get("can_import") or 0) == 1 else ""
    chk_edit_tx = "checked" if (is_edit and int(edit_role.get("can_edit_transactions") or 0) == 1) or not is_edit else ""
    chk_reports = "checked" if (is_edit and int(edit_role.get("can_view_reports") or 0) == 1) or not is_edit else ""

    alert_html = ""
    if msg:
        alert_html = f'<div class="alert alert-success">{html.escape(msg)}</div>'
    elif error:
        alert_html = f'<div class="alert alert-error">{html.escape(error)}</div>'

    cancel_btn = '<a href="/roles/" class="btn btn-secondary">Cancelar</a>' if is_edit else ""

    rows_html = []
    for r in roles_list:
        rid = r["id_rol"]
        rdesc = html.escape(str(r.get("descriptionrol") or ""))
        st_code = str(r.get("status") or "").strip().upper()
        st_text = STATUS_LABELS.get(st_code, st_code)
        st_badge = f'<span class="badge {"badge-active" if st_code == "A" else "badge-inactive"}">{html.escape(st_text)}</span>'
        created_txt = html.escape(format_date_mmddyyyy(r.get("created_at")))

        rows_html.append(
            f"""
            <tr>
                <td class="text-center">{rid}</td>
                <td>{rdesc}</td>
                <td class="text-center">{st_badge}</td>
                <td class="text-center">{bool_badge(r.get('can_manage_users'))}</td>
                <td class="text-center">{bool_badge(r.get('can_manage_config'))}</td>
                <td class="text-center">{bool_badge(r.get('can_import'))}</td>
                <td class="text-center">{bool_badge(r.get('can_edit_transactions'))}</td>
                <td class="text-center">{bool_badge(r.get('can_view_reports'))}</td>
                <td class="text-center">{created_txt}</td>
                <td class="actions-cell">
                    <a href="/roles/?edit_id={rid}" class="btn-sm btn-edit">Editar</a>
                    <form method="post" action="/roles/delete/{rid}" style="display:inline;" onsubmit="return confirm('¿Seguro que deseas eliminar este rol?');">
                        <button type="submit" class="btn-sm btn-delete">Eliminar</button>
                    </form>
                </td>
            </tr>
            """
        )

    table_body = (
        "".join(rows_html)
        if rows_html
        else '<tr><td colspan="10" class="empty-row">No hay roles registrados.</td></tr>'
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mantenimiento de Roles</title>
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
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 14px;
            margin-bottom: 14px;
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
        input[type="text"], select {{
            padding: 9px 11px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 13.5px;
            outline: none;
            background-color: #ffffff;
        }}
        input[type="text"]:focus, select:focus {{
            border-color: #1e3a8a;
            box-shadow: 0 0 0 2px rgba(30, 58, 138, 0.15);
        }}
        .permissions-box {{
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 12px 14px;
            background-color: #f8fafc;
        }}
        .permissions-title {{
            font-size: 13px;
            font-weight: 600;
            color: #334155;
            margin-bottom: 10px;
        }}
        .checkbox-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 10px;
        }}
        .checkbox-item {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 13px;
            color: #1e293b;
            font-weight: 500;
            cursor: pointer;
        }}
        .checkbox-item input[type="checkbox"] {{
            width: 16px;
            height: 16px;
            cursor: pointer;
            accent-color: #1e3a8a;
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
            padding: 9px 6px;
            text-align: left;
            white-space: nowrap;
        }}
        tbody td {{
            padding: 8px 6px;
            border-bottom: 1px solid #e2e8f0;
            vertical-align: middle;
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
        .perm {{
            display: inline-block;
            padding: 2px 7px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 600;
        }}
        .perm-yes {{
            background-color: #dbeafe;
            color: #1e40af;
        }}
        .perm-no {{
            background-color: #f1f5f9;
            color: #64748b;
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
            <h1>Mantenimiento de Roles</h1>
            {alert_html}
            <h2>{form_title}</h2>
            <form method="post" action="{form_action}">
                <div class="form-grid">
                    <div class="form-group">
                        <label for="descriptionrol">Descripción del Rol</label>
                        <input type="text" id="descriptionrol" name="descriptionrol" value="{descriptionrol_val}" required>
                    </div>
                    <div class="form-group">
                        <label for="status">Status</label>
                        <select id="status" name="status" required>
                            {''.join(status_options_html)}
                        </select>
                    </div>
                </div>

                <div class="permissions-box">
                    <div class="permissions-title">Permisos del Rol</div>
                    <div class="checkbox-grid">
                        <label class="checkbox-item">
                            <input type="checkbox" name="can_manage_users" value="1" {chk_users}>
                            <span>Can_manage_users</span>
                        </label>
                        <label class="checkbox-item">
                            <input type="checkbox" name="can_manage_config" value="1" {chk_config}>
                            <span>Can_manage_config</span>
                        </label>
                        <label class="checkbox-item">
                            <input type="checkbox" name="can_import" value="1" {chk_import}>
                            <span>Can_import</span>
                        </label>
                        <label class="checkbox-item">
                            <input type="checkbox" name="can_edit_transactions" value="1" {chk_edit_tx}>
                            <span>Can_edit_transactions</span>
                        </label>
                        <label class="checkbox-item">
                            <input type="checkbox" name="can_view_reports" value="1" {chk_reports}>
                            <span>Can_view_reports</span>
                        </label>
                    </div>
                </div>

                <div class="form-actions">
                    <button type="submit" class="btn btn-primary">{submit_label}</button>
                    {cancel_btn}
                </div>
            </form>
        </div>

        <div class="card">
            <h2>Listado de Roles</h2>
            <table>
                <thead>
                    <tr>
                        <th class="text-center">ID</th>
                        <th>Descripción del Rol</th>
                        <th class="text-center">Status</th>
                        <th class="text-center">Users</th>
                        <th class="text-center">Config</th>
                        <th class="text-center">Import</th>
                        <th class="text-center">Edit Tx</th>
                        <th class="text-center">Reports</th>
                        <th class="text-center">Creado</th>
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
def list_roles(edit_id: int = None, msg: str = "", error: str = ""):
    try:
        roles_list = get_all_roles()
        edit_role = get_role_by_id(edit_id) if edit_id else None
        return HTMLResponse(content=build_roles_html(roles_list, edit_role=edit_role, msg=msg, error=error))
    except Exception as exc:
        return HTMLResponse(content=build_roles_html([], error=f"Error al cargar los roles: {exc}"))


@router.post("/create")
def create_role(
    descriptionrol: str = Form(...),
    status: str = Form(...),
    can_manage_users: Optional[str] = Form(None),
    can_manage_config: Optional[str] = Form(None),
    can_import: Optional[str] = Form(None),
    can_edit_transactions: Optional[str] = Form(None),
    can_view_reports: Optional[str] = Form(None),
):
    status_clean = status.strip().upper()
    if status_clean not in STATUS_LABELS:
        return RedirectResponse(url="/roles/?error=" + quote_plus("El status debe ser A (Activo) o I (Inactivo)."), status_code=303)

    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO rols (
                    descriptionrol,
                    status,
                    can_manage_users,
                    can_manage_config,
                    can_import,
                    can_edit_transactions,
                    can_view_reports
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    descriptionrol.strip(),
                    status_clean,
                    1 if can_manage_users else 0,
                    1 if can_manage_config else 0,
                    1 if can_import else 0,
                    1 if can_edit_transactions else 0,
                    1 if can_view_reports else 0,
                ),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()
        return RedirectResponse(url="/roles/?msg=" + quote_plus("Rol creado correctamente"), status_code=303)
    except Exception as exc:
        return RedirectResponse(url="/roles/?error=" + quote_plus(f"Error al crear rol: {exc}"), status_code=303)


@router.post("/update/{id_rol}")
def update_role(
    id_rol: int,
    descriptionrol: str = Form(...),
    status: str = Form(...),
    can_manage_users: Optional[str] = Form(None),
    can_manage_config: Optional[str] = Form(None),
    can_import: Optional[str] = Form(None),
    can_edit_transactions: Optional[str] = Form(None),
    can_view_reports: Optional[str] = Form(None),
):
    status_clean = status.strip().upper()
    if status_clean not in STATUS_LABELS:
        return RedirectResponse(url="/roles/?error=" + quote_plus("El status debe ser A (Activo) o I (Inactivo)."), status_code=303)

    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                UPDATE rols
                SET descriptionrol = %s,
                    status = %s,
                    can_manage_users = %s,
                    can_manage_config = %s,
                    can_import = %s,
                    can_edit_transactions = %s,
                    can_view_reports = %s
                WHERE id_rol = %s
                """,
                (
                    descriptionrol.strip(),
                    status_clean,
                    1 if can_manage_users else 0,
                    1 if can_manage_config else 0,
                    1 if can_import else 0,
                    1 if can_edit_transactions else 0,
                    1 if can_view_reports else 0,
                    id_rol,
                ),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()
        return RedirectResponse(url="/roles/?msg=" + quote_plus("Rol actualizado correctamente"), status_code=303)
    except Exception as exc:
        return RedirectResponse(url="/roles/?error=" + quote_plus(f"Error al actualizar rol: {exc}"), status_code=303)


@router.post("/delete/{id_rol}")
def delete_role(id_rol: int):
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM rols WHERE id_rol = %s", (id_rol,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()
        return RedirectResponse(url="/roles/?msg=" + quote_plus("Rol eliminado correctamente"), status_code=303)
    except Exception as exc:
        return RedirectResponse(url="/roles/?error=" + quote_plus(f"Error al eliminar rol: {exc}"), status_code=303)


# 4.- Ejecución
app.include_router(router)
