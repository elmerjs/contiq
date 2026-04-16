from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Cliente(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), nullable=False)
    nit = Column(String(20), unique=True, index=True) # El NIT es clave
    email = Column(String(100))
    direccion = Column(String(200))

class Factura(Base):
    __tablename__ = "facturas"
    id = Column(Integer, primary_key=True, index=True)
    prefijo = Column(String(5), default="SETT") # Prefijo de pruebas DIAN
    numero = Column(Integer, unique=True)
    fecha_emision = Column(DateTime, default=datetime.now)
    
    # Datos Contables
    subtotal = Column(Float)
    iva = Column(Float) # 19%
    total = Column(Float)
    pagada = Column(Boolean, default=False) # Para tu sistema contable
    
    # Datos DIAN
    cufe = Column(String(100), nullable=True) # Se llena al firmar
    estado_dian = Column(String(50), default="Borrador") # Borrador, Firmada, Aceptada
    
    cliente_id = Column(Integer, ForeignKey("clientes.id"))

class DetalleFactura(Base):
    __tablename__ = "detalles_factura"

    id = Column(Integer, primary_key=True, index=True)
    factura_id = Column(Integer, ForeignKey("facturas.id"))
    descripcion = Column(String)
    cantidad = Column(Integer)
    precio_unitario = Column(Float)
    iva_valor = Column(Float) # IVA calculado para esta línea
    subtotal = Column(Float)  # cantidad * precio