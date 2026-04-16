from jinja2 import Environment, FileSystemLoader
import os

# Importar la función de firma (si está disponible)
try:
    from firma import firmar_xml
    FIRMA_DISPONIBLE = True
except ImportError:
    FIRMA_DISPONIBLE = False
    print("Advertencia: No se pudo importar 'firma'. La firma digital no estará disponible.")

def renderizar_xml(datos, cert_path=None, cert_password=None):
    print("=== INICIO renderizar_xml ===")
    print(f"cert_path: {cert_path}")
    print(f"cert_password: {'*' * len(cert_password) if cert_password else None}")
    
    env = Environment(loader=FileSystemLoader('templates'))
    template = env.get_template('factura_plantilla.xml')
    xml_sin_firmar = template.render(datos)
    
    if cert_path and cert_password:
        print("🔐 Se proporcionaron credenciales. Intentando firmar...")
        if FIRMA_DISPONIBLE:
            try:
                xml_final = firmar_xml(xml_sin_firmar, cert_path, cert_password)
                print("✅ XML firmado correctamente")
            except Exception as e:
                print(f"❌ Error al firmar: {e}")
                import traceback
                traceback.print_exc()
                raise
        else:
            print("❌ FIRMA_DISPONIBLE es False")
            raise ImportError("La librería de firma no está disponible.")
    else:
        print("⚠️ No se proporcionaron credenciales. XML sin firmar.")
        xml_final = xml_sin_firmar
    
    os.makedirs("facturas_xml", exist_ok=True)
    numero = datos['cabecera']['numero']
    nombre_archivo = os.path.join("facturas_xml", f"Factura_{numero}.xml")
    
    with open(nombre_archivo, "w", encoding="utf-8") as f:
        f.write(xml_final)
    
    print(f"Archivo guardado: {nombre_archivo}")
    print("=== FIN renderizar_xml ===")
    return nombre_archivo