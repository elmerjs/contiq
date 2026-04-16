import os
from firma import firmar_xml

cert_path = "certificados/certificado_contiq.p12"
password = "12345"

print(f"Verificando certificado en: {os.path.abspath(cert_path)}")
if not os.path.exists(cert_path):
    print("❌ Certificado NO encontrado")
else:
    print("✅ Certificado encontrado")
    xml_test = "<root><data>prueba</data></root>"
    try:
        firmado = firmar_xml(xml_test, cert_path, password)
        if b'<ds:Signature' in firmado.encode():
            print("✅ Firma exitosa - el certificado funciona")
        else:
            print("❌ La firma no se encontró en el XML resultante")
    except Exception as e:
        print(f"❌ Error al firmar: {e}")