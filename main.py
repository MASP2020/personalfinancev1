# 1.- Importar módulos o librerías
from datetime import datetime
import hashlib
import hmac
import html
import importlib
import secrets
from urllib.parse import quote_plus
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from connection import get_connection
from mant_type_accounts import router as type_accounts_router
from mant_banks import router as banks_router
from mant_accounts import router as accounts_router
from mant_categories import router as categories_router
from mant_shops import router as shops_router
from mant_transactions import router as transactions_router
from mant_users import router as users_router
from mant_roles import router as roles_router
from rep_transtipocuenta import router as rep_transtipocuenta_router
from rep_transbancos import router as rep_transbancos_router
from rep_transcuentasbancos import router as rep_transcuentasbancos_router
from rep_transcategoriasgastos import router as rep_transcategoriasgastos_router
from rep_transcomercios import router as rep_transcomercios_router
from rep_transbydate import router as rep_transbydate_router

# "import" es palabra reservada en Python, se carga con importlib
import_module = importlib.import_module("import")
import_router = import_module.router


# 2.- Creación de variables
app = FastAPI(title="Personal Finance v1.0")

SESSION_COOKIE_NAME = "pf_session"
ACTIVE_SESSIONS = {}
PUBLIC_PATHS = {"/login", "/logout"}

# Registrar routers de Mantenimientos
app.include_router(type_accounts_router)
app.include_router(banks_router)
app.include_router(accounts_router)
app.include_router(categories_router)
app.include_router(shops_router)

# Registrar routers de Operaciones
app.include_router(transactions_router)

# Registrar routers de Reportes
app.include_router(rep_transtipocuenta_router)
app.include_router(rep_transbancos_router)
app.include_router(rep_transcuentasbancos_router)
app.include_router(rep_transcategoriasgastos_router)
app.include_router(rep_transcomercios_router)
app.include_router(rep_transbydate_router)

# Registrar routers de Importación / Configuraciones
app.include_router(import_router)
app.include_router(users_router)
app.include_router(roles_router)


# 3.- Definición de funciones generales
def get_finance_connection():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("USE finance")
    cursor.close()
    return conn


def verify_securekey(plain_key: str, stored_hash: str) -> bool:
    if not stored_hash or ":" not in stored_hash:
        return False
    try:
        salt_hex, hash_hex = stored_hash.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
        computed = hashlib.pbkdf2_hmac("sha256", plain_key.encode("utf-8"), salt, 100000)
        return hmac.compare_digest(computed, expected)
    except Exception:
        return False


def get_current_user(request: Request):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None
    return ACTIVE_SESSIONS.get(token)


@app.middleware("http")
async def require_login_middleware(request: Request, call_next):
    path = request.url.path
    if path in PUBLIC_PATHS or path.startswith("/favicon.ico"):
        return await call_next(request)

    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    return await call_next(request)


def build_login_html(error: str = "") -> str:
    error_html = f'<div class="alert-error">{html.escape(error)}</div>' if error else ""

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Iniciar Sesión - Personal Finance v1.0</title>
    <style>
        * {{
            box-sizing: border-box;
        }}
        body {{
            margin: 0;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
            color: #1e293b;
            padding: 20px;
        }}
        .login-card {{
            width: 100%;
            max-width: 400px;
            background-color: #ffffff;
            border-radius: 12px;
            padding: 32px 28px;
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.25);
        }}
        .login-header {{
            text-align: center;
            margin-bottom: 24px;
        }}
        .login-header h1 {{
            margin: 0;
            font-size: 24px;
            color: #1e3a8a;
        }}
        .login-header p {{
            margin: 6px 0 0 0;
            font-size: 13.5px;
            color: #64748b;
        }}
        .alert-error {{
            background-color: #fee2e2;
            color: #991b1b;
            border: 1px solid #fca5a5;
            border-radius: 6px;
            padding: 10px 12px;
            font-size: 13px;
            margin-bottom: 16px;
        }}
        .form-group {{
            display: flex;
            flex-direction: column;
            gap: 6px;
            margin-bottom: 16px;
        }}
        label {{
            font-size: 13px;
            font-weight: 600;
            color: #334155;
        }}
        input[type="text"], input[type="password"] {{
            padding: 10px 12px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 14px;
            outline: none;
        }}
        input.lowercase-only {{
            text-transform: lowercase;
        }}
        input:focus {{
            border-color: #1e3a8a;
            box-shadow: 0 0 0 2px rgba(30, 58, 138, 0.15);
        }}
        .btn-login {{
            width: 100%;
            padding: 11px;
            background-color: #1e3a8a;
            color: #ffffff;
            border: none;
            border-radius: 6px;
            font-size: 14.5px;
            font-weight: 600;
            cursor: pointer;
            margin-top: 4px;
            transition: background-color 0.2s;
        }}
        .btn-login:hover {{
            background-color: #1e40af;
        }}
        .login-footer {{
            margin-top: 20px;
            text-align: center;
            font-size: 11.5px;
            color: #cbd5e1;
        }}
    </style>
