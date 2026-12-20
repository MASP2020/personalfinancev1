# ----------------------------------------------------------------
# 1.- Importar módulos o librerías

from connection import get_connection
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from mysql.connector import Error


# ----------------------------------------------------------------
# 2.- Creación de variables

router = APIRouter(prefix="/accounts", tags=["mant_accounts"])

TABLE_NAME = "accounts"
PK_COLUMN = "id_account"

BANKS_TABLE = "Banks"              # Si en MySQL está en minúsculas, cambia a "banks"
TYPE_ACCOUNTS_TABLE = "type_accounts"
CURRENCIES = ["USD$", "RD$", "EUR"]


class AccountIn(BaseModel):
    Account: str
    Currency: str
    id_bank: int
    id_type_account: int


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


def validar_payload(payload: AccountIn):
    account_num = payload.Account.strip()
    currency = payload.Currency.strip().upper()

    if not account_num:
        raise HTTPException(status_code=400, detail="El Número de Cuenta es obligatorio.")
    if currency not in CURRENCIES:
        raise HTTPException(status_code=400, detail="Debes seleccionar una Moneda válida (USD$, RD$ o EUR).")
    if payload.id_bank <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar un Banco válido.")
    if payload.id_type_account <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar un Tipo de cuenta válido.")

    return account_num, currency, payload.id_bank, payload.id_type_account


@router.get("/api/options")
def listar_opciones():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(f"SELECT id_bank, BankName FROM {BANKS_TABLE} ORDER BY BankName")
        banks = cursor.fetchall()

        cursor.execute(
            f"SELECT id_type_Account, DescripTypeAccount FROM {TYPE_ACCOUNTS_TABLE} ORDER BY DescripTypeAccount"
        )
        type_accounts = cursor.fetchall()

        return {"banks": banks, "type_accounts": type_accounts}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.get("/api")
