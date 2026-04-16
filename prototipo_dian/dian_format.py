from datetime import datetime
from models import DetalleFactura

def generar_json_dian(factura, cliente, db, emisor_config=None):
    """
    Genera el diccionario para la plantilla XML.
    Si emisor_config es None, se toma el prefijo de la factura y datos por defecto.
    """
    # Consultar los detalles de la factura (aunque la plantilla actual no los use)
    detalles = db.query(DetalleFactura).filter(DetalleFactura.factura_id == factura.id).all()
    
    # Fecha y hora: usar la de la factura si existe, si no la actual
    ahora = factura.fecha_emision or datetime.now()
    
    # Determinar datos del emisor
    if emisor_config:
        prefijo = emisor_config.get("prefijo", factura.prefijo)
        razon_social = emisor_config.get("razon_social", "MI EMPRESA SAS")
        nit_emisor = emisor_config.get("nit", "901234567-1")
    else:
        prefijo = factura.prefijo
        razon_social = "MI EMPRESA SAS"   # Podrías obtener de una tabla de configuración
        nit_emisor = "901234567-1"
    
    return {
        "cabecera": {
            "prefijo": prefijo,
            "numero": factura.numero,
            "fecha": ahora.strftime("%Y-%m-%d"),
            "hora": ahora.strftime("%H:%M:%S")
        },
        "emisor": {
            "razon_social": razon_social,
            "nit": nit_emisor
        },
        "adquiriente": {
            "nombre": cliente.nombre,
            "nit": cliente.nit
        },
        "totales": {
            "subtotal": round(factura.subtotal, 2),
            "iva": round(factura.iva, 2),
            "total": round(factura.total, 2)
        },
        "items": [
            {
                "descripcion": d.descripcion,
                "cantidad": d.cantidad,
                "precio_unitario": d.precio_unitario,
                "subtotal": d.subtotal
            } for d in detalles
        ],
        "seguridad": {
            "cufe": factura.cufe  # Agregamos el CUFE al JSON para el XML
        }   # Preparado para futuras versiones con líneas de detalle
    }