# firma.py
from lxml import etree
from signxml import XMLSigner, methods
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption
from cryptography.hazmat.backends import default_backend

def cargar_certificado_p12(ruta_archivo, contrasena):
    """
    Carga el certificado .p12 usando la API moderna de 'cryptography' y devuelve (cert_pem, key_pem).
    """
    with open(ruta_archivo, 'rb') as f:
        p12_data = f.read()

    # Usar la nueva API pkcs12.load_key_and_certificates
    # Esta función retorna (private_key, certificate, [certificados_adicionales])
    private_key, certificate, _ = pkcs12.load_key_and_certificates(
        p12_data, contrasena.encode('utf-8'), backend=default_backend()
    )

    # Convertir los objetos a texto en formato PEM para usarlos con signxml
    cert_pem = certificate.public_bytes(Encoding.PEM).decode('utf-8')
    key_pem = private_key.private_bytes(
        Encoding.PEM,
        PrivateFormat.PKCS8,
        NoEncryption()
    ).decode('utf-8')

    return cert_pem, key_pem

def firmar_xml(xml_string, ruta_certificado, contrasena_certificado):
    """Firma un XML (en string) y devuelve el XML firmado como string."""
    cert_pem, key_pem = cargar_certificado_p12(ruta_certificado, contrasena_certificado)
    root = etree.fromstring(xml_string.encode('utf-8'))
    signer = XMLSigner(method=methods.enveloped, c14n_algorithm='http://www.w3.org/TR/2001/REC-xml-c14n-20010315')
    signed_root = signer.sign(root, key=key_pem, cert=cert_pem)
    return etree.tostring(signed_root, pretty_print=True, xml_declaration=True, encoding='utf-8').decode('utf-8')