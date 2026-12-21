# ----------------------------------------------------------------
# 1.- Importar módulos o librerías

import time, datetime
import importlib
import_router = importlib.import_module("import").router

from connection import get_connection  # Importar la función para conectarse a la Base de Datos connection.py
from mant_type_accounts import router as type_accounts_router
from mant_banks import router as banks_router
from mant_accounts import router as accounts_router
from mant_categories import router as categories_router
from mant_shops import router as shops_router
from mant_transactions import router as transactions_router

from fastapi import FastAPI, HTTPException #, FastAPI, Depends, status
from fastapi.responses import HTMLResponse
from datetime import datetime
from mysql.connector import Error

import mysql.connector
import uvicorn


# ----------------------------------------------------------------
# 2.- Creación de variables

MENU_OPCIONES = [
    {"id": "inicio", "titulo": "Inicio", "descripcion": "Resumen general de Personal Finance v1.0."},
    {
        "id": "mantenimientos",
        "titulo": "Mantenimientos",
        "descripcion": "Gestión de catálogos y registros maestros.",
        "submenu": [
            {
                "id": "tipos_cuentas",
                "titulo": "Tipos de cuentas",
                "descripcion": "Administrar los tipos de cuentas disponibles.",
                "url": "/type-accounts/",
            },
            {
                "id": "bancos",
                "titulo": "Bancos",
                "descripcion": "Administrar el catálogo de bancos.",
                "url": "/banks/",
            },
            {
                "id": "cuentas_bancos",
                "titulo": "Cuentas de Bancos",
                "descripcion": "Administrar las cuentas bancarias registradas.",
                "url": "/accounts/",
            },
            {
                "id": "categorias_gastos",
                "titulo": "Categorías de gastos",
                "descripcion": "Administrar las categorías para clasificar gastos.",
                "url": "/categories/",
            },
            {
                "id": "comercios",
                "titulo": "Comercios",
                "descripcion": "Administrar el catálogo de comercios.",
                "url": "/shops/",
            },
        ],
    },
    {
        "id": "operaciones",
        "titulo": "Operaciones",
        "descripcion": "Procesos y movimientos diarios.",
        "submenu": [
            {
                "id": "agregar_transacciones",
                "titulo": "Agregar transacciones",
                "descripcion": "Registrar ingresos o gastos manualmente.",
                "url": "/transactions/",
            },
            {
                "id": "importar_transacciones",
                "titulo": "Importar transacciones",
                "descripcion": "Cargar transacciones desde un archivo.",
                "url": "/import/",
            },
        ],
    },
    {
        "id": "reportes",
        "titulo": "Reportes",
        "descripcion": "Consultas y exportación de informes.",
        "submenu": [
            {
                "id": "rep_tipos_cuentas",
                "titulo": "Transacciones por tipos de cuentas",
                "descripcion": "Resumen de transacciones agrupadas por tipo de cuenta.",
            },
            {
                "id": "rep_bancos",
                "titulo": "Transacciones por bancos",
                "descripcion": "Resumen de transacciones agrupadas por banco.",
            },
            {
                "id": "rep_cuentas_banco",
                "titulo": "Transacciones por cuentas de banco",
                "descripcion": "Detalle de transacciones por cada cuenta bancaria.",
            },
            {
                "id": "rep_categorias_gastos",
                "titulo": "Transacciones por categoría de gastos",
                "descripcion": "Resumen de transacciones agrupadas por categoría de gasto.",
            },
            {
                "id": "rep_comercios",
                "titulo": "Transacciones por comercios",
                "descripcion": "Resumen de transacciones agrupadas por comercio.",
            },
            {
                "id": "rep_fechas",
                "titulo": "Transacciones por fechas",
                "descripcion": "Consulta de transacciones filtradas por rango de fechas.",
            },
        ],
    },
    {"id": "configuraciones", "titulo": "Importación / Configuraciones", "descripcion": "Carga de datos y ajustes del sistema."},
    {"id": "salir", "titulo": "Salir", "descripcion": "Has salido de la vista actual. Puedes volver desde el menú lateral."},
]


