# ----------------------------------------------------------------
# 1.- Importar módulos o librerías

from datetime import date, datetime
from typing import Optional

from connection import get_connection
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from mysql.connector import Error


# ----------------------------------------------------------------
# 2.- Creación de variables

router = APIRouter(prefix="/transactions", tags=["mant_transactions"])

TABLE_NAME = "transactions"
PK_COLUMN = "Id_transaction"
ACCOUNTS_TABLE = "accounts"
SHOPS_TABLE = "shops"
CATEGORIES_TABLE = "categories"


class TransactionIn(BaseModel):
    date_transaction: str
    id_account: int
    Transaction_ref: Optional[str] = ""
    id_category: int
    id_shop: int
    Subtotal: float = 0.0
    Tax: float = 0.0
    Tip: float = 0.0
    TotalMount: Optional[float] = None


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
        raise HTTPException(status_code=400, detail="La Fecha Transacción es obligatoria.")
    for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(texto, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise HTTPException(status_code=400, detail="La fecha debe tener formato mm/dd/yyyy.")


def validar_payload(payload: TransactionIn):
    fecha_sql = normalizar_fecha(payload.date_transaction)
    referencia = (payload.Transaction_ref or "").strip()

    if payload.id_account <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar una cuenta válida.")
    if payload.id_category <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar una categoría válida.")
    if payload.id_shop <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar un comercio válido.")

    subtotal = round(float(payload.Subtotal or 0), 2)
    tax = round(float(payload.Tax or 0), 2)
    tip = round(float(payload.Tip or 0), 2)
    total = (
        round(float(payload.TotalMount), 2)
        if payload.TotalMount is not None
        else round(subtotal + tax + tip, 2)
    )

    return fecha_sql, payload.id_account, referencia, payload.id_category, payload.id_shop, subtotal, tax, tip, total


def serializar_fila(row: dict) -> dict:
    fecha = row.get("date_transaction")
    if isinstance(fecha, (datetime, date)):
        row["date_transaction_iso"] = fecha.strftime("%Y-%m-%d")
        row["date_transaction_fmt"] = fecha.strftime("%m/%d/%Y")
    elif fecha:
        texto = str(fecha)[:10]
        try:
            dt = datetime.strptime(texto, "%Y-%m-%d")
            row["date_transaction_iso"] = dt.strftime("%Y-%m-%d")
            row["date_transaction_fmt"] = dt.strftime("%m/%d/%Y")
        except ValueError:
            row["date_transaction_iso"] = texto
            row["date_transaction_fmt"] = texto
    else:
        row["date_transaction_iso"] = ""
        row["date_transaction_fmt"] = ""

    for col in ("Subtotal", "Tax", "Tip", "TotalMount"):
        row[col] = round(float(row.get(col) or 0), 2)

    return row


@router.get("/api/options")
def listar_opciones():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(f"SELECT id_account, Account FROM {ACCOUNTS_TABLE} ORDER BY Account")
        accounts = cursor.fetchall()

        cursor.execute(
            f"SELECT id_category, description_category FROM {CATEGORIES_TABLE} ORDER BY description_category"
        )
        categories = cursor.fetchall()

        cursor.execute(f"SELECT id_shop, description_shops FROM {SHOPS_TABLE} ORDER BY description_shops")
        shops = cursor.fetchall()

        return {"accounts": accounts, "categories": categories, "shops": shops}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.get("/api")
def listar_transactions():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        query = f"""
            SELECT
                tr.{PK_COLUMN} AS Id_transaction,
                tr.date_transaction,
                tr.id_account,
                a.Account,
                tr.Transaction_ref,
                tr.id_category,
                c.description_category,
                tr.id_shop,
                s.description_shops,
                tr.Subtotal,
                tr.Tax,
                tr.Tip,
                tr.TotalMount
            FROM {TABLE_NAME} tr
            LEFT JOIN {ACCOUNTS_TABLE} a ON tr.id_account = a.id_account
            LEFT JOIN {CATEGORIES_TABLE} c ON tr.id_category = c.id_category
            LEFT JOIN {SHOPS_TABLE} s ON tr.id_shop = s.id_shop
            ORDER BY tr.date_transaction DESC, tr.{PK_COLUMN} DESC
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        return [serializar_fila(dict(r)) for r in rows]
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.post("/api")
def crear_transaction(payload: TransactionIn):
    fecha_sql, id_account, referencia, id_category, id_shop, subtotal, tax, tip, total = validar_payload(payload)
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            INSERT INTO {TABLE_NAME}
                (date_transaction, id_account, Transaction_ref, id_category, id_shop, Subtotal, Tax, Tip, TotalMount)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (fecha_sql, id_account, referencia, id_category, id_shop, subtotal, tax, tip, total))
        conn.commit()
        return {"Id_transaction": cursor.lastrowid, "message": "Transacción creada correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.put("/api/{record_id}")
def actualizar_transaction(record_id: int, payload: TransactionIn):
    fecha_sql, id_account, referencia, id_category, id_shop, subtotal, tax, tip, total = validar_payload(payload)
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            UPDATE {TABLE_NAME}
            SET date_transaction = %s,
                id_account = %s,
                Transaction_ref = %s,
                id_category = %s,
                id_shop = %s,
                Subtotal = %s,
                Tax = %s,
                Tip = %s,
                TotalMount = %s
            WHERE {PK_COLUMN} = %s
        """
        cursor.execute(
            query,
            (fecha_sql, id_account, referencia, id_category, id_shop, subtotal, tax, tip, total, record_id),
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Transacción no encontrada.")
        return {"message": "Transacción actualizada correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.delete("/api/{record_id}")
def eliminar_transaction(record_id: int):
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"DELETE FROM {TABLE_NAME} WHERE {PK_COLUMN} = %s"
        cursor.execute(query, (record_id,))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Transacción no encontrada.")
        return {"message": "Transacción eliminada correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.get("/", response_class=HTMLResponse)
def pantalla_transactions():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Agregar transacciones</title>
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
                grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
                gap: 12px;
                align-items: end;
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
            .num-input { text-align: right; }
            .form-actions { display: flex; gap: 8px; margin-top: 14px; }
            .search-bar { display: flex; gap: 8px; align-items: center; margin-bottom: 14px; }
            .search-bar input { flex: 1; }
            .btn {
                padding: 10px 16px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-size: 14px;
                font-weight: bold;
            }
            .btn:disabled { opacity: 0.45; cursor: not-allowed; }
            .btn-primary { background: #2563eb; color: #ffffff; }
            .btn-secondary { background: #e2e8f0; color: #1e293b; }
            .btn-edit { background: #f59e0b; color: #ffffff; padding: 6px 10px; font-size: 12px; }
            .btn-delete { background: #ef4444; color: #ffffff; padding: 6px 10px; font-size: 12px; }
            .table-wrap { width: 100%; overflow-x: auto; }
            table { width: 100%; border-collapse: collapse; margin-top: 8px; min-width: 980px; }
            th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 13px; }
            th { background: #f8fafc; color: #334155; }
            .text-right { text-align: right; white-space: nowrap; }
            .actions { display: flex; gap: 6px; }
            .pagination {
                display: flex;
                align-items: center;
                justify-content: space-between;
                flex-wrap: wrap;
                gap: 10px;
                margin-top: 16px;
                padding-top: 12px;
                border-top: 1px solid #e2e8f0;
                font-size: 13px;
                color: #475569;
            }
            .pagination-controls { display: flex; align-items: center; gap: 8px; }
            .pagination select { padding: 6px 8px; font-size: 13px; }
            .btn-page { padding: 6px 12px; font-size: 13px; }
            #mensaje { margin-top: 10px; font-size: 13px; color: #0f766e; min-height: 18px; }
            .error { color: #b91c1c !important; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Operaciones: Agregar transacciones</h1>
            <form id="form-transaction">
                <input type="hidden" id="record-id" />
                <div class="form-grid">
                    <div class="field">
                        <label for="date_transaction">Fecha Transacción</label>
                        <input type="date" id="date_transaction" required />
                    </div>
                    <div class="field">
                        <label for="id_account">ID Cuenta</label>
                        <select id="id_account" required>
                            <option value="">-- Seleccionar Cuenta --</option>
                        </select>
                    </div>
                    <div class="field">
                        <label for="Transaction_ref"># Referencia</label>
                        <input type="text" id="Transaction_ref" placeholder="Ej. REF-001" />
                    </div>
                    <div class="field">
                        <label for="id_category">Categoría</label>
                        <select id="id_category" required>
                            <option value="">-- Seleccionar Categoría --</option>
                        </select>
                    </div>
                    <div class="field">
                        <label for="id_shop">Nombre Comercio</label>
                        <select id="id_shop" required>
                            <option value="">-- Seleccionar Comercio --</option>
                        </select>
                    </div>
                    <div class="field">
                        <label for="Subtotal">Subtotal</label>
                        <input type="number" step="0.01" id="Subtotal" class="num-input" value="0.00" required />
                    </div>
                    <div class="field">
                        <label for="Tax">Impuestos</label>
                        <input type="number" step="0.01" id="Tax" class="num-input" value="0.00" required />
                    </div>
                    <div class="field">
                        <label for="Tip">Propina</label>
                        <input type="number" step="0.01" id="Tip" class="num-input" value="0.00" required />
                    </div>
                    <div class="field">
                        <label for="TotalMount">Monto Total</label>
                        <input type="number" step="0.01" id="TotalMount" class="num-input" value="0.00" required />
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
                    id="search-input"
                    placeholder="Buscar por ID, fecha (mm/dd/yyyy), cuenta, referencia, categoría o comercio..."
                    oninput="filtrarDatos()"
                />
                <button type="button" class="btn btn-secondary" onclick="limpiarBusqueda()">Limpiar</button>
            </div>

            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Fecha Transacción</th>
                            <th>ID Cuenta</th>
                            <th># Referencia</th>
                            <th>Categoría</th>
                            <th>Nombre Comercio</th>
                            <th class="text-right">Subtotal</th>
                            <th class="text-right">Impuestos</th>
                            <th class="text-right">Propina</th>
                            <th class="text-right">Monto Total</th>
                            <th>Acciones</th>
                        </tr>
                    </thead>
                    <tbody id="tabla-body"></tbody>
                </table>
            </div>

            <div class="pagination">
                <div class="pagination-controls">
                    <label for="page-size">Mostrar:</label>
                    <select id="page-size" onchange="cambiarTamanoPagina()">
                        <option value="10" selected>10</option>
                        <option value="20">20</option>
                        <option value="50">50</option>
                    </select>
                    <span>por página</span>
                </div>
                <div class="pagination-controls">
                    <button type="button" class="btn btn-secondary btn-page" id="btn-prev" onclick="cambiarPagina(-1)">Anterior</button>
                    <span id="page-info">Página 1 de 1 (0 registros)</span>
                    <button type="button" class="btn btn-secondary btn-page" id="btn-next" onclick="cambiarPagina(1)">Siguiente</button>
                </div>
            </div>
        </div>

        <script>
            const API_URL = '/transactions/api';
            const OPTIONS_URL = '/transactions/api/options';
            const currencyFmt = new Intl.NumberFormat('en-US', {
                style: 'currency',
                currency: 'USD',
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });

            let todosLosDatos = [];
            let datosFiltrados = [];
            let paginaActual = 1;
            let tamanoPagina = 10;

            function formatearMoneda(valor) {
                return currencyFmt.format(Number(valor || 0));
            }

            function recalcularTotal() {
                const sub = parseFloat(document.getElementById('Subtotal').value) || 0;
                const tax = parseFloat(document.getElementById('Tax').value) || 0;
                const tip = parseFloat(document.getElementById('Tip').value) || 0;
                document.getElementById('TotalMount').value = (sub + tax + tip).toFixed(2);
            }

            ['Subtotal', 'Tax', 'Tip'].forEach(id => {
                document.getElementById(id).addEventListener('input', recalcularTotal);
            });

            function normalizar(texto) {
                return String(texto || '')
                    .toLowerCase()
                    .normalize('NFD')
                    .replace(/[\u0300-\u036f]/g, '');
            }

            function escapeHtml(texto) {
                return String(texto)
                    .replace(/&/g, '&amp;')
                    .replace(/</g, '&lt;')
                    .replace(/>/g, '&gt;')
                    .replace(/"/g, '&quot;')
                    .replace(/'/g, '&#39;');
            }

            function mostrarMensaje(texto, esError = false) {
                const el = document.getElementById('mensaje');
                el.textContent = texto;
                el.className = esError ? 'error' : '';
            }

            function fechaHoyISO() {
                const hoy = new Date();
                const y = hoy.getFullYear();
                const m = String(hoy.getMonth() + 1).padStart(2, '0');
                const d = String(hoy.getDate()).padStart(2, '0');
                return `${y}-${m}-${d}`;
            }

            async function cargarOpciones() {
                try {
                    const res = await fetch(OPTIONS_URL);
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al cargar listas');

                    const selectAccount = document.getElementById('id_account');
                    selectAccount.innerHTML = '<option value="">-- Seleccionar Cuenta --</option>';
                    data.accounts.forEach(a => {
                        const opt = document.createElement('option');
                        opt.value = a.id_account;
                        opt.textContent = a.Account;
                        selectAccount.appendChild(opt);
                    });

                    const selectCategory = document.getElementById('id_category');
                    selectCategory.innerHTML = '<option value="">-- Seleccionar Categoría --</option>';
                    data.categories.forEach(c => {
                        const opt = document.createElement('option');
                        opt.value = c.id_category;
                        opt.textContent = c.description_category;
                        selectCategory.appendChild(opt);
                    });

                    const selectShop = document.getElementById('id_shop');
                    selectShop.innerHTML = '<option value="">-- Seleccionar Comercio --</option>';
                    data.shops.forEach(s => {
                        const opt = document.createElement('option');
                        opt.value = s.id_shop;
                        opt.textContent = s.description_shops;
                        selectShop.appendChild(opt);
                    });
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            async function cargarDatos() {
                try {
                    const res = await fetch(API_URL);
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al cargar datos');

                    todosLosDatos = data;
                    aplicarFiltro(false);
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            function aplicarFiltro(resetPagina = true) {
                const termino = normalizar(document.getElementById('search-input').value.trim());
                if (!termino) {
                    datosFiltrados = [...todosLosDatos];
                } else {
                    datosFiltrados = todosLosDatos.filter(item => {
                        const texto = normalizar(
                            `${item.Id_transaction} ${item.date_transaction_fmt || ''} ${item.Account || ''} ${item.Transaction_ref || ''} ${item.description_category || ''} ${item.description_shops || ''}`
                        );
                        return texto.includes(termino);
                    });
                }

                if (resetPagina) {
                    paginaActual = 1;
                } else {
                    const totalPaginas = Math.max(1, Math.ceil(datosFiltrados.length / tamanoPagina));
                    if (paginaActual > totalPaginas) paginaActual = totalPaginas;
                }
                renderizarTabla();
            }

            function filtrarDatos() {
                aplicarFiltro(true);
            }

            function limpiarBusqueda() {
                document.getElementById('search-input').value = '';
                aplicarFiltro(true);
            }

            function renderizarTabla() {
                const tbody = document.getElementById('tabla-body');
                tbody.innerHTML = '';

                const total = datosFiltrados.length;
                const totalPaginas = Math.max(1, Math.ceil(total / tamanoPagina));
                const inicio = (paginaActual - 1) * tamanoPagina;
                const paginaDatos = datosFiltrados.slice(inicio, inicio + tamanoPagina);

                if (paginaDatos.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="11">No hay transacciones registradas.</td></tr>';
                } else {
                    paginaDatos.forEach(item => {
                        const tr = document.createElement('tr');
                        tr.innerHTML = `
                            <td>${item.Id_transaction}</td>
                            <td>${escapeHtml(item.date_transaction_fmt || '')}</td>
                            <td>${escapeHtml(item.Account || item.id_account || '')}</td>
                            <td>${escapeHtml(item.Transaction_ref || '')}</td>
                            <td>${escapeHtml(item.description_category || item.id_category || '')}</td>
                            <td>${escapeHtml(item.description_shops || item.id_shop || '')}</td>
                            <td class="text-right">${formatearMoneda(item.Subtotal)}</td>
                            <td class="text-right">${formatearMoneda(item.Tax)}</td>
                            <td class="text-right">${formatearMoneda(item.Tip)}</td>
                            <td class="text-right"><strong>${formatearMoneda(item.TotalMount)}</strong></td>
                            <td class="actions">
                                <button type="button" class="btn btn-edit" onclick='editar(${JSON.stringify(item)})'>Editar</button>
                                <button type="button" class="btn btn-delete" onclick="eliminar(${item.Id_transaction})">Eliminar</button>
                            </td>
                        `;
                        tbody.appendChild(tr);
                    });
                }

                document.getElementById('page-info').textContent =
                    `Página ${paginaActual} de ${totalPaginas} (${total} registros)`;
                document.getElementById('btn-prev').disabled = paginaActual <= 1;
                document.getElementById('btn-next').disabled = paginaActual >= totalPaginas;
            }

            function cambiarPagina(delta) {
                const totalPaginas = Math.max(1, Math.ceil(datosFiltrados.length / tamanoPagina));
                const nueva = paginaActual + delta;
                if (nueva >= 1 && nueva <= totalPaginas) {
                    paginaActual = nueva;
                    renderizarTabla();
                }
            }

            function cambiarTamanoPagina() {
                tamanoPagina = parseInt(document.getElementById('page-size').value, 10);
                paginaActual = 1;
                renderizarTabla();
            }

            function editar(item) {
                document.getElementById('record-id').value = item.Id_transaction;
                document.getElementById('date_transaction').value = item.date_transaction_iso || '';
                document.getElementById('id_account').value = item.id_account ?? '';
                document.getElementById('Transaction_ref').value = item.Transaction_ref || '';
                document.getElementById('id_category').value = item.id_category ?? '';
                document.getElementById('id_shop').value = item.id_shop ?? '';
                document.getElementById('Subtotal').value = Number(item.Subtotal || 0).toFixed(2);
                document.getElementById('Tax').value = Number(item.Tax || 0).toFixed(2);
                document.getElementById('Tip').value = Number(item.Tip || 0).toFixed(2);
                document.getElementById('TotalMount').value = Number(item.TotalMount || 0).toFixed(2);
                document.getElementById('btn-guardar').textContent = 'Actualizar';
                mostrarMensaje('Editando transacción ID ' + item.Id_transaction);
            }

            function limpiarFormulario() {
                document.getElementById('record-id').value = '';
                document.getElementById('date_transaction').value = fechaHoyISO();
                document.getElementById('id_account').value = '';
                document.getElementById('Transaction_ref').value = '';
                document.getElementById('id_category').value = '';
                document.getElementById('id_shop').value = '';
                document.getElementById('Subtotal').value = '0.00';
                document.getElementById('Tax').value = '0.00';
                document.getElementById('Tip').value = '0.00';
                document.getElementById('TotalMount').value = '0.00';
                document.getElementById('btn-guardar').textContent = 'Guardar';
            }

            document.getElementById('form-transaction').addEventListener('submit', async (e) => {
                e.preventDefault();
                const id = document.getElementById('record-id').value;
                const payload = {
                    date_transaction: document.getElementById('date_transaction').value,
                    id_account: parseInt(document.getElementById('id_account').value, 10),
                    Transaction_ref: document.getElementById('Transaction_ref').value,
                    id_category: parseInt(document.getElementById('id_category').value, 10),
                    id_shop: parseInt(document.getElementById('id_shop').value, 10),
                    Subtotal: parseFloat(document.getElementById('Subtotal').value) || 0,
                    Tax: parseFloat(document.getElementById('Tax').value) || 0,
                    Tip: parseFloat(document.getElementById('Tip').value) || 0,
                    TotalMount: parseFloat(document.getElementById('TotalMount').value) || 0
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
                if (!confirm('¿Seguro que deseas eliminar la transacción ID ' + id + '?')) return;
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

            (async function iniciar() {
                document.getElementById('date_transaction').value = fechaHoyISO();
                await cargarOpciones();
                await cargarDatos();
            })();
        </script>
    </body>
    </html>
    """
