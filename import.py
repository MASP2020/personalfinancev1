# ----------------------------------------------------------------
# 1.- Importar módulos o librerías

from datetime import date, datetime
from io import BytesIO

from connection import get_connection
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from mysql.connector import Error
from openpyxl import load_workbook


# ----------------------------------------------------------------
# 2.- Creación de variables

router = APIRouter(prefix="/import", tags=["import_transactions"])

TABLE_NAME = "transactions"
ACCOUNTS_TABLE = "accounts"
CATEGORIES_TABLE = "categories"
SHOPS_TABLE = "shops"

REQUIRED_COLUMNS = [
    "date_transaction",
    "id_account",
    "id_category",
    "id_shop",
    "subtotal",
    "tax",
    "tip",
    "totalmount",
]


# ----------------------------------------------------------------
# 3.- Definición de funciones / endpoints

def get_finance_connection():
    conn = get_connection()
    if conn is None:
        raise HTTPException(status_code=500, detail="No se pudo conectar a la base de datos.")
    cursor = conn.cursor()
    cursor.execute("USE finance")
    cursor.close()
    return conn


def convertir_fecha(valor):
    if valor is None or str(valor).strip() == "":
        return None
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d")
    if isinstance(valor, date):
        return valor.strftime("%Y-%m-%d")
    texto = str(valor).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(texto[:10], fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def convertir_monto(valor) -> float:
    if valor is None or str(valor).strip() == "":
        return 0.0
    if isinstance(valor, (int, float)):
        return round(float(valor), 2)
    limpio = str(valor).strip().replace("$", "").replace(",", "")
    return round(float(limpio), 2)


def resolver_id(valor, valid_ids: set, lookup_by_text: dict):
    if valor is None or str(valor).strip() == "":
        return None
    texto = str(valor).strip()
    try:
        num = int(float(texto))
        if num in valid_ids:
            return num
    except ValueError:
        pass
    return lookup_by_text.get(texto.lower())


@router.post("/api/upload")
async def importar_excel(file: UploadFile = File(...)):
    nombre = (file.filename or "").lower()
    if not nombre.endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="Solo se permiten archivos de Excel en formato .xlsx.",
        )

    contenido = await file.read()
    try:
        wb = load_workbook(filename=BytesIO(contenido), data_only=True)
        ws = wb.active
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"No se pudo leer el archivo Excel: {e}")

    filas = list(ws.iter_rows(values_only=True))
    if len(filas) < 2:
        raise HTTPException(status_code=400, detail="El archivo no contiene datos para importar.")

    encabezados = [str(h or "").strip().lower() for h in filas[0]]
    indices = {}
    for col in REQUIRED_COLUMNS:
        if col not in encabezados:
            raise HTTPException(
                status_code=400,
                detail=f"Falta la columna obligatoria en el Excel: {col}",
            )
        indices[col] = encabezados.index(col)

    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)

        # Mapas de referencia desde accounts, categories y shops
        cursor.execute(f"SELECT id_account, Account FROM {ACCOUNTS_TABLE}")
        accounts_rows = cursor.fetchall()
        valid_accounts = {r["id_account"] for r in accounts_rows}
        accounts_by_text = {
            str(r["Account"]).strip().lower(): r["id_account"]
            for r in accounts_rows
            if r.get("Account") is not None
        }

        cursor.execute(f"SELECT id_category, description_category FROM {CATEGORIES_TABLE}")
        categories_rows = cursor.fetchall()
        valid_categories = {r["id_category"] for r in categories_rows}
        categories_by_text = {
            str(r["description_category"]).strip().lower(): r["id_category"]
            for r in categories_rows
            if r.get("description_category") is not None
        }

        cursor.execute(f"SELECT id_shop, description_shops FROM {SHOPS_TABLE}")
        shops_rows = cursor.fetchall()
        valid_shops = {r["id_shop"] for r in shops_rows}
        shops_by_text = {
            str(r["description_shops"]).strip().lower(): r["id_shop"]
            for r in shops_rows
            if r.get("description_shops") is not None
        }

        cursor.close()
        cursor = conn.cursor()

        insert_sql = f"""
            INSERT INTO {TABLE_NAME}
                (date_transaction, id_account, id_category, id_shop, Subtotal, Tax, Tip, TotalMount)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        registros = []
        errores = []

        for num_fila, fila in enumerate(filas[1:], start=2):
            if fila is None or all(c is None or str(c).strip() == "" for c in fila):
                continue

            fecha_sql = convertir_fecha(fila[indices["date_transaction"]])
            if not fecha_sql:
                errores.append(f"Fila {num_fila}: fecha inválida.")
                continue

            id_account = resolver_id(fila[indices["id_account"]], valid_accounts, accounts_by_text)
            if id_account is None:
                errores.append(f"Fila {num_fila}: id_account no existe en la tabla accounts.")
                continue

            id_category = resolver_id(fila[indices["id_category"]], valid_categories, categories_by_text)
            if id_category is None:
                errores.append(f"Fila {num_fila}: id_category no existe en la tabla categories.")
                continue

            id_shop = resolver_id(fila[indices["id_shop"]], valid_shops, shops_by_text)
            if id_shop is None:
                errores.append(f"Fila {num_fila}: id_shop no existe en la tabla shops.")
                continue

            try:
                subtotal = convertir_monto(fila[indices["subtotal"]])
                tax = convertir_monto(fila[indices["tax"]])
                tip = convertir_monto(fila[indices["tip"]])
                raw_total = fila[indices["totalmount"]]
                totalmount = (
                    convertir_monto(raw_total)
                    if raw_total is not None and str(raw_total).strip() != ""
                    else round(subtotal + tax + tip, 2)
                )
            except ValueError:
                errores.append(f"Fila {num_fila}: monto numérico inválido.")
                continue

            registros.append((fecha_sql, id_account, id_category, id_shop, subtotal, tax, tip, totalmount))

        if not registros:
            raise HTTPException(
                status_code=400,
                detail="No se importó ningún registro. " + " | ".join(errores[:5]),
            )

        cursor.executemany(insert_sql, registros)
        conn.commit()

        return {
            "message": "Carga Importada satisfactoriamente!!!",
            "imported_count": len(registros),
            "error_count": len(errores),
            "errors": errores[:10],
        }
    except Error as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.get("/", response_class=HTMLResponse)
def pantalla_import():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Importar Transacciones</title>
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
            h1 { margin: 0 0 10px; font-size: 22px; }
            p { color: #475569; font-size: 14px; line-height: 1.5; margin-bottom: 16px; }
            .cols {
                background: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 12px 14px;
                font-size: 13px;
                color: #334155;
                margin-bottom: 18px;
            }
            .upload-row {
                display: flex;
                gap: 12px;
                flex-wrap: wrap;
                align-items: center;
            }
            input[type="file"] {
                flex: 1;
                min-width: 240px;
                padding: 10px;
                border: 1px dashed #94a3b8;
                border-radius: 8px;
                background: #f8fafc;
            }
            .btn {
                padding: 11px 18px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-size: 14px;
                font-weight: bold;
            }
            .btn-primary { background: #2563eb; color: #ffffff; }
            .btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
            .alert {
                margin-top: 16px;
                padding: 12px 14px;
                border-radius: 8px;
                font-size: 14px;
                display: none;
            }
            .alert.success {
                display: block;
                background: #dcfce7;
                color: #166534;
                border: 1px solid #86efac;
                font-weight: bold;
            }
            .alert.error {
                display: block;
                background: #fee2e2;
                color: #991b1b;
                border: 1px solid #fca5a5;
            }
            .errors-list {
                margin-top: 10px;
                font-size: 13px;
                color: #991b1b;
                padding-left: 18px;
            }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Operaciones: Importar Transacciones</h1>
            <p>Selecciona un archivo de MS Excel (<strong>.xlsx</strong>) para cargar transacciones en la tabla <strong>transactions</strong>.</p>
            <div class="cols">
                <strong>Columnas requeridas en la primera fila:</strong><br />
                date_transaction, id_account, id_category, id_shop, subtotal, tax, tip, totalmount
            </div>
            <form id="form-import" class="upload-row">
                <input type="file" id="excel-file" accept=".xlsx" required />
                <button type="submit" class="btn btn-primary" id="btn-importar">Importar Excel</button>
            </form>
            <div id="resultado" class="alert"></div>
            <ul id="errores-lista" class="errors-list"></ul>
        </div>

        <script>
            document.getElementById('form-import').addEventListener('submit', async (e) => {
                e.preventDefault();
                const input = document.getElementById('excel-file');
                const btn = document.getElementById('btn-importar');
                const resBox = document.getElementById('resultado');
                const errList = document.getElementById('errores-lista');

                resBox.className = 'alert';
                resBox.textContent = '';
                errList.innerHTML = '';

                if (!input.files.length) return;

                const formData = new FormData();
                formData.append('file', input.files[0]);

                btn.disabled = true;
                btn.textContent = 'Importando...';

                try {
                    const res = await fetch('/import/api/upload', {
                        method: 'POST',
                        body: formData
                    });
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al importar archivo.');

                    resBox.className = 'alert success';
                    resBox.textContent = `${data.message} (${data.imported_count} registros insertados, ${data.error_count} omitidos).`;

                    if (data.errors && data.errors.length > 0) {
                        data.errors.forEach(msg => {
                            const li = document.createElement('li');
                            li.textContent = msg;
                            errList.appendChild(li);
                        });
                    }
                    input.value = '';
                } catch (err) {
                    resBox.className = 'alert error';
                    resBox.textContent = err.message;
                } finally {
                    btn.disabled = false;
                    btn.textContent = 'Importar Excel';
                }
            });
        </script>
    </body>
    </html>
    """