# ----------------------------------------------------------------
# 3.- Definición de funciones generales

app = FastAPI()
app.title = "Application name: Personal Finance v1.0"
app.include_router(type_accounts_router)
app.include_router(banks_router)
app.include_router(accounts_router)
app.include_router(categories_router)
app.include_router(shops_router)
app.include_router(transactions_router)
app.include_router(import_router)

def generar_html_menu():
    bloques = []
    for i, op in enumerate(MENU_OPCIONES):
        activo = " active" if i == 0 else ""
        if "submenu" in op:
            sub_items = "\n".join(
                f'<button type="button" class="nav-subitem" title="{sub["titulo"]}" '
                f'onclick="seleccionarOpcion(\'{sub["id"]}\', \'{sub["titulo"]}\', \'{sub["descripcion"]}\', this, \'{sub.get("url", "")}\')">'
                f'{sub["titulo"]}</button>'
                for sub in op["submenu"]
            )
            bloques.append(
                f"""
                <div class="nav-group">
                    <button type="button" class="nav-item has-submenu" onclick="toggleSubmenu('{op["id"]}', this)">
                        <span>{op["titulo"]}</span>
                        <span class="arrow">▾</span>
                    </button>
                    <div class="submenu" id="submenu-{op["id"]}">
                        {sub_items}
                    </div>
                </div>
                """
            )
        else:
            clase_extra = " nav-exit" if op["id"] == "salir" else ""
            bloques.append(
                f'<button type="button" class="nav-item{activo}{clase_extra}" '
                f'onclick="seleccionarOpcion(\'{op["id"]}\', \'{op["titulo"]}\', \'{op["descripcion"]}\', this, \'{op.get("url", "")}\')">'
                f'{op["titulo"]}</button>'
            )
    return "\n".join(bloques)


