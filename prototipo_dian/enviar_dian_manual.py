import os
import base64
import requests

WSDL_URL = "https://vpfe-hab.dian.gov.co/WcfDianCustomerServices.svc"
TEST_SET_ID = "6603333a-6fc2-4e94-ba03-1f9a7eba5c31"

def enviar_factura(xml_path):
    with open(xml_path, 'rb') as f:
        xml_bytes = f.read()
    contenido = base64.b64encode(xml_bytes).decode('utf-8').replace('\n', '')
    nombre = os.path.basename(xml_path)
    soap_envelope = f'''<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
    <soap:Header>
        <testSetId xmlns="http://tempuri.org/">{TEST_SET_ID}</testSetId>
    </soap:Header>
    <soap:Body>
        <SendBillSync xmlns="http://tempuri.org/">
            <fileName>{nombre}</fileName>
            <contentFile>{contenido}</contentFile>
        </SendBillSync>
    </soap:Body>
</soap:Envelope>'''
    headers = {'Content-Type': 'text/xml; charset=utf-8', 'SOAPAction': 'http://tempuri.org/IServices/SendBillSync'}
    response = requests.post(WSDL_URL, data=soap_envelope.encode('utf-8'), headers=headers, timeout=60, verify=False)
    print(f"Status: {response.status_code}")
    print(response.text[:2000])

if __name__ == "__main__":
    enviar_factura("facturas_xml/Factura_27.xml")