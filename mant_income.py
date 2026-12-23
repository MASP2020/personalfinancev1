# ----------------------------------------------------------------
# 1.- Importar módulos o librerías

from datetime import datetime
from decimal import Decimal
from typing import Optional

from connection import get_connection
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from mysql.connector import Error
from pydantic import BaseModel


# ----------------------------------------------------------------
# 2.- Creación de variables

router = APIRouter(prefix="/income", tags=["mant_income"])

TABLE_NAME = "income"
PK_COLUMN = "id_income"


class IncomeIn(BaseModel):
    date_income: str
    id_account: int
    income_ref: Optional[str] = ""
    id_category_income: int
    totalMount_income: float


# ----------------------------------------------------------------
# 3.- Definición de funciones / endpoints CRUD

def get_finance_connection():
    conn = get_connection()
    if conn is None:
        raise HTTPException(status_code=500, detail="No se pudo conectar a la base de datos.")
    cursor = conn.cursor()
    cursor.execute("USE finance")
    cursor.close()
    return conn


def normalizar_fecha(valor: str) -> str:
    texto = (valor or "").strip()
    if not texto:
        raise HTTPException(status_code=400, detail="La fecha del ingreso es obligatoria.")

    formatos = (
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    )
    for fmt in formatos:
        try:
            dt = datetime.strptime(texto, fmt)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue

    raise HTTPException(status_code=400, detail="Formato de fecha inválido.")


def serializar_fila(row: dict) -> dict:
    dt = row.get("date_income")
    if isinstance(dt, datetime):
        date_input = dt.strftime("%Y-%m-%dT%H:%M")
        date_display = dt.strftime("%m/%d/%Y %H:%M")
    else:
        raw = str(dt or "")
        date_input = raw.replace(" ", "T")[:16]
        date_display = raw[:16]

    monto = row.get("totalMount_income")
    if isinstance(monto, Decimal):
        monto = float(monto)

    return {
        "id_income": row.get("id_income"),
        "date_income": date_input,
        "date_display": date_display,
        "id_account": row.get("id_account"),
        "account_name": row.get("account_name") or "",
        "income_ref": row.get("income_ref") or "",
        "id_category_income": row.get("id_category_income"),
        "description_category_income": row.get("description_category_income") or "",
        "totalMount_income": float(monto or 0),
    }


