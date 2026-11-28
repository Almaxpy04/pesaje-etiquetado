def build_diagnostic_tspl() -> str:
    # Usa el tamaño/configuración actuales; no calibra ni guarda parámetros.
    return 'CLS\r\nTEXT 30,30,"3",0,1,1,"TEST IMPRESORA"\r\nPRINT 1\r\n'


def build_tspl(label_data: dict) -> str:
    producto = label_data.get("producto", "")
    cliente = label_data.get("cliente", "")
    maquina = label_data.get("maquina", "")
    ope = label_data.get("ope", "")
    operario = label_data.get("operario", "")
    turno = label_data.get("turno", "")
    fecha = label_data.get("fecha_produccion", "")
    peso = label_data.get("peso", "")

    lines = [
        'SIZE 100 mm, 80 mm',
        'GAP 3 mm, 0 mm',
        'DIRECTION 1',
        'CLS',

        'TEXT 30,30,"3",0,1,1,"SISTEMA DE PESAJE"',
        f'TEXT 30,80,"3",0,1,1,"Producto: {producto}"',
        f'TEXT 30,120,"3",0,1,1,"Cliente: {cliente}"',
        f'TEXT 30,160,"3",0,1,1,"Maquina: {maquina}"',
        f'TEXT 30,200,"3",0,1,1,"OPE: {ope}"',
        f'TEXT 30,240,"3",0,1,1,"Operario: {operario}"',
        f'TEXT 30,280,"3",0,1,1,"Turno: {turno}"',
        f'TEXT 30,320,"3",0,1,1,"Fecha: {fecha}"',
        f'TEXT 30,380,"4",0,2,2,"Peso: {peso}"',

        'PRINT 1',
    ]

    return "\n".join(lines)
