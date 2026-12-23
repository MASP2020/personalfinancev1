# 1.- Importar módulos o librerías
from datetime import datetime
from decimal import Decimal
import hashlib
import hmac
import html
import importlib
import json
import secrets
from urllib.parse import quote_plus
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from connection import get_connection
from mant_type_accounts import router as type_accounts_router
from mant_banks import router as banks_router
from mant_accounts import router as accounts_router
from mant_categories import router as categories_router
from mant_income_categories import router as income_categories_router
from mant_shops import router as shops_router
from mant_transactions import router as transactions_router
from mant_income import router as income_router
from mant_users import router as users_router
from mant_roles import router as roles_router
from rep_transtipocuenta import router as rep_transtipocuenta_router
from rep_transbancos import router as rep_transbancos_router
from rep_transcuentasbancos import router as rep_transcuentasbancos_router
from rep_transcategoriasgastos import router as rep_transcategoriasgastos_router
from rep_transcomercios import router as rep_transcomercios_router
from rep_transbydate import router as rep_transbydate_router
from rep_taxesbydate import router as rep_taxesbydate_router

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
app.include_router(income_categories_router)
app.include_router(shops_router)

# Registrar routers de Operaciones
app.include_router(transactions_router)
app.include_router(income_router)

# Registrar routers de Reportes
app.include_router(rep_transtipocuenta_router)
app.include_router(rep_transbancos_router)
app.include_router(rep_transcuentasbancos_router)
app.include_router(rep_transcategoriasgastos_router)
app.include_router(rep_transcomercios_router)
app.include_router(rep_transbydate_router)
app.include_router(rep_taxesbydate_router)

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


def get_last_3_months(now: datetime):
    """Devuelve los últimos 3 meses calendario en orden cronológico [(año, mes, etiqueta), ...]."""
    months = []
    for offset in (2, 1, 0):
        year = now.year
        month = now.month - offset
        if month <= 0:
            month += 12
            year -= 1
        label = datetime(year, month, 1).strftime("%B %Y")
        months.append((year, month, label))
    return months


def get_dashboard_data() -> dict:
    now = datetime.now()
    current_year = now.year
    last_3 = get_last_3_months(now)

    monthly_totals = {m: 0.0 for m in range(1, 13)}
    shops_by_month = []
    cats_by_month = []
    error_msg = ""

    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            # a) Gastos por mes/año del año en curso
            cursor.execute(
                """
                SELECT MONTH(date_transaction) AS mes,
                       COALESCE(SUM(TotalMount), 0) AS total
                FROM transactions
                WHERE YEAR(date_transaction) = %s
                GROUP BY MONTH(date_transaction)
                ORDER BY mes ASC
                """,
                (current_year,),
            )
            for row in cursor.fetchall():
                mes_num = int(row["mes"])
                if 1 <= mes_num <= 12:
                    monthly_totals[mes_num] = float(Decimal(str(row["total"] or 0)))

            # b) Gastos por Comercios para cada uno de los últimos 3 meses
            for yr, mo, label in last_3:
                cursor.execute(
                    """
                    SELECT COALESCE(sh.description_shops, 'Sin Comercio') AS label,
                           COALESCE(SUM(tr.TotalMount), 0) AS total
                    FROM transactions tr
                    LEFT JOIN shops sh ON tr.id_shop = sh.id_shop
                    WHERE YEAR(tr.date_transaction) = %s
                      AND MONTH(tr.date_transaction) = %s
                    GROUP BY label
                    ORDER BY total DESC
                    """,
                    (yr, mo),
                )
                rows = cursor.fetchall()
                labels = [str(r["label"]) for r in rows]
                values = [round(float(Decimal(str(r["total"] or 0))), 2) for r in rows]
                shops_by_month.append({
                    "id": f"shop_{yr}_{mo}",
                    "label": label,
                    "labels": labels,
                    "values": values,
                    "total": round(sum(values), 2),
                })

            # c) Gastos por Categoría para cada uno de los últimos 3 meses
            for yr, mo, label in last_3:
                cursor.execute(
                    """
                    SELECT COALESCE(cat.description_category, 'Sin Categoría') AS label,
                           COALESCE(SUM(tr.TotalMount), 0) AS total
                    FROM transactions tr
                    LEFT JOIN categories cat ON tr.id_category = cat.id_category
                    WHERE YEAR(tr.date_transaction) = %s
                      AND MONTH(tr.date_transaction) = %s
                    GROUP BY label
                    ORDER BY total DESC
                    """,
                    (yr, mo),
                )
                rows = cursor.fetchall()
                labels = [str(r["label"]) for r in rows]
                values = [round(float(Decimal(str(r["total"] or 0))), 2) for r in rows]
                cats_by_month.append({
                    "id": f"cat_{yr}_{mo}",
                    "label": label,
                    "labels": labels,
                    "values": values,
                    "total": round(sum(values), 2),
                })
        finally:
            cursor.close()
            conn.close()
    except Exception as exc:
        error_msg = f"No se pudieron cargar las estadísticas: {exc}"
        for yr, mo, label in last_3:
            if len(shops_by_month) < 3:
                shops_by_month.append({"id": f"shop_{yr}_{mo}", "label": label, "labels": [], "values": [], "total": 0.0})
            if len(cats_by_month) < 3:
                cats_by_month.append({"id": f"cat_{yr}_{mo}", "label": label, "labels": [], "values": [], "total": 0.0})

    month_names_short = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    bar_labels = [f"{month_names_short[m - 1]}/{current_year}" for m in range(1, 13)]
    bar_values = [round(monthly_totals[m], 2) for m in range(1, 13)]

    return {
        "year": current_year,
        "bar_labels": bar_labels,
        "bar_values": bar_values,
        "shops_by_month": shops_by_month,
        "cats_by_month": cats_by_month,
        "error": error_msg,
    }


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