</head>
<body>
    <div class="login-card">
        <div class="login-header">
            <h1>Personal Finance v1.0</h1>
            <p>Ingresa tu usuario y contraseña para continuar</p>
        </div>

        {error_html}

        <form method="post" action="/login">
            <div class="form-group">
                <label for="login">Usuario</label>
                <input
                    type="text"
                    id="login"
                    name="login"
                    class="lowercase-only"
                    autocomplete="username"
                    oninput="this.value = this.value.toLowerCase();"
                    required
                    autofocus
                >
            </div>
            <div class="form-group">
                <label for="securekey">Contraseña</label>
                <input
                    type="password"
                    id="securekey"
                    name="securekey"
                    autocomplete="current-password"
                    required
                >
            </div>
            <button type="submit" class="btn-login">Ingresar</button>
        </form>
    </div>

    <div class="login-footer">
        ® Technology Solutions All rights reserved 2026
    </div>
</body>
</html>"""


def build_main_html(user: dict) -> str:
    today_us = datetime.now().strftime("%m/%d/%Y")
    full_name = html.escape(f"{user.get('FirstName', '')} {user.get('LastName', '')}".strip() or user.get("login", ""))
    role_name = html.escape(str(user.get("descriptionrol") or ""))
    user_badge_text = f"{full_name} ({role_name})" if role_name else full_name

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Personal Finance v1.0</title>
    <style>
        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f1f5f9;
            color: #1e293b;
            display: flex;
            min-height: 100vh;
            overflow-x: hidden;
        }}

        /* Sidebar izquierdo oscuro y colapsable */
        .sidebar {{
            width: 280px;
            min-width: 280px;
            background-color: #0f172a;
            color: #e2e8f0;
            display: flex;
            flex-direction: column;
            transition: all 0.25s ease;
            z-index: 100;
        }}

        .sidebar.collapsed {{
            width: 0;
            min-width: 0;
            overflow: hidden;
        }}

        .sidebar-header {{
            padding: 20px 18px;
            background-color: #1e3a8a;
            border-bottom: 1px solid #334155;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}

        .brand {{
            font-size: 18px;
            font-weight: 700;
            color: #ffffff;
            letter-spacing: 0.3px;
            white-space: nowrap;
        }}

        .nav-menu {{
            list-style: none;
            padding: 12px 0;
            margin: 0;
            flex: 1;
            overflow-y: auto;
        }}

        .nav-item {{
            margin: 2px 8px;
        }}

        .nav-link, .submenu-toggle {{
            width: 100%;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 10px 14px;
            color: #cbd5e1;
            text-decoration: none;
            font-size: 14px;
            font-weight: 500;
            border: none;
            background: transparent;
            border-radius: 6px;
            cursor: pointer;
            text-align: left;
            transition: background-color 0.2s, color 0.2s;
            white-space: nowrap;
        }}

        .nav-link:hover, .submenu-toggle:hover, .nav-link.active {{
            background-color: #1e3a8a;
            color: #ffffff;
        }}

        .submenu {{
            list-style: none;
            padding: 4px 0 4px 16px;
            margin: 0;
            display: none;
        }}

        .submenu.open {{
            display: block;
        }}

        .submenu .nav-link {{
            font-size: 13px;
            padding: 8px 12px;
            color: #94a3b8;
        }}

        .submenu .nav-link:hover, .submenu .nav-link.active {{
            background-color: #334155;
            color: #ffffff;
        }}

        .chevron {{
            font-size: 11px;
            transition: transform 0.2s ease;
        }}

        .submenu-toggle.open .chevron {{
            transform: rotate(90deg);
        }}

        /* Contenedor principal */
        .main-wrapper {{
            flex: 1;
            display: flex;
            flex-direction: column;
            min-width: 0;
            min-height: 100vh;
        }}

        .topbar {{
            background-color: #ffffff;
            border-bottom: 1px solid #cbd5e1;
            padding: 12px 20px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        }}

        .topbar-left, .topbar-right {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}

        .btn-toggle {{
            background-color: #1e3a8a;
            color: #ffffff;
            border: none;
            border-radius: 6px;
            padding: 7px 12px;
            font-size: 15px;
            cursor: pointer;
            line-height: 1;
        }}

        .btn-toggle:hover {{
            background-color: #1e40af;
        }}

        .page-title {{
            font-size: 18px;
            font-weight: 700;
            color: #0f172a;
            margin: 0;
        }}

        .user-badge {{
            background-color: #dbeafe;
            color: #1e3a8a;
            padding: 6px 12px;
            border-radius: 999px;
            font-size: 12.5px;
            font-weight: 600;
            white-space: nowrap;
        }}

        .date-badge {{
            background-color: #e2e8f0;
            color: #0f172a;
            padding: 6px 12px;
            border-radius: 999px;
            font-size: 13px;
            font-weight: 600;
            white-space: nowrap;
        }}

        .content {{
            flex: 1;
            padding: 16px 20px;
            display: flex;
            flex-direction: column;
        }}

        .card {{
            width: 100%;
            flex: 1;
            background-color: #ffffff;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.08);
            overflow: hidden;
            display: flex;
            flex-direction: column;
            min-height: 76vh;
        }}

        #welcome-panel {{
            padding: 48px 28px;
            text-align: center;
            margin: auto 0;
        }}

        #welcome-panel h1 {{
            margin: 0 0 10px 0;
            color: #1e3a8a;
            font-size: 28px;
        }}

        #welcome-panel p {{
            margin: 0;
            color: #475569;
            font-size: 15px;
        }}

        #modulo-frame {{
            width: 100%;
            flex: 1;
            border: none;
            min-height: 76vh;
            display: none;
        }}

        .footer {{
            text-align: center;
            padding: 12px 16px;
            font-size: 12px;
            color: #64748b;
            background-color: #ffffff;
            border-top: 1px solid #e2e8f0;
        }}
    </style>
</head>
<body>
    <aside class="sidebar" id="sidebar">
        <div class="sidebar-header">
            <div class="brand">Personal Finance v1.0</div>
        </div>

        <ul class="nav-menu">
            <li class="nav-item">
                <button class="nav-link active" onclick="goHome(this)">Inicio</button>
            </li>

            <!-- Mantenimientos -->
            <li class="nav-item">
                <button class="submenu-toggle" onclick="toggleSubmenu(this)">
                    <span>Mantenimientos</span>
                    <span class="chevron">&#9654;</span>
                </button>
                <ul class="submenu">
                    <li><button class="nav-link" onclick="loadModule('/type-accounts/', 'Tipos de cuentas', this)">Tipos de cuentas</button></li>
                    <li><button class="nav-link" onclick="loadModule('/banks/', 'Bancos', this)">Bancos</button></li>
                    <li><button class="nav-link" onclick="loadModule('/accounts/', 'Cuentas de Bancos', this)">Cuentas de Bancos</button></li>
                    <li><button class="nav-link" onclick="loadModule('/categories/', 'Categorías de gastos', this)">Categorías de gastos</button></li>
                    <li><button class="nav-link" onclick="loadModule('/shops/', 'Comercios', this)">Comercios</button></li>
                </ul>
            </li>

            <!-- Operaciones -->
            <li class="nav-item">
                <button class="submenu-toggle" onclick="toggleSubmenu(this)">
                    <span>Operaciones</span>
                    <span class="chevron">&#9654;</span>
                </button>
                <ul class="submenu">
                    <li><button class="nav-link" onclick="loadModule('/transactions/', 'Agregar transacciones', this)">Agregar transacciones</button></li>
                </ul>
            </li>

            <!-- Reportes -->
            <li class="nav-item">
                <button class="submenu-toggle" onclick="toggleSubmenu(this)">
                    <span>Reportes</span>
                    <span class="chevron">&#9654;</span>
                </button>
                <ul class="submenu">
                    <li><button class="nav-link" onclick="loadModule('/reports/by-type-account/', 'Transacciones por tipos de cuentas', this)">Transacciones por tipos de cuentas</button></li>
                    <li><button class="nav-link" onclick="loadModule('/reports/by-bank/', 'Transacciones por bancos', this)">Transacciones por bancos</button></li>
                    <li><button class="nav-link" onclick="loadModule('/reports/by-account/', 'Transacciones por cuentas de Bancos', this)">Transacciones por cuentas de Bancos</button></li>
                    <li><button class="nav-link" onclick="loadModule('/reports/by-category/', 'Transacciones por categoría de gastos', this)">Transacciones por categoría de gastos</button></li>
                    <li><button class="nav-link" onclick="loadModule('/reports/by-shop/', 'Transacciones por comercios', this)">Transacciones por comercios</button></li>
                    <li><button class="nav-link" onclick="loadModule('/reports/by-date/', 'Transacciones por fecha', this)">Transacciones por fecha</button></li>
                </ul>
            </li>

            <!-- Importación / Configuraciones -->
            <li class="nav-item">
                <button class="submenu-toggle" onclick="toggleSubmenu(this)">
                    <span>Importación / Configuraciones</span>
                    <span class="chevron">&#9654;</span>
                </button>
                <ul class="submenu">
                    <li><button class="nav-link" onclick="loadModule('/import/', 'Importar transacciones', this)">Importar transacciones</button></li>
                    <li><button class="nav-link" onclick="loadModule('/users/', 'Crear usuario', this)">Crear usuario</button></li>
                    <li><button class="nav-link" onclick="loadModule('/roles/', 'Crear rol', this)">Crear rol</button></li>
                </ul>
            </li>

            <li class="nav-item">
                <button class="nav-link" onclick="exitApp()">Salir</button>
            </li>
        </ul>
    </aside>

    <div class="main-wrapper">
        <header class="topbar">
            <div class="topbar-left">
                <button class="btn-toggle" onclick="toggleSidebar()" title="Mostrar / ocultar menú">&#9776;</button>
                <h2 class="page-title" id="current-title">Inicio</h2>
            </div>
            <div class="topbar-right">
                <div class="user-badge">{user_badge_text}</div>
                <div class="date-badge">{today_us}</div>
            </div>
        </header>

        <main class="content">
            <div class="card">
                <div id="welcome-panel">
                    <h1>Personal Finance v1.0</h1>
                    <p>Bienvenido, {full_name}. Selecciona una opción en el menú lateral para comenzar.</p>
                </div>
                <iframe id="modulo-frame" title="Módulo activo"></iframe>
            </div>
        </main>

        <footer class="footer">
            ® Technology Solutions All rights reserved 2026
        </footer>
    </div>

    <script>
        function toggleSidebar() {{
            const sidebar = document.getElementById('sidebar');
            sidebar.classList.toggle('collapsed');
        }}

        function toggleSubmenu(button) {{
            button.classList.toggle('open');
            const submenu = button.nextElementSibling;
            submenu.classList.toggle('open');
        }}

        function setActiveLink(button) {{
            document.querySelectorAll('.nav-link').forEach(el => el.classList.remove('active'));
            if (button) {{
                button.classList.add('active');
            }}
        }}

        function goHome(button) {{
            setActiveLink(button);
            document.getElementById('current-title').textContent = 'Inicio';
            document.getElementById('modulo-frame').style.display = 'none';
            document.getElementById('modulo-frame').src = 'about:blank';
            document.getElementById('welcome-panel').style.display = 'block';
        }}

        function loadModule(url, title, button) {{
            setActiveLink(button);
            document.getElementById('current-title').textContent = title;
            document.getElementById('welcome-panel').style.display = 'none';
            const frame = document.getElementById('modulo-frame');
            frame.style.display = 'block';
            frame.src = url;
        }}

        function exitApp() {{
            if (confirm('¿Deseas cerrar sesión y salir de Personal Finance v1.0?')) {{
                window.location.href = '/logout';
            }}
        }}
    </script>
</body>
</html>"""


