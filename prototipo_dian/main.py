from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from fastapi.staticfiles import StaticFiles

import models
from database import SessionLocal
import dian_format
import generator
CERTIFICADO_PATH = "certificados/certificado_contiq.p12"
CERTIFICADO_PASSWORD = "12345"
app = FastAPI(title="ContiQ API - Facturación Electrónica")

# Dependencia de base de datos
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Función auxiliar para generar número de factura secuencial
def generar_numero_factura(db: Session) -> int:
    last = db.query(models.Factura).order_by(models.Factura.numero.desc()).first()
    return (last.numero + 1) if last else 1

@app.get("/")
def inicio():
    return {"mensaje": "Bienvenido a ContiQ - Servidor Activo"}

# --- CLIENTES ---
@app.post("/clientes/")
def crear_cliente(nombre: str, nit: str, email: str, db: Session = Depends(get_db)):
    existe = db.query(models.Cliente).filter(models.Cliente.nit == nit).first()
    if existe:
        raise HTTPException(status_code=400, detail="El NIT ya está registrado")
    nuevo = models.Cliente(nombre=nombre, nit=nit, email=email)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return {"mensaje": "Cliente creado con éxito", "id": nuevo.id}

@app.get("/clientes/")
def listar_clientes(db: Session = Depends(get_db)):
    return db.query(models.Cliente).all()

# --- FACTURACIÓN COMPLETA ---
@app.post("/facturar_completo/")
def crear_factura_completa(
    nit_cliente: str,
    items: List[dict],
    db: Session = Depends(get_db)
):
    try:
        # Configuración del emisor
        EMISOR_CONFIG = {
            "razon_social": "TU EMPRESA SAS",
            "nit": "901234567",
            "prefijo": "SETP"
        }

        # Validar que cada item tenga los campos necesarios
        for idx, item in enumerate(items):
            if not all(k in item for k in ("descripcion", "cantidad", "precio_unitario")):
                raise HTTPException(
                    status_code=400, 
                    detail=f"Item {idx} falta campo: debe tener 'descripcion', 'cantidad', 'precio_unitario'"
                )

        cliente = db.query(models.Cliente).filter(models.Cliente.nit == nit_cliente).first()
        if not cliente:
            raise HTTPException(status_code=404, detail="Cliente no encontrado")

        numero = generar_numero_factura(db)

        factura = models.Factura(
            prefijo=EMISOR_CONFIG["prefijo"],
            numero=numero,
            subtotal=0,
            iva=0,
            total=0,
            cliente_id=cliente.id
        )
        db.add(factura)
        db.flush()

        subtotal_total = 0.0
        for item in items:
            cantidad = item["cantidad"]
            precio = item["precio_unitario"]
            subtotal_item = cantidad * precio
            iva_item = subtotal_item * 0.19
            detalle = models.DetalleFactura(
                factura_id=factura.id,
                descripcion=item["descripcion"],
                cantidad=cantidad,
                precio_unitario=precio,
                iva_valor=iva_item,
                subtotal=subtotal_item
            )
            db.add(detalle)
            subtotal_total += subtotal_item

        iva_total = subtotal_total * 0.19
        total_factura = subtotal_total + iva_total
        factura.subtotal = subtotal_total
        factura.iva = iva_total
        factura.total = total_factura
        # Calculamos el CUFE real
        cufe_real = calcular_cufe(factura, cliente)
        factura.cufe = cufe_real
        factura.estado_dian = "Firmada"
        db.commit()
        db.refresh(factura)

        datos = dian_format.generar_json_dian(factura, cliente, db, EMISOR_CONFIG)
        archivo_xml = generator.renderizar_xml(
            datos,
            cert_path=CERTIFICADO_PATH,
            cert_password=CERTIFICADO_PASSWORD
        )

        return {
            "mensaje": "Factura creada exitosamente",
            "factura_id": factura.id,
            "factura_numero": f"{factura.prefijo}{factura.numero}",
            "xml_generado": archivo_xml
        }
    except Exception as e:
        # Esto imprimirá el error real en la consola del servidor
        print(f"ERROR en /facturar_completo/: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")

# --- ENDPOINTS EXISTENTES CORREGIDOS ---
@app.get("/preparar-dian/{factura_id}")
def preparar_datos_dian(factura_id: int, db: Session = Depends(get_db)):
    factura = db.query(models.Factura).filter(models.Factura.id == factura_id).first()
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    cliente = db.query(models.Cliente).filter(models.Cliente.id == factura.cliente_id).first()
    # emisor_config=None hará que use el prefijo guardado en la factura
    datos = dian_format.generar_json_dian(factura, cliente, db, emisor_config=None)
    return {"status": "Listo para convertir a XML", "datos_estructurados": datos}

@app.get("/generar-xml/{factura_id}")
def crear_archivo_xml(factura_id: int, db: Session = Depends(get_db)):
    factura = db.query(models.Factura).filter(models.Factura.id == factura_id).first()
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    cliente = db.query(models.Cliente).filter(models.Cliente.id == factura.cliente_id).first()
    datos = dian_format.generar_json_dian(factura, cliente, db, emisor_config=None)
    archivo = generator.renderizar_xml(
        datos,
        cert_path=CERTIFICADO_PATH,
        cert_password=CERTIFICADO_PASSWORD
    )
    return {"mensaje": f"Archivo {archivo} generado con éxito"}

# Servir interfaz web
app.mount("/gui", StaticFiles(directory="static", html=True), name="static")

import hashlib

def calcular_cufe(factura, cliente, clave_tecnica="fc8eac422eba16e22ffd8c6f94b3f40a6e38162c"):
    """
    Genera el CUFE según el estándar DIAN:
    NumFac + FecFac + HorFac + ValFac + CodImp1 + ValImp1 + ValTot + NitEmisor + NumAdquiriente + ClaveTecnica + TipoAmbiente
    """
    # Formateamos los valores según el estándar (sin decimales para el hash en algunos casos o con formato fijo)
    num_fac = f"{factura.prefijo}{factura.numero}"
    fec_fac = factura.fecha_emision.strftime("%Y%m%d")
    hor_fac = factura.fecha_emision.strftime("%H%M%S")
    val_fac = "{:.2f}".format(factura.subtotal)
    val_imp = "{:.2f}".format(factura.iva)
    val_tot = "{:.2f}".format(factura.total)
    nit_emisor = "901234567" # Tu NIT sin dígito de verificación
    nit_adq = cliente.nit
    ambiente = "2" # 1 para Producción, 2 para Pruebas

    # Cadena técnica
    cadena_cufe = f"{num_fac}{fec_fac}{hor_fac}{val_fac}01{val_imp}000.00000.00{val_tot}{nit_emisor}{nit_adq}{clave_tecnica}{ambiente}"
    
    # Aplicar SHA-384
    return hashlib.sha384(cadena_cufe.encode()).hexdigest()