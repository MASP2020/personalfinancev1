# 1.- Importar módulos o librerías
from datetime import datetime
import importlib
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from mant_type_accounts import router as type_accounts_router
from mant_banks import router as banks_router
from mant_accounts import router as accounts_router
from mant_categories import router as categories_router
from mant_shops import router as shops_router
from mant_transactions import router as transactions_router
from rep_transtipocuenta import router as rep_transtipocuenta_router
from rep_transbancos import router as rep_transbancos_router

# "import" es palabra reservada en Python, se carga con importlib
import_module = importlib.import_module("import")
import_router = import_module.router


# 2.- Creación de variables
app = FastAPI(title="Personal Finance v1.0")

# Registrar routers de Mantenimientos
app.include_router(type_accounts_router)
app.include_router(banks_router)
app.include_router(accounts_router)
app.include_router(categories_router)
app.include_router(shops_router)

# Registrar routers de Operaciones
app.include_router(transactions_router)
app.include_router(import_router)

# Registrar routers de Reportes
app.include_router(rep_transtipocuenta_router)
app.include_router(rep_transbancos_router)


# 3.- Definición de funciones generales
def build_main_html() -> str:
    today_us = datetime.now().strftime("%m/%d/%Y")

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
            background-color: #1e293b;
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

        .submenu .nav-link.disabled {{
            opacity: 0.5;
            cursor: not-allowed;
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
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        }}

        .topbar-left {{
            display: flex;
            align-items: center;
            gap: 12px;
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
                    <li><button class="nav-link" onclick="loadModule('/import/', 'Importar transacciones', this)">Importar transacciones</button></li>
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
                    <li><button class="nav-link disabled" onclick="pendingModule('Transacciones por cuentas de banco')">Transacciones por cuentas de banco</button></li>
                    <li><button class="nav-link disabled" onclick="pendingModule('Transacciones por categoría de gastos')">Transacciones por categoría de gastos</button></li>
                    <li><button class="nav-link disabled" onclick="pendingModule('Transacciones por comercios')">Transacciones por comercios</button></li>
                    <li><button class="nav-link disabled" onclick="pendingModule('Transacciones por fechas')">Transacciones por fechas</button></li>
                </ul>
            </li>

            <li class="nav-item">
                <button class="nav-link" onclick="pendingModule('Importación / Configuraciones')">Importación / Configuraciones</button>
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
            <div class="date-badge">{today_us}</div>
        </header>

        <main class="content">
            <div class="card">
                <div id="welcome-panel">
                    <h1>Personal Finance v1.0</h1>
                    <p>Selecciona una opción en el menú lateral para comenzar.</p>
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

        function pendingModule(title) {{
            alert('La opción "' + title + '" aún está pendiente de implementar.');
        }}

        function exitApp() {{
            if (confirm('¿Deseas salir de Personal Finance v1.0?')) {{
                window.close();
                document.body.innerHTML = '<div style="margin:auto;text-align:center;font-family:Segoe UI,sans-serif;padding:40px;"><h2>Sesión finalizada</h2><p>Puedes cerrar esta pestaña del navegador.</p></div>';
            }}
        }}
    </script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse(content=build_main_html())


# 4.- Ejecución
# Ejecutar con: uvicorn main:app --reload --host 127.0.0.1 --port 8000
