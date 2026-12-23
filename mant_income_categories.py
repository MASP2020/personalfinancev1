# ----------------------------------------------------------------
# 1.- Importar módulos o librerías

from connection import get_connection
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from mysql.connector import Error


# ----------------------------------------------------------------
# 2.- Creación de variables

router = APIRouter(prefix="/income-categories", tags=["mant_income_categories"])

TABLE_NAME = "income_categories"
PK_COLUMN = "id_category_income"
DESC_COLUMN = "description_category_income"


class IncomeCategoryIn(BaseModel):
    description_category_income: str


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


@router.get("/api")
def listar_income_categories():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        query = f"SELECT {PK_COLUMN} AS id_category_income, {DESC_COLUMN} FROM {TABLE_NAME} ORDER BY {PK_COLUMN}"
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
def crear_income_category(payload: IncomeCategoryIn):
    descripcion = payload.description_category_income.strip()
    if not descripcion:
        raise HTTPException(status_code=400, detail="La Descripción Categoría de Ingreso es obligatoria.")
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"INSERT INTO {TABLE_NAME} ({DESC_COLUMN}) VALUES (%s)"
        cursor.execute(query, (descripcion[:35],))
        conn.commit()
        return {"id_category_income": cursor.lastrowid, "message": "Registro creado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.put("/api/{record_id}")
def actualizar_income_category(record_id: int, payload: IncomeCategoryIn):
    descripcion = payload.description_category_income.strip()
    if not descripcion:
        raise HTTPException(status_code=400, detail="La Descripción Categoría de Ingreso es obligatoria.")
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"UPDATE {TABLE_NAME} SET {DESC_COLUMN} = %s WHERE {PK_COLUMN} = %s"
        cursor.execute(query, (descripcion[:35], record_id))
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
def eliminar_income_category(record_id: int):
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


# ----------------------------------------------------------------
# 4.- Ejecución / Vista HTML

@router.get("/", response_class=HTMLResponse)
def pantalla_income_categories():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Categorías de Ingresos</title>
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
            .form-row { display: flex; gap: 12px; flex-wrap: wrap; align-items: flex-end; }
            .field { display: flex; flex-direction: column; flex: 1; min-width: 240px; }
            label { font-size: 13px; margin-bottom: 4px; color: #475569; font-weight: bold; }
            input {
                padding: 10px 12px;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                font-size: 14px;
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
                min-width: 220px;
                max-width: 420px;
            }
            .search-count {
                font-size: 13px;
                color: #64748b;
                margin-left: auto;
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
            <h1>Categorías de Ingresos</h1>
            <form id="form-income-category" class="form-row">
                <input type="hidden" id="record-id" />
                <div class="field">
                    <label for="description_category_income">Descripcion Categoría de Ingreso</label>
                    <input type="text" id="description_category_income" maxlength="35" placeholder="Ej. Salario" required />
                </div>
                <button type="submit" class="btn btn-primary" id="btn-guardar">Guardar</button>
                <button type="button" class="btn btn-secondary" onclick="limpiarFormulario()">Cancelar</button>
            </form>
            <div id="mensaje"></div>
        </div>

        <div class="card">
            <div class="search-bar">
                <input
                    type="text"
                    id="buscador"
                    class="search-input"
                    placeholder="Buscar por ID o categoría de ingreso..."
                    oninput="filtrarDatos()"
                />
                <button type="button" class="btn btn-secondary" onclick="limpiarBusqueda()">Limpiar</button>
                <span id="search-count" class="search-count"></span>
            </div>
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Descripcion Categoría de Ingreso</th>
                        <th>Acciones</th>
                    </tr>
                </thead>
                <tbody id="tabla-body"></tbody>
            </table>
        </div>

        <script>
            const API_URL = '/income-categories/api';
            let categorias = [];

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

            function renderizarTabla(lista) {
                const tbody = document.getElementById('tabla-body');
                tbody.innerHTML = '';

                if (categorias.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="3">No hay registros.</td></tr>';
                    return;
                }

                if (lista.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="3">No se encontraron resultados para la búsqueda.</td></tr>';
                    return;
                }

                lista.forEach(item => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td>${item.id_category_income}</td>
                        <td>${escapeHtml(item.description_category_income || '')}</td>
                        <td class="actions">
                            <button type="button" class="btn btn-edit" onclick="editarPorId(${item.id_category_income})">Editar</button>
                            <button type="button" class="btn btn-delete" onclick="eliminar(${item.id_category_income})">Eliminar</button>
                        </td>
                    `;
                    tbody.appendChild(tr);
                });
            }

            function filtrarDatos() {
                const termino = normalizar(document.getElementById('buscador').value.trim());
                const filtrados = !termino
                    ? categorias
                    : categorias.filter(item =>
                        normalizar(item.id_category_income).includes(termino) ||
                        normalizar(item.description_category_income).includes(termino)
                    );

                const countEl = document.getElementById('search-count');
                if (termino) {
                    countEl.textContent = `${filtrados.length} de ${categorias.length} registros`;
                } else {
                    countEl.textContent = `${categorias.length} registros`;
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

                    categorias = data;
                    filtrarDatos();
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            function editarPorId(id) {
                const item = categorias.find(c => c.id_category_income === id);
                if (!item) return;
                document.getElementById('record-id').value = item.id_category_income;
                document.getElementById('description_category_income').value = item.description_category_income || '';
                document.getElementById('btn-guardar').textContent = 'Actualizar';
                mostrarMensaje('Editando registro ID ' + item.id_category_income);
            }

            function limpiarFormulario() {
                document.getElementById('record-id').value = '';
                document.getElementById('description_category_income').value = '';
                document.getElementById('btn-guardar').textContent = 'Guardar';
            }

            document.getElementById('form-income-category').addEventListener('submit', async (e) => {
                e.preventDefault();
                const id = document.getElementById('record-id').value;
                const payload = {
                    description_category_income: document.getElementById('description_category_income').value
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