def listar_accounts():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        query = f"""
            SELECT
                a.{PK_COLUMN} AS id_account,
                a.Account,
                a.Currency,
                a.id_bank,
                b.BankName,
                a.id_type_account,
                t.DescripTypeAccount
            FROM {TABLE_NAME} a
            LEFT JOIN {BANKS_TABLE} b ON a.id_bank = b.id_bank
            LEFT JOIN {TYPE_ACCOUNTS_TABLE} t ON a.id_type_account = t.id_type_Account
            ORDER BY a.{PK_COLUMN}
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


@router.post("/api")
def crear_account(payload: AccountIn):
    account_num, currency, id_bank, id_type_account = validar_payload(payload)
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            INSERT INTO {TABLE_NAME} (Account, Currency, id_bank, id_type_account)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query, (account_num, currency, id_bank, id_type_account))
        conn.commit()
        return {"id_account": cursor.lastrowid, "message": "Registro creado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.put("/api/{record_id}")
def actualizar_account(record_id: int, payload: AccountIn):
    account_num, currency, id_bank, id_type_account = validar_payload(payload)
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            UPDATE {TABLE_NAME}
            SET Account = %s, Currency = %s, id_bank = %s, id_type_account = %s
            WHERE {PK_COLUMN} = %s
        """
        cursor.execute(query, (account_num, currency, id_bank, id_type_account, record_id))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Registro no encontrado.")
        return {"message": "Registro actualizado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.delete("/api/{record_id}")
def eliminar_account(record_id: int):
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
        return {"message": "Registro eliminado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.get("/", response_class=HTMLResponse)
def pantalla_accounts():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Cuentas de Bancos</title>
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
                grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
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
            .form-actions { display: flex; gap: 8px; margin-top: 14px; }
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
            table { width: 100%; border-collapse: collapse; margin-top: 8px; }
            th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 14px; }
            th { background: #f8fafc; color: #334155; }
            .actions { display: flex; gap: 6px; }
            #mensaje { margin-top: 10px; font-size: 13px; color: #0f766e; min-height: 18px; }
            .error { color: #b91c1c !important; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Cuentas de Bancos</h1>
            <form id="form-account">
                <input type="hidden" id="record-id" />
                <div class="form-grid">
                    <div class="field">
                        <label for="Account">Número de Cuenta</label>
                        <input type="text" id="Account" placeholder="Ej. 000123456789" required />
                    </div>
                    <div class="field">
                        <label for="Currency">Moneda</label>
                        <select id="Currency" required>
                            <option value="">-- Seleccionar Moneda --</option>
                            <option value="USD$">USD$</option>
                            <option value="RD$">RD$</option>
                            <option value="EUR">EUR</option>
                        </select>
                    </div>
                    <div class="field">
                        <label for="id_bank">Banco</label>
                        <select id="id_bank" required>
                            <option value="">-- Seleccionar Banco --</option>
                        </select>
                    </div>
                    <div class="field">
                        <label for="id_type_account">Tipo de cuenta</label>
                        <select id="id_type_account" required>
                            <option value="">-- Seleccionar Tipo de cuenta --</option>
                        </select>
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
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Número de Cuenta</th>
                        <th>Moneda</th>
                        <th>Banco</th>
                        <th>Tipo de cuenta</th>
                        <th>Acciones</th>
                    </tr>
                </thead>
                <tbody id="tabla-body"></tbody>
            </table>
        </div>

        <script>
            const API_URL = '/accounts/api';
            const OPTIONS_URL = '/accounts/api/options';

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

            async function cargarOpciones() {
                try {
                    const res = await fetch(OPTIONS_URL);
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al cargar listas');

                    const selectBank = document.getElementById('id_bank');
                    selectBank.innerHTML = '<option value="">-- Seleccionar Banco --</option>';
                    data.banks.forEach(b => {
                        const opt = document.createElement('option');
                        opt.value = b.id_bank;
                        opt.textContent = b.BankName;
                        selectBank.appendChild(opt);
                    });

                    const selectType = document.getElementById('id_type_account');
                    selectType.innerHTML = '<option value="">-- Seleccionar Tipo de cuenta --</option>';
                    data.type_accounts.forEach(t => {
                        const opt = document.createElement('option');
                        opt.value = t.id_type_Account;
                        opt.textContent = t.DescripTypeAccount;
                        selectType.appendChild(opt);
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

                    const tbody = document.getElementById('tabla-body');
                    tbody.innerHTML = '';

                    if (data.length === 0) {
                        tbody.innerHTML = '<tr><td colspan="6">No hay registros.</td></tr>';
                        return;
                    }

                    data.forEach(item => {
                        const tr = document.createElement('tr');
                        tr.innerHTML = `
                            <td>${item.id_account}</td>
                            <td>${escapeHtml(item.Account || '')}</td>
                            <td>${escapeHtml(item.Currency || '')}</td>
                            <td>${escapeHtml(item.BankName || item.id_bank || '')}</td>
                            <td>${escapeHtml(item.DescripTypeAccount || item.id_type_account || '')}</td>
                            <td class="actions">
                                <button type="button" class="btn btn-edit" onclick='editar(${JSON.stringify(item)})'>Editar</button>
                                <button type="button" class="btn btn-delete" onclick="eliminar(${item.id_account})">Eliminar</button>
                            </td>
                        `;
                        tbody.appendChild(tr);
                    });
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            function editar(item) {
                document.getElementById('record-id').value = item.id_account;
                document.getElementById('Account').value = item.Account || '';
                document.getElementById('Currency').value = item.Currency || '';
                document.getElementById('id_bank').value = item.id_bank ?? '';
                document.getElementById('id_type_account').value = item.id_type_account ?? '';
                document.getElementById('btn-guardar').textContent = 'Actualizar';
                mostrarMensaje('Editando registro ID ' + item.id_account);
            }

            function limpiarFormulario() {
                document.getElementById('record-id').value = '';
                document.getElementById('Account').value = '';
                document.getElementById('Currency').value = '';
                document.getElementById('id_bank').value = '';
                document.getElementById('id_type_account').value = '';
                document.getElementById('btn-guardar').textContent = 'Guardar';
            }

            document.getElementById('form-account').addEventListener('submit', async (e) => {
                e.preventDefault();
                const id = document.getElementById('record-id').value;
                const payload = {
                    Account: document.getElementById('Account').value,
                    Currency: document.getElementById('Currency').value,
                    id_bank: parseInt(document.getElementById('id_bank').value, 10),
                    id_type_account: parseInt(document.getElementById('id_type_account').value, 10)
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
                if (!confirm('¿Seguro que deseas eliminar el registro ID ' + id + '?')) return;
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
                await cargarOpciones();
                await cargarDatos();
            })();
        </script>
    </body>
    </html>
    """
