def build_tspl(label_data: dict) -> str:
    cliente = label_data.get("cliente", "")
    op_nro = label_data.get("op_nro", "")
    codigo = label_data.get("codigo", "")
    producto = label_data.get("producto", "")
    maquina = label_data.get("maquina", "")
    turno = label_data.get("turno", "")
    operario = label_data.get("operario", "")
    nro_paquete = label_data.get("nro_paquete_bobina", "")
    peso = label_data.get("peso_kg", "")

    lines = [
        'SIZE 100 mm, 80 mm',
        'GAP 3 mm, 0 mm',
        'DIRECTION 1',
        'CLS',

        f'TEXT 30,30,"3",0,1,1,"Cliente: {cliente}"',
        f'TEXT 30,70,"3",0,1,1,"OP Nro: {op_nro}"',
        f'TEXT 30,110,"3",0,1,1,"Codigo: {codigo}"',
        f'TEXT 30,150,"3",0,1,1,"Producto: {producto}"',
        f'TEXT 30,190,"3",0,1,1,"Maquina: {maquina}"',
        f'TEXT 30,230,"3",0,1,1,"Turno: {turno}"',
        f'TEXT 30,270,"3",0,1,1,"Operario: {operario}"',
        f'TEXT 30,310,"3",0,1,1,"Nro Paq/Bob: {nro_paquete}"',

        f'TEXT 30,370,"4",0,2,2,"Peso: {peso} kg"',

        'PRINT 1',
    ]

    return "\n".join(lines)