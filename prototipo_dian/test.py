
import hashlib

# Datos de la factura SETP19
num_fac = "SETP19"
fec_fac = "20260415"
hor_fac = "102414"
val_fac = "9000.00"
val_imp = "1710.00"
val_tot = "10710.00"
nit_emisor = "901234567"
nit_adq = "76320287"
clave_tecnica = "fc8e5162344795432a766c7278213845"
ambiente = "2"

# Cadena según tu función (incluye "01" y "000.00000.00")
cadena = f"{num_fac}{fec_fac}{hor_fac}{val_fac}01{val_imp}000.00000.00{val_tot}{nit_emisor}{nit_adq}{clave_tecnica}{ambiente}"
print("Cadena generada:")
print(cadena)

cufe_calculado = hashlib.sha384(cadena.encode()).hexdigest()
print("\nCUFE calculado:")
print(cufe_calculado)

cufe_xml = "1b0ff89009d37b02107a6063c1a82c205ed40a567801b3b0ea078d1c9eeaa9761c3832dec8fccd502bad71f54eef7c88"
print("\nCUFE del XML:")
print(cufe_xml)

if cufe_calculado == cufe_xml:
    print("\n✅ ¡Coinciden! Tu función es correcta.")
else:
    print("\n❌ No coinciden. Revisa los datos o el formato de la cadena.")