@app.get("/", response_class=HTMLResponse)
def home():
    botones_menu = generar_html_menu()
    fecha_actual = datetime.now().strftime("%m/%d/%Y")

    return f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Personal Finance v1.0</title>
        <style>
            * {{
                box-sizing: border-box;
                margin: 0;
                padding: 0;
                font-family: Arial, sans-serif;
            }}
            body {{
                display: flex;
                min-height: 100vh;
                background: #f4f6f9;
                color: #1f2937;
            }}
            .sidebar {{
                width: 280px;
                background: #1e293b;
                color: #f8fafc;
                display: flex;
                flex-direction: column;
                padding: 20px 14px;
                transition: width 0.2s ease;
            }}
            .sidebar.collapsed {{
                width: 70px;
            }}
            .sidebar-header {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                margin-bottom: 24px;
                padding: 0 6px;
            }}
            .brand {{
                font-size: 16px;
                font-weight: bold;
                white-space: nowrap;
                overflow: hidden;
            }}
            .sidebar.collapsed .brand,
            .sidebar.collapsed .submenu,
            .sidebar.collapsed .arrow,
            .sidebar.collapsed .sidebar-footer {{
                display: none !important;
            }}
            .toggle-btn {{
                background: transparent;
                border: 1px solid #475569;
                color: #f8fafc;
                border-radius: 6px;
                padding: 4px 8px;
                cursor: pointer;
                font-size: 14px;
            }}
            .nav-group {{
                width: 100%;
            }}
            .nav-item {{
                width: 100%;
                text-align: left;
                background: transparent;
                border: none;
                color: #cbd5e1;
                padding: 12px 14px;
                margin-bottom: 6px;
                border-radius: 8px;
                cursor: pointer;
                font-size: 14px;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
                transition: background 0.15s ease, color 0.15s ease;
            }}
            .has-submenu {{
                display: flex;
                align-items: center;
                justify-content: space-between;
            }}
            .arrow {{
                font-size: 12px;
                transition: transform 0.2s ease;
            }}
            .has-submenu.open .arrow {{
                transform: rotate(180deg);
            }}
            .submenu {{
                display: none;
                flex-direction: column;
                margin: -2px 0 8px 12px;
                border-left: 2px solid #334155;
                padding-left: 10px;
            }}
            .submenu.open {{
                display: flex;
            }}
            .nav-subitem {{
                width: 100%;
                text-align: left;
                background: transparent;
                border: none;
                color: #94a3b8;
                padding: 9px 12px;
                margin-bottom: 4px;
                border-radius: 6px;
                cursor: pointer;
                font-size: 13px;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
                transition: background 0.15s ease, color 0.15s ease;
            }}
            .nav-item:hover,
            .nav-subitem:hover {{
                background: #334155;
                color: #ffffff;
            }}
            .nav-item.active,
            .nav-subitem.active {{
                background: #2563eb;
                color: #ffffff;
                font-weight: bold;
            }}
            .nav-exit {{
                margin-top: auto;
                color: #fca5a5;
            }}
            .sidebar-footer {{
                margin-top: 12px;
                padding-top: 12px;
                border-top: 1px solid #334155;
                font-size: 11px;
                color: #94a3b8;
                text-align: center;
                line-height: 1.4;
            }}
            .content {{
                flex: 1;
                padding: 20px 32px 32px;
                display: flex;
                flex-direction: column;
            }}
            .topbar {{
                display: flex;
                justify-content: flex-end;
                margin-bottom: 16px;
            }}
            .date-badge {{
                background: #ffffff;
                color: #334155;
                padding: 8px 14px;
                border-radius: 8px;
                font-size: 13px;
                font-weight: bold;
                box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
            }}
            .card {{
                background: #ffffff;
                border-radius: 10px;
                padding: 24px;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
                width: 100%;
            }}
            .card h1 {{
                font-size: 24px;
                margin-bottom: 10px;
            }}
            .card p {{
                color: #4b5563;
                line-height: 1.5;
            }}
            .module-frame {{
                display: none;
                width: 100%;
                flex: 1;
                min-height: 75vh;
                border: none;
                border-radius: 10px;
                background: #f4f6f9;
            }}
        </style>
    </head>
    <body>
        <aside class="sidebar" id="sidebar">
            <div class="sidebar-header">
                <span class="brand">Personal Finance v1.0</span>
                <button type="button" class="toggle-btn" onclick="toggleSidebar()" title="Contraer / Expandir">☰</button>
            </div>
            {botones_menu}
            <div class="sidebar-footer">
                ® Technology Solutions All rights reserved 2026
            </div>
        </aside>

        <main class="content">
            <div class="topbar">
                <div class="date-badge">{fecha_actual}</div>
            </div>
            <div class="card" id="vista-card">
                <h1 id="titulo-vista">{MENU_OPCIONES[0]["titulo"]}</h1>
                <p id="descripcion-vista">{MENU_OPCIONES[0]["descripcion"]}</p>
            </div>
            <iframe id="modulo-frame" class="module-frame" title="Módulo activo"></iframe>
        </main>

        <script>
            function seleccionarOpcion(id, titulo, descripcion, boton, url) {{
                document.querySelectorAll('.nav-item, .nav-subitem').forEach(btn => btn.classList.remove('active'));
                boton.classList.add('active');

                const card = document.getElementById('vista-card');
                const frame = document.getElementById('modulo-frame');

                if (url) {{
                    card.style.display = 'none';
                    frame.style.display = 'block';
                    frame.src = url;
                }} else {{
                    frame.style.display = 'none';
                    frame.src = '';
                    card.style.display = 'block';
                    document.getElementById('titulo-vista').textContent = titulo;
                    document.getElementById('descripcion-vista').textContent = descripcion;
                }}
            }}

            function toggleSubmenu(id, boton) {{
                const sidebar = document.getElementById('sidebar');
                if (sidebar.classList.contains('collapsed')) {{
                    sidebar.classList.remove('collapsed');
                }}
                const submenu = document.getElementById('submenu-' + id);
                if (!submenu) return;
                submenu.classList.toggle('open');
                boton.classList.toggle('open');
            }}

            function toggleSidebar() {{
                document.getElementById('sidebar').classList.toggle('collapsed');
            }}
        </script>
    </body>
    </html>
    """


# ----------------------------------------------------------------
# 4.- Ejecución

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)

#=========================================================================================
