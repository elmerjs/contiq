import os
import base64
import zipfile
import io
from datetime import datetime, timedelta, timezone
from lxml import etree
from signxml import XMLSigner, methods
from cryptography.hazmat.primitives.serialization import pkcs12, Encoding, PrivateFormat, NoEncryption
import requests

# ========== CONFIGURACIÓN ==========
PROXY = {"http": "http://proxy.unicauca.edu.co:3128", "https": "http://proxy.unicauca.edu.co:3128"}
# PROXY = None   # Para pruebas sin proxy

WSDL_URL = "https://vpfe-hab.dian.gov.co/WcfDianCustomerServices.svc"
TEST_SET_ID = "6603333a-6fc2-4e94-ba03-1f9a7eba5c31"
CERT_PATH = "certificados/certificado_contiq.p12"
CERT_PASSWORD = "12345"
XML_PATH = "facturas_xml/Factura_27.xml"

# Datos para el nombre del ZIP (nomenclatura estricta)
NIT_EMISOR = "901234567"      # sin dígito de verificación
CODIGO_PROVEEDOR = "000"      # software propio
TIPO_DOC = "01"               # factura
AA = datetime.now().strftime("%y")
CONSECUTIVO = "00000001"      # incrementar cada envío
ZIP_FILENAME = f"{NIT_EMISOR}{CODIGO_PROVEEDOR}{TIPO_DOC}{AA}{CONSECUTIVO}.zip"

# ========== 1. Crear el ZIP con el XML firmado ==========
def crear_zip_desde_xml(xml_path):
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.write(xml_path, arcname=os.path.basename(xml_path))
    zip_buffer.seek(0)
    return zip_buffer.read()

zip_data = crear_zip_desde_xml(XML_PATH)
contenido_b64 = base64.b64encode(zip_data).decode('utf-8').replace('\n', '')

# ========== 2. Cargar certificado ==========
with open(CERT_PATH, 'rb') as f:
    p12_data = f.read()
private_key, certificate, _ = pkcs12.load_key_and_certificates(p12_data, CERT_PASSWORD.encode())
key_pem = private_key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
cert_pem = certificate.public_bytes(Encoding.PEM).decode()
cert_b64 = base64.b64encode(certificate.public_bytes(Encoding.DER)).decode('utf-8').replace('\n', '')

# ========== 3. Construir sobre SOAP (con WS-Addressing y TTL 1 min) ==========
now = datetime.now(timezone.utc)
created = now.strftime("%Y-%m-%dT%H:%M:%S.000Z")
expires = (now + timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%S.000Z")   # 1 minuto

ns = {
    'soap': 'http://www.w3.org/2003/05/soap-envelope',
    'wcf': 'http://wcf.dian.colombia',
    'wsu': 'http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd',
    'wsse': 'http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd',
    'wsa': 'http://www.w3.org/2005/08/addressing',
    'ds': 'http://www.w3.org/2000/09/xmldsig#'
}

root = etree.Element('{%s}Envelope' % ns['soap'], nsmap=ns)
header = etree.SubElement(root, '{%s}Header' % ns['soap'])

# WS-Addressing (obligatorio)
to_elem = etree.SubElement(header, '{%s}To' % ns['wsa'])
to_elem.text = WSDL_URL
action_elem = etree.SubElement(header, '{%s}Action' % ns['wsa'])
action_elem.text = 'http://wcf.dian.colombia/IWcfDianCustomerServices/SendBillSync'

# WS-Security
security = etree.SubElement(header, '{%s}Security' % ns['wsse'],
                            attrib={'{%s}mustUnderstand' % ns['soap']: 'true'})

# Timestamp (TTL 1 min)
timestamp = etree.SubElement(security, '{%s}Timestamp' % ns['wsu'],
                             attrib={'{%s}Id' % ns['wsu']: 'TS-1'})
created_elem = etree.SubElement(timestamp, '{%s}Created' % ns['wsu'])
created_elem.text = created
expires_elem = etree.SubElement(timestamp, '{%s}Expires' % ns['wsu'])
expires_elem.text = expires

# BinarySecurityToken
bst = etree.SubElement(security, '{%s}BinarySecurityToken' % ns['wsse'],
                       attrib={'{%s}Id' % ns['wsu']: 'CertId',
                               'ValueType': 'http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-x509-token-profile-1.0#X509v3',
                               'EncodingType': 'http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-soap-message-security-1.0#Base64Binary'})
bst.text = cert_b64

# Body
body = etree.SubElement(root, '{%s}Body' % ns['soap'])
body.set('{%s}Id' % ns['wsu'], 'BodyId')
send_bill = etree.SubElement(body, '{%s}SendBillSync' % ns['wcf'])
file_name_elem = etree.SubElement(send_bill, '{%s}fileName' % ns['wcf'])
file_name_elem.text = ZIP_FILENAME
content_file_elem = etree.SubElement(send_bill, '{%s}contentFile' % ns['wcf'])
content_file_elem.text = contenido_b64
test_set_elem = etree.SubElement(send_bill, '{%s}testSetId' % ns['wcf'])
test_set_elem.text = TEST_SET_ID

# ========== 4. Firmar el sobre (con corrección de KeyInfo) ==========
signer = XMLSigner(method=methods.enveloped,
                   c14n_algorithm='http://www.w3.org/2001/10/xml-exc-c14n#',
                   signature_algorithm='rsa-sha256',
                   digest_algorithm='sha256')
signed_root = signer.sign(root, key=key_pem, cert=cert_pem,
                          reference_uri=['#BodyId', '#TS-1'])

# Corregir KeyInfo (referencia al BST)
key_info = signed_root.find('.//ds:KeyInfo', namespaces={'ds': 'http://www.w3.org/2000/09/xmldsig#'})
if key_info is not None:
    key_info.clear()
    wsse_ns = 'http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd'
    sec_token_ref = etree.SubElement(key_info, '{%s}SecurityTokenReference' % wsse_ns)
    reference = etree.SubElement(sec_token_ref, '{%s}Reference' % wsse_ns)
    reference.set('URI', '#CertId')
    reference.set('ValueType', 'http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-x509-token-profile-1.0#X509v3')

soap_xml = etree.tostring(signed_root, pretty_print=True, xml_declaration=True, encoding='utf-8').decode('utf-8')
with open("soap_firmado_correcto.xml", "w", encoding="utf-8") as f:
    f.write(soap_xml)
print("📄 Sobre SOAP firmado guardado en soap_firmado_correcto.xml")

# ========== 5. Enviar petición ==========
headers = {
    'Content-Type': 'application/soap+xml; charset=utf-8; action="http://wcf.dian.colombia/IWcfDianCustomerServices/SendBillSync"'
}

print("Enviando petición a la DIAN...")
try:
    if PROXY:
        response = requests.post(WSDL_URL, data=soap_xml.encode('utf-8'),
                                 headers=headers, timeout=120, verify=False,
                                 proxies=PROXY)
    else:
        response = requests.post(WSDL_URL, data=soap_xml.encode('utf-8'),
                                 headers=headers, timeout=120, verify=False)
    print(f"HTTP Status: {response.status_code}")
    print("Respuesta (primeros 2000 caracteres):")
    print(response.text[:2000])
except requests.exceptions.Timeout:
    print("❌ Timeout: el servidor no respondió en 120 segundos. Revisa la red y el proxy.")
except Exception as e:
    print(f"❌ Error: {e}")