@router.get("/api/accounts")
def listar_accounts():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT id_account, Account
            FROM accounts
            ORDER BY Account
        """
        cursor.execute(query)
        return cursor.fetchall()
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.get("/api/categories")
def listar_income_categories():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT id_category_income, description_category_income
            FROM income_categories
            ORDER BY description_category_income
        """
        cursor.execute(query)
        return cursor.fetchall()
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.get("/api")
def listar_income():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT
                i.id_income,
                i.date_income,
                i.id_account,
                a.Account AS account_name,
                i.income_ref,
                i.id_category_income,
                ic.description_category_income,
                i.totalMount_income
            FROM income i
            LEFT JOIN accounts a ON i.id_account = a.id_account
            LEFT JOIN income_categories ic ON i.id_category_income = ic.id_category_income
            ORDER BY i.id_income DESC
        """
        cursor.execute(query)
        return [serializar_fila(row) for row in cursor.fetchall()]
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.post("/api")
def crear_income(payload: IncomeIn):
    fecha_sql = normalizar_fecha(payload.date_income)
    referencia = (payload.income_ref or "").strip()[:55]

    if payload.id_account <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar una cuenta.")
    if payload.id_category_income <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar una categoría de ingreso.")
    if payload.totalMount_income <= 0:
        raise HTTPException(status_code=400, detail="El monto debe ser mayor que 0.")

    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            INSERT INTO {TABLE_NAME}
                (date_income, id_account, income_ref, id_category_income, totalMount_income)
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(
            query,
            (
                fecha_sql,
                payload.id_account,
                referencia,
                payload.id_category_income,
                round(payload.totalMount_income, 2),
            ),
        )
        conn.commit()
        return {"id_income": cursor.lastrowid, "message": "Ingreso registrado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.put("/api/{record_id}")
def actualizar_income(record_id: int, payload: IncomeIn):
    fecha_sql = normalizar_fecha(payload.date_income)
    referencia = (payload.income_ref or "").strip()[:55]

    if payload.id_account <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar una cuenta.")
    if payload.id_category_income <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar una categoría de ingreso.")
    if payload.totalMount_income <= 0:
        raise HTTPException(status_code=400, detail="El monto debe ser mayor que 0.")

    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            UPDATE {TABLE_NAME}
            SET
                date_income = %s,
                id_account = %s,
                income_ref = %s,
                id_category_income = %s,
                totalMount_income = %s
            WHERE {PK_COLUMN} = %s
        """
        cursor.execute(
            query,
            (
                fecha_sql,
                payload.id_account,
                referencia,
                payload.id_category_income,
                round(payload.totalMount_income, 2),
                record_id,
            ),
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Registro no encontrado.")
        return {"message": "Ingreso actualizado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.delete("/api/{record_id}")
def eliminar_income(record_id: int):
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"DELETE FROM {TABLE_NAME} WHERE {PK_COLUMN} = %s"
        cursor.execute(query, (record_id,))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Registro no encontrado.")
        return {"message": "Ingreso eliminado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# ----------------------------------------------------------------
# 4.- Ejecución / Vista HTML

@router.get("/", response_class=HTMLResponse)
def pantalla_income():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Ingresos</title>
        <style>
            * { box-sizing: border-box; font-family: Arial, sans-serif; }
            body { margin: 0; padding: 24px; background: #f4f6f9; color: #1f2937; }
            .card {
                background: #ffffff;
                border-radius: 10px;
                padding: 24px;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
                width: 100%;
                margin-bottom: 20px;
            }
            h1 { margin: 0 0 16px; font-size: 22px; }
            .form-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
                gap: 12px;
                align-items: flex-end;
            }
            .field { display: flex; flex-direction: column; }
            label { font-size: 13px; margin-bottom: 4px; color: #475569; font-weight: bold; }
            input, select {
                padding: 10px 12px;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                font-size: 14px;
                background: #ffffff;
            }
            .form-actions {
                display: flex;
                gap: 10px;
                margin-top: 14px;
                flex-wrap: wrap;
            }
            .search-bar {
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
                align-items: center;
                margin-bottom: 14px;
            }
            .search-input {
                flex: 1;
                min-width: 240px;
                max-width: 460px;
            }
            .search-summary {
                margin-left: auto;
                display: flex;
                gap: 14px;
                align-items: center;
                font-size: 13px;
                color: #64748b;
            }
            .total-badge {
                background: #ecfdf5;
                color: #065f46;
                padding: 6px 10px;
                border-radius: 999px;
                font-weight: bold;
                font-size: 13px;
            }
            .btn {
                padding: 10px 16px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-size: 14px;
                font-weight: bold;
            }
            .btn-primary { background: #2563eb; color: #ffffff; }
            .btn-secondary { background: #e2e8f0; color: #1e293b; }
            .btn-edit { background: #f59e0b; color: #ffffff; padding: 6px 10px; font-size: 12px; }
            .btn-delete { background: #ef4444; color: #ffffff; padding: 6px 10px; font-size: 12px; }
            .table-wrap { overflow-x: auto; }
            table { width: 100%; border-collapse: collapse; margin-top: 8px; }
            th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 14px; }
            th { background: #f8fafc; color: #334155; white-space: nowrap; }
            td.amount, th.amount { text-align: right; white-space: nowrap; }
            .actions { display: flex; gap: 6px; white-space: nowrap; }
            #mensaje { margin-top: 10px; font-size: 13px; color: #0f766e; min-height: 18px; }
            .error { color: #b91c1c !important; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Ingresos</h1>
            <form id="form-income">
                <input type="hidden" id="record-id" />
                <div class="form-grid">
                    <div class="field">
                        <label for="date_income">Fecha</label>
                        <input type="datetime-local" id="date_income" required />
                    </div>
                    <div class="field">
                        <label for="id_account">Cuenta</label>
                        <select id="id_account" required>
                            <option value="">Selecciona una cuenta...</option>
                        </select>
                    </div>
                    <div class="field">
                        <label for="income_ref">Referencia</label>
                        <input type="text" id="income_ref" maxlength="55" placeholder="Ej. Nómina quincena" />
                    </div>
                    <div class="field">
                        <label for="id_category_income">Categoría de ingreso</label>
                        <select id="id_category_income" required>
                            <option value="">Selecciona una categoría...</option>
                        </select>
                    </div>
                    <div class="field">
                        <label for="totalMount_income">Monto Total</label>
                        <input type="number" id="totalMount_income" step="0.01" min="0.01" placeholder="0.00" required />
                    </div>
                </div>
                <div class="form-actions">
                    <button type="submit" class="btn btn-primary" id="btn-guardar">Guardar</button>
                    <button type="button" class="btn btn-secondary" onclick="limpiarFormulario()">Cancelar</button>
                </div>
            </form>
            <div id="mensaje"></div>
        </div>

        <div class="card">
            <div class="search-bar">
                <input
                    type="text"
                    id="buscador"
                    class="search-input"
                    placeholder="Buscar por ID, fecha, cuenta, referencia, categoría o monto..."
                    oninput="filtrarDatos()"
                />
                <button type="button" class="btn btn-secondary" onclick="limpiarBusqueda()">Limpiar</button>
                <div class="search-summary">
                    <span id="search-count"></span>
                    <span id="search-total" class="total-badge">Total: $0.00</span>
                </div>
            </div>
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Fecha</th>
                            <th>Cuenta</th>
                            <th>Referencia</th>
                            <th>Categoría de ingreso</th>
                            <th class="amount">Monto</th>
                            <th>Acciones</th>
                        </tr>
                    </thead>
                    <tbody id="tabla-body"></tbody>
                </table>
            </div>
        </div>

        <script>
            const API_URL = '/income/api';
            let ingresos = [];

            function mostrarMensaje(texto, esError = false) {
                const el = document.getElementById('mensaje');
                el.textContent = texto;
                el.className = esError ? 'error' : '';
            }

            function escapeHtml(texto) {
                return String(texto)
                    .replace(/&/g, '&amp;')
                    .replace(/</g, '&lt;')
                    .replace(/>/g, '&gt;')
                    .replace(/"/g, '&quot;')
                    .replace(/'/g, '&#39;');
            }

            function normalizar(texto) {
                return String(texto || '')
                    .toLowerCase()
                    .normalize('NFD')
                    .replace(/[\u0300-\u036f]/g, '');
            }

            function formatoMoneda(valor) {
                return Number(valor || 0).toLocaleString('en-US', {
                    style: 'currency',
                    currency: 'USD'
                });
            }

            function fechaActualLocal() {
                const now = new Date();
                const pad = n => String(n).padStart(2, '0');
                return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
            }

            async function cargarCatalogos() {
                try {
                    const [resAcc, resCat] = await Promise.all([
                        fetch(`${API_URL}/accounts`),
                        fetch(`${API_URL}/categories`)
                    ]);
                    const accounts = await resAcc.json();
                    const categories = await resCat.json();

                    if (!resAcc.ok) throw new Error(accounts.detail || 'Error al cargar cuentas');
                    if (!resCat.ok) throw new Error(categories.detail || 'Error al cargar categorías de ingreso');

                    const selAcc = document.getElementById('id_account');
                    selAcc.innerHTML = '<option value="">Selecciona una cuenta...</option>';
                    accounts.forEach(acc => {
                        const opt = document.createElement('option');
                        opt.value = acc.id_account;
                        opt.textContent = acc.Account;
                        selAcc.appendChild(opt);
                    });

                    const selCat = document.getElementById('id_category_income');
                    selCat.innerHTML = '<option value="">Selecciona una categoría...</option>';
                    categories.forEach(cat => {
                        const opt = document.createElement('option');
                        opt.value = cat.id_category_income;
                        opt.textContent = cat.description_category_income || '';
                        selCat.appendChild(opt);
                    });
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            function renderizarTabla(lista) {
                const tbody = document.getElementById('tabla-body');
                tbody.innerHTML = '';

                if (ingresos.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="7">No hay registros.</td></tr>';
                    return;
                }

                if (lista.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="7">No se encontraron resultados para la búsqueda.</td></tr>';
                    return;
                }

                lista.forEach(item => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td>${item.id_income}</td>
                        <td>${escapeHtml(item.date_display || '')}</td>
                        <td>${escapeHtml(item.account_name || '')}</td>
                        <td>${escapeHtml(item.income_ref || '')}</td>
                        <td>${escapeHtml(item.description_category_income || '')}</td>
                        <td class="amount">${formatoMoneda(item.totalMount_income)}</td>
                        <td class="actions">
                            <button type="button" class="btn btn-edit" onclick="editarPorId(${item.id_income})">Editar</button>
                            <button type="button" class="btn btn-delete" onclick="eliminar(${item.id_income})">Eliminar</button>
                        </td>
                    `;
                    tbody.appendChild(tr);
                });
            }

            function filtrarDatos() {
                const termino = normalizar(document.getElementById('buscador').value.trim());
                const filtrados = !termino
                    ? ingresos
                    : ingresos.filter(item =>
                        normalizar(item.id_income).includes(termino) ||
                        normalizar(item.date_display).includes(termino) ||
                        normalizar(item.account_name).includes(termino) ||
                        normalizar(item.income_ref).includes(termino) ||
                        normalizar(item.description_category_income).includes(termino) ||
                        normalizar(item.totalMount_income).includes(termino)
                    );

                const total = filtrados.reduce((acc, item) => acc + Number(item.totalMount_income || 0), 0);
                document.getElementById('search-total').textContent = `Total: ${formatoMoneda(total)}`;

                const countEl = document.getElementById('search-count');
                if (termino) {
                    countEl.textContent = `${filtrados.length} de ${ingresos.length} registros`;
                } else {
                    countEl.textContent = `${ingresos.length} registros`;
                }

                renderizarTabla(filtrados);
            }

            function limpiarBusqueda() {
                document.getElementById('buscador').value = '';
                filtrarDatos();
            }

            async function cargarDatos() {
                try {
                    const res = await fetch(API_URL);
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al cargar datos');

                    ingresos = data;
                    filtrarDatos();
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            function editarPorId(id) {
                const item = ingresos.find(i => i.id_income === id);
                if (!item) return;

                document.getElementById('record-id').value = item.id_income;
                document.getElementById('date_income').value = item.date_income || fechaActualLocal();
                document.getElementById('id_account').value = item.id_account;
                document.getElementById('income_ref').value = item.income_ref || '';
                document.getElementById('id_category_income').value = item.id_category_income;
                document.getElementById('totalMount_income').value = Number(item.totalMount_income || 0).toFixed(2);
                document.getElementById('btn-guardar').textContent = 'Actualizar';
                mostrarMensaje('Editando registro ID ' + item.id_income);
                window.scrollTo({ top: 0, behavior: 'smooth' });
            }

            function limpiarFormulario() {
                document.getElementById('record-id').value = '';
                document.getElementById('date_income').value = fechaActualLocal();
                document.getElementById('id_account').value = '';
                document.getElementById('income_ref').value = '';
                document.getElementById('id_category_income').value = '';
                document.getElementById('totalMount_income').value = '';
                document.getElementById('btn-guardar').textContent = 'Guardar';
            }

            document.getElementById('form-income').addEventListener('submit', async (e) => {
                e.preventDefault();
                const id = document.getElementById('record-id').value;
                const payload = {
                    date_income: document.getElementById('date_income').value,
                    id_account: parseInt(document.getElementById('id_account').value, 10),
                    income_ref: document.getElementById('income_ref').value,
                    id_category_income: parseInt(document.getElementById('id_category_income').value, 10),
                    totalMount_income: parseFloat(document.getElementById('totalMount_income').value)
                };

                try {
                    const res = await fetch(id ? `${API_URL}/${id}` : API_URL, {
                        method: id ? 'PUT' : 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    });
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al guardar');

                    mostrarMensaje(data.message);
                    limpiarFormulario();
                    cargarDatos();
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            });

            async function eliminar(id) {
                if (!confirm('¿Seguro que deseas eliminar el ingreso ID ' + id + '?')) return;
                try {
                    const res = await fetch(`${API_URL}/${id}`, { method: 'DELETE' });
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al eliminar');

                    mostrarMensaje(data.message);
                    cargarDatos();
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            (async function init() {
                document.getElementById('date_income').value = fechaActualLocal();
                await cargarCatalogos();
                await cargarDatos();
            })();
        </script>
    </body>
    </html>
    """
