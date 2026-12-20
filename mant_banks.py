# ----------------------------------------------------------------
# 1.- Importar módulos o librerías

import re
from typing import Optional

from connection import get_connection
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from mysql.connector import Error


# ----------------------------------------------------------------
# 2.- Creación de variables

router = APIRouter(prefix="/banks", tags=["mant_banks"])

TABLE_NAME = "Banks"
PK_COLUMN = "id_bank"
PHONE_REGEX = re.compile(r"^\d{3}-\d{3}-\d{4}$")


class BankIn(BaseModel):
    BankName: str
    ManagerAccount: Optional[str] = ""
    ManagerPhone: Optional[str] = ""
    ManagerEmail: Optional[str] = ""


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


def validar_payload(payload: BankIn):
    bank_name = payload.BankName.strip()
    manager_account = (payload.ManagerAccount or "").strip()
    manager_phone = (payload.ManagerPhone or "").strip()
    manager_email = (payload.ManagerEmail or "").strip()

    if not bank_name:
        raise HTTPException(status_code=400, detail="El Nombre del Banco es obligatorio.")

    if manager_phone and not PHONE_REGEX.match(manager_phone):
        raise HTTPException(status_code=400, detail="El Teléfono debe tener el formato xxx-xxx-xxxx.")

    return bank_name, manager_account, manager_phone, manager_email


@router.get("/api")
def listar_banks():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        query = f"""
            SELECT {PK_COLUMN} AS id_bank, BankName, ManagerAccount, ManagerPhone, ManagerEmail
            FROM {TABLE_NAME}
            ORDER BY {PK_COLUMN}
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
def crear_bank(payload: BankIn):
    bank_name, manager_account, manager_phone, manager_email = validar_payload(payload)
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            INSERT INTO {TABLE_NAME} (BankName, ManagerAccount, ManagerPhone, ManagerEmail)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query, (bank_name, manager_account, manager_phone, manager_email))
        conn.commit()
        return {"id_bank": cursor.lastrowid, "message": "Registro creado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.put("/api/{record_id}")
def actualizar_bank(record_id: int, payload: BankIn):
    bank_name, manager_account, manager_phone, manager_email = validar_payload(payload)
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            UPDATE {TABLE_NAME}
            SET BankName = %s, ManagerAccount = %s, ManagerPhone = %s, ManagerEmail = %s
            WHERE {PK_COLUMN} = %s
        """
        cursor.execute(query, (bank_name, manager_account, manager_phone, manager_email, record_id))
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
def eliminar_bank(record_id: int):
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
def pantalla_banks():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Bancos</title>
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
            input {
                padding: 10px 12px;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                font-size: 14px;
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
            <h1>Bancos</h1>
            <form id="form-bank">
                <input type="hidden" id="record-id" />
                <div class="form-grid">
                    <div class="field">
                        <label for="BankName">Nombre del Banco</label>
                        <input type="text" id="BankName" placeholder="Ej. Bank of America" required />
                    </div>
                    <div class="field">
                        <label for="ManagerAccount">Gerente Asignado</label>
                        <input type="text" id="ManagerAccount" placeholder="Nombre del gerente" />
                    </div>
                    <div class="field">
                        <label for="ManagerPhone">Teléfono</label>
                        <input
                            type="tel"
                            id="ManagerPhone"
                            placeholder="xxx-xxx-xxxx"
                            maxlength="12"
                            pattern="\\d{3}-\\d{3}-\\d{4}"
                            title="Formato requerido: xxx-xxx-xxxx"
                        />
                    </div>
                    <div class="field">
                        <label for="ManagerEmail">Correo Electrónico</label>
                        <input type="email" id="ManagerEmail" placeholder="correo@banco.com" />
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
                        <th>Nombre del Banco</th>
                        <th>Gerente Asignado</th>
                        <th>Teléfono</th>
                        <th>Correo Electrónico</th>
                        <th>Acciones</th>
                    </tr>
                </thead>
                <tbody id="tabla-body"></tbody>
            </table>
        </div>

        <script>
            const API_URL = '/banks/api';

            function formatearTelefono(valor) {
                const digitos = valor.replace(/\\D/g, '').slice(0, 10);
                if (digitos.length <= 3) return digitos;
                if (digitos.length <= 6) return digitos.slice(0, 3) + '-' + digitos.slice(3);
                return digitos.slice(0, 3) + '-' + digitos.slice(3, 6) + '-' + digitos.slice(6);
            }

            document.getElementById('ManagerPhone').addEventListener('input', (e) => {
                e.target.value = formatearTelefono(e.target.value);
            });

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
                            <td>${item.id_bank}</td>
                            <td>${escapeHtml(item.BankName || '')}</td>
                            <td>${escapeHtml(item.ManagerAccount || '')}</td>
                            <td>${escapeHtml(item.ManagerPhone || '')}</td>
                            <td>${escapeHtml(item.ManagerEmail || '')}</td>
                            <td class="actions">
                                <button type="button" class="btn btn-edit" onclick='editar(${JSON.stringify(item)})'>Editar</button>
                                <button type="button" class="btn btn-delete" onclick="eliminar(${item.id_bank})">Eliminar</button>
                            </td>
                        `;
                        tbody.appendChild(tr);
                    });
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            function editar(item) {
                document.getElementById('record-id').value = item.id_bank;
                document.getElementById('BankName').value = item.BankName || '';
                document.getElementById('ManagerAccount').value = item.ManagerAccount || '';
                document.getElementById('ManagerPhone').value = formatearTelefono(item.ManagerPhone || '');
                document.getElementById('ManagerEmail').value = item.ManagerEmail || '';
                document.getElementById('btn-guardar').textContent = 'Actualizar';
                mostrarMensaje('Editando registro ID ' + item.id_bank);
            }

            function limpiarFormulario() {
                document.getElementById('record-id').value = '';
                document.getElementById('BankName').value = '';
                document.getElementById('ManagerAccount').value = '';
                document.getElementById('ManagerPhone').value = '';
                document.getElementById('ManagerEmail').value = '';
                document.getElementById('btn-guardar').textContent = 'Guardar';
            }

            document.getElementById('form-bank').addEventListener('submit', async (e) => {
                e.preventDefault();
                const id = document.getElementById('record-id').value;
                const payload = {
                    BankName: document.getElementById('BankName').value,
                    ManagerAccount: document.getElementById('ManagerAccount').value,
                    ManagerPhone: document.getElementById('ManagerPhone').value,
                    ManagerEmail: document.getElementById('ManagerEmail').value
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

            cargarDatos();
        </script>
    </body>
    </html>
    """