@app.get("/login", response_class=HTMLResponse)
def login_page(error: str = ""):
    return HTMLResponse(content=build_login_html(error=error))


@app.post("/login")
def login_submit(login: str = Form(...), securekey: str = Form(...)):
    login_clean = login.strip().lower()
    try:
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
                    u.securekey,
                    u.id_rol,
                    COALESCE(r.descriptionrol, '') AS descriptionrol
                FROM Users u
                LEFT JOIN rols r ON u.id_rol = r.id_rol
                WHERE LOWER(u.login) = %s
                LIMIT 1
                """,
                (login_clean,),
            )
            user = cursor.fetchone()
        finally:
            cursor.close()
            conn.close()
    except Exception as exc:
        return RedirectResponse(
            url="/login?error=" + quote_plus(f"Error de conexión: {exc}"),
            status_code=303,
        )

    if not user or not verify_securekey(securekey, user.get("securekey", "")):
        return RedirectResponse(
            url="/login?error=" + quote_plus("Usuario o contraseña incorrectos."),
            status_code=303,
        )

    if str(user.get("status") or "").strip().upper() != "A":
        return RedirectResponse(
            url="/login?error=" + quote_plus("Este usuario se encuentra inactivo."),
            status_code=303,
        )

    token = secrets.token_urlsafe(32)
    ACTIVE_SESSIONS[token] = {
        "id_user": user["id_user"],
        "login": user["login"],
        "FirstName": user.get("FirstName") or "",
        "LastName": user.get("LastName") or "",
        "id_rol": user.get("id_rol"),
        "descriptionrol": user.get("descriptionrol") or "",
    }

    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
    )
    return response


@app.get("/logout")
def logout(request: Request):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if token:
        ACTIVE_SESSIONS.pop(token, None)
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return response


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    return HTMLResponse(content=build_main_html(user))


# 4.- Ejecución
# Ejecutar con: uvicorn main:app --reload --host 127.0.0.1 --port 8000