def build_pie_card_html(item: dict) -> str:
    title = html.escape(item["label"])
    total_str = f"${item['total']:,.2f}"
    if item["values"]:
        body = f'<div class="chart-wrap pie-wrap"><canvas id="{item["id"]}"></canvas></div>'
    else:
        body = '<div class="empty-chart">Sin gastos registrados en este mes.</div>'
    return f"""
        <div class="chart-card">
            <div class="chart-card-header">
                <h3>{title}</h3>
                <span class="mini-total">{total_str}</span>
            </div>
            {body}
        </div>
    """


def build_main_html(user: dict, dashboard: dict) -> str:
    today_us = datetime.now().strftime("%m/%d/%Y")
    full_name = html.escape(f"{user.get('FirstName', '')} {user.get('LastName', '')}".strip() or user.get("login", ""))
    role_name = html.escape(str(user.get("descriptionrol") or ""))
    user_badge_text = f"{full_name} ({role_name})" if role_name else full_name

    year_total = sum(dashboard["bar_values"])

    error_banner = (
        f'<div class="dash-error">{html.escape(dashboard["error"])}</div>'
        if dashboard.get("error")
        else ""
    )

    shops_cards_html = "".join(build_pie_card_html(m) for m in dashboard["shops_by_month"])
    cats_cards_html = "".join(build_pie_card_html(m) for m in dashboard["cats_by_month"])

    bar_labels_json = json.dumps(dashboard["bar_labels"], ensure_ascii=False)
    bar_values_json = json.dumps(dashboard["bar_values"])
    shops_by_month_json = json.dumps(dashboard["shops_by_month"], ensure_ascii=False)
    cats_by_month_json = json.dumps(dashboard["cats_by_month"], ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Personal Finance v1.0</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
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

        /* Encabezado superior + Dashboard Estadístico */
        #welcome-panel {{
            padding: 22px 26px 28px 26px;
            width: 100%;
        }}

        .welcome-header {{
            text-align: center;
            padding-bottom: 16px;
            margin-bottom: 18px;
            border-bottom: 1px solid #e2e8f0;
        }}

        .welcome-header h1 {{
            margin: 0 0 6px 0;
            color: #1e3a8a;
            font-size: 28px;
        }}

        .welcome-header p {{
            margin: 0;
            color: #475569;
            font-size: 14.5px;
        }}

        .dashboard-title-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 10px;
            margin-bottom: 14px;
        }}

        .dashboard-title {{
            font-size: 17px;
            font-weight: 700;
            color: #0f172a;
            margin: 0;
        }}

        .kpi-pill {{
            background-color: #f1f5f9;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 6px 12px;
            font-size: 12.5px;
            color: #334155;
        }}

        .kpi-pill strong {{
            color: #1e3a8a;
        }}

        .section-heading {{
            font-size: 15px;
            font-weight: 700;
            color: #1e3a8a;
            margin: 22px 0 10px 0;
            padding-left: 8px;
            border-left: 4px solid #1e3a8a;
        }}

        .dash-error {{
            background-color: #fee2e2;
            color: #991b1b;
            border: 1px solid #fca5a5;
            border-radius: 6px;
            padding: 10px 14px;
            margin-bottom: 14px;
            font-size: 13px;
        }}

        .charts-grid-3 {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 16px;
        }}

        .chart-card {{
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 14px 16px;
            display: flex;
            flex-direction: column;
        }}

        .chart-card-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            margin-bottom: 10px;
        }}

        .chart-card h3 {{
            margin: 0;
            font-size: 13.5px;
            color: #0f172a;
        }}

        .mini-total {{
            font-size: 12px;
            font-weight: 700;
            color: #1e3a8a;
            background-color: #dbeafe;
            padding: 2px 8px;
            border-radius: 999px;
            white-space: nowrap;
        }}

        .chart-wrap {{
            position: relative;
            width: 100%;
            height: 260px;
        }}

        .pie-wrap {{
            height: 250px;
            display: flex;
            align-items: center;
            justify-content: center;
        }}

        .empty-chart {{
            height: 220px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #64748b;
            font-size: 13px;
            border: 1px dashed #cbd5e1;
            border-radius: 8px;
            background-color: #ffffff;
            text-align: center;
            padding: 14px;
        }}

        @media (max-width: 1120px) {{
            .charts-grid-3 {{
                grid-template-columns: 1fr;
            }}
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
                    <li><button class="nav-link" onclick="loadModule('/income-categories/', 'Categorías de Ingresos', this)">Categorías de Ingresos</button></li>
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
                    <li><button class="nav-link" onclick="loadModule('/income/', 'Registrar ingresos', this)">Registrar ingresos</button></li>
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
                    <li><button class="nav-link" onclick="loadModule('/reports/taxes-by-date/', 'Taxes pagados por mes/año', this)">Taxes pagados por mes/año</button></li>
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
                    <div class="welcome-header">
                        <h1>Personal Finance v1.0</h1>
                        <p>Bienvenido, {full_name}. Selecciona una opción en el menú lateral para comenzar.</p>
                    </div>

                    <div class="dashboard-title-row">
                        <h2 class="dashboard-title">Dashboard Estadístico</h2>
                        <div class="kpi-pill">Total Año {dashboard['year']}: <strong>${year_total:,.2f}</strong></div>
                    </div>

                    {error_banner}

                    <!-- a) Barra anual -->
                    <div class="chart-card">
                        <div class="chart-card-header">
                            <h3>Total de Gastos por Mes/Año ({dashboard['year']})</h3>
                        </div>
                        <div class="chart-wrap">
                            <canvas id="monthlyBarChart"></canvas>
                        </div>
                    </div>

                    <!-- b) 3 pasteles de Comercios (últimos 3 meses) -->
                    <div class="section-heading">Gastos por Comercios (Últimos 3 meses)</div>
                    <div class="charts-grid-3">
                        {shops_cards_html}
                    </div>

                    <!-- c) 3 pasteles de Categoría (últimos 3 meses) -->
                    <div class="section-heading">Gastos por Categoría (Últimos 3 meses)</div>
                    <div class="charts-grid-3">
                        {cats_cards_html}
                    </div>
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

        // Configuración de gráficos (Chart.js)
        const palette = [
            '#1e3a8a', '#2563eb', '#0284c7', '#0d9488', '#16a34a',
            '#ca8a04', '#ea580c', '#dc2626', '#9333ea', '#db2777',
            '#475569', '#64748b'
        ];

        function formatUSD(value) {{
            return '$' + Number(value || 0).toLocaleString('en-US', {{
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            }});
        }}

        function renderPie(canvasId, labels, values, colorOffset) {{
            const ctx = document.getElementById(canvasId);
            if (!ctx || !values || values.length === 0) return;
            new Chart(ctx, {{
                type: 'pie',
                data: {{
                    labels: labels,
                    datasets: [{{
                        data: values,
                        backgroundColor: labels.map((_, i) => palette[(i + colorOffset) % palette.length]),
                        borderColor: '#ffffff',
                        borderWidth: 2
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{
                            position: 'bottom',
                            labels: {{
                                boxWidth: 12,
                                font: {{ size: 11 }}
                            }}
                        }},
                        tooltip: {{
                            callbacks: {{
                                label: ctx => ` ${{ctx.label}}: ${{formatUSD(ctx.parsed)}}`
                            }}
                        }}
                    }}
                }}
            }});
        }}

        const barLabels = {bar_labels_json};
        const barValues = {bar_values_json};
        const shopsByMonth = {shops_by_month_json};
        const catsByMonth = {cats_by_month_json};

        // a) Gráfico de barra - Gastos por Mes/Año (año en curso)
        const monthlyCtx = document.getElementById('monthlyBarChart');
        if (monthlyCtx) {{
            new Chart(monthlyCtx, {{
                type: 'bar',
                data: {{
                    labels: barLabels,
                    datasets: [{{
                        label: 'Total Gastado (USD)',
                        data: barValues,
                        backgroundColor: 'rgba(30, 58, 138, 0.85)',
                        borderColor: '#1e3a8a',
                        borderWidth: 1,
                        borderRadius: 6
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{ display: false }},
                        tooltip: {{
                            callbacks: {{
                                label: ctx => ' ' + formatUSD(ctx.parsed.y)
                            }}
                        }}
                    }},
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            ticks: {{
                                callback: value => formatUSD(value)
                            }}
                        }}
                    }}
                }}
            }});
        }}

        // b) 3 pasteles de Comercios (últimos 3 meses)
        shopsByMonth.forEach((m, idx) => renderPie(m.id, m.labels, m.values, idx));

        // c) 3 pasteles de Categoría (últimos 3 meses)
        catsByMonth.forEach((m, idx) => renderPie(m.id, m.labels, m.values, idx + 3));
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
    dashboard = get_dashboard_data()
    return HTMLResponse(content=build_main_html(user, dashboard))


# 4.- Ejecución
# Ejecutar con: uvicorn main:app --reload --host 127.0.0.1 --port 8000
