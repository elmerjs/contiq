# enviar_dian.py
import os
import base64
from zeep import Client
from zeep import xsd

WSDL_URL = "https://vpfe-hab.dian.gov.co/WcfDianCustomerServices.svc?wsdl"
TEST_SET_ID = "6603333a-6fc2-4e94-ba03-1f9a7eba5c31"

def enviar_factura(xml_path):
    if not os.path.exists(xml_path):
        return f"Archivo no encontrado: {xml_path}"
    
    with open(xml_path, 'rb') as f:
        contenido = base64.b64encode(f.read()).decode('utf-8')
    
    client = Client(WSDL_URL)
    
    # Crear el header testSetId con el namespace correcto
    test_set_element = xsd.Element(
        '{http://tempuri.org/}testSetId',   # namespace típico de la DIAN
        xsd.String()
    )
    header = test_set_element(TEST_SET_ID)
    client.set_default_soapheaders([header])
    
    response = client.service.SendBillSync(
        fileName=os.path.basename(xml_path),
        contentFile=contenido
    )
    return response

if __name__ == "__main__":
    xml_file = "facturas_xml/Factura_22.xml"
    print(f"Enviando {xml_file}...")
    respuesta = enviar_factura(xml_file)
    print("\n=== RESPUESTA DE LA DIAN ===\n")
    print(respuesta)