# -*- coding: utf-8 -*-
"""
Datos de entrenamientos - FutbolTrain (versión Python/Kivy)
Basado en el método Train Effective:
Calentamiento -> Tecnica -> Tactica -> Fisico -> Enfriamiento
"""

POSITIONS = [
    {
        "key": "portero",
        "name": "Portero",
        "short": "POR",
        "description": "Atajadas, salidas, juego con los pies y explosividad.",
        "color": "#1e3a8a",
        "emoji": "🧤",
        "exercise_count": 13,
    },
    {
        "key": "defensa",
        "name": "Defensa",
        "short": "DEF",
        "description": "Cortes, entradas, cabeceo, cobertura y marca.",
        "color": "#0f766e",
        "emoji": "🛡️",
        "exercise_count": 14,
    },
    {
        "key": "centrocampista",
        "name": "Centrocampista",
        "short": "MED",
        "description": "Control orientado, pases, resistencia y transiciones.",
        "color": "#7c2d12",
        "emoji": "🔄",
        "exercise_count": 13,
    },
    {
        "key": "delantero",
        "name": "Delantero",
        "short": "DEL",
        "description": "Definicion, remates, desmarques y presion alta.",
        "color": "#be123c",
        "emoji": "🎯",
        "exercise_count": 14,
    },
]

POSITION_BY_KEY = {p["key"]: p for p in POSITIONS}

CATEGORY_COLORS = {
    "calentamiento": "#f59e0b",
    "tecnica": "#3b82f6",
    "tactica": "#1e3a8a",
    "fisico": "#f59e0b",
    "enfriamiento": "#10b981",
}

BLOCK_ICONS = {
    "Calentamiento": "🌡️",
    "Tecnica": "⚽",
    "Tactica": "🧩",
    "Fisico": "⚡",
    "Enfriamiento": "🍃",
}


def ex(id_, category, name, description, series, reps, rest):
    return {
        "id": id_,
        "category": category,
        "name": name,
        "description": description,
        "series": series,
        "reps": reps,
        "rest": rest,
    }


TRAININGS_BY_POSITION = {
    "portero": [
        {"block": "Calentamiento", "exercises": [
            ex("p-cal-1", "calentamiento", "Movilidad articular de cadera y tobillos", "Gira caderas y tobillos en ambos sentidos para activar las articulaciones.", 2, "10 rep. por lado", "45s"),
            ex("p-cal-2", "calentamiento", "Carreras cortas de activacion", "Sprints suaves de 10-15 metros, vuelta al trote.", 4, "15 metros", "60s"),
            ex("p-cal-3", "calentamiento", "Saltos suaves con ambos pies", "Salto vertical ligero para activar piernas y core.", 2, "15 repeticiones", "45s"),
        ]},
        {"block": "Tecnica", "exercises": [
            ex("p-tec-1", "tecnica", "Atajada a pierna cambiada", "Colocate en posicion y ataja disparos simulados a pierna izquierda y derecha.", 3, "8 por lado", "60s"),
            ex("p-tec-2", "tecnica", "Atajada alta (atrapar o punetear)", "Salta y atrapa o punetea balones lanzados al area.", 3, "6 repeticiones", "75s"),
            ex("p-tec-3", "tecnica", "Saque de mano preciso", "Lanza el balon con la mano hacia el companero mas cercano con precision.", 3, "10 saques", "45s"),
            ex("p-tec-4", "tecnica", "Salidas en falso y recorte", "Simula salida para recortar al delantero y recuperar posicion.", 3, "6 repeticiones", "60s"),
        ]},
        {"block": "Tactica", "exercises": [
            ex("p-tac-1", "tactica", "Posicionamiento en el area", "Mantente entre el balon y la porteria, cubre angulos de tiro.", 1, "10 minutos", "-"),
            ex("p-tac-2", "tactica", "Juego con los pies (saque desde atras)", "Recibe pases de la defensa y distribuye con pie izquierdo y derecho.", 3, "8 pases por pie", "45s"),
        ]},
        {"block": "Fisico", "exercises": [
            ex("p-fis-1", "fisico", "Explosividad vertical", "Salto con rodillas al pecho para ganar altura en atajadas.", 3, "10 repeticiones", "90s"),
            ex("p-fis-2", "fisico", "Reacciones con pelota de tenis", "Atrapa pelotas de tenis lanzadas al azar para reflejos rapidos.", 3, "12 repeticiones", "60s"),
        ]},
        {"block": "Enfriamiento", "exercises": [
            ex("p-enf-1", "enfriamiento", "Estiramientos de gemelos y soleo", "Apoya manos en la pared y estira la parte posterior de la pierna.", 2, "30s por pierna", "-"),
            ex("p-enf-2", "enfriamiento", "Respiracion profunda y relajacion", "Sientate, cierra los ojos y respira profundo para bajar pulsaciones.", 1, "2 minutos", "-"),
        ]},
    ],
    "defensa": [
        {"block": "Calentamiento", "exercises": [
            ex("d-cal-1", "calentamiento", "Trote ligero y movimientos laterales", "Avanza y retrocede en zigzag para activar cadera y rodillas.", 2, "2 minutos", "-"),
            ex("d-cal-2", "calentamiento", "Estiramientos dinamicos de piernas", "Balanceos de pierna adelante-atras y lado a lado.", 2, "10 por pierna", "45s"),
            ex("d-cal-3", "calentamiento", "Rondos de activacion", "Pase y movimiento en espacio reducido con companeros.", 1, "5 minutos", "-"),
        ]},
        {"block": "Tecnica", "exercises": [
            ex("d-tec-1", "tecnica", "Corte de balon y despeje", "Posicion corporal correcta para cortar y despejar lejos del area.", 3, "8 repeticiones", "60s"),
            ex("d-tec-2", "tecnica", "Entrada limpia sin falta", "Practica el timing de la entrada para quitar el balon sin falta.", 3, "6 por lado", "60s"),
            ex("d-tec-3", "tecnica", "Cabeceo de despeje", "Salta y remata de cabeza para sacar el balon del area.", 3, "8 repeticiones", "75s"),
            ex("d-tec-4", "tecnica", "Pase largo de cambio de orientacion", "Lanza pases precisos de 30-40 metros para cambiar el juego.", 3, "6 por lado", "60s"),
        ]},
        {"block": "Tactica", "exercises": [
            ex("d-tac-1", "tactica", "Cobertura y apoyo al companero", "Cuando un defensa va al corte, el otro cubre el espacio dejado.", 1, "10 minutos", "-"),
            ex("d-tac-2", "tactica", "Linea de fuera de juego", "Sube la linea defensiva en coordinacion para dejar en fuera de juego.", 1, "8 minutos", "-"),
            ex("d-tac-3", "tactica", "Marcaje 1 contra 1", "Manten distancia y posicion corporal frente al atacante.", 3, "3 min por repeticion", "90s"),
        ]},
        {"block": "Fisico", "exercises": [
            ex("d-fis-1", "fisico", "Aceleraciones de 10 metros", "Sprint explosivo desde parado, enfocado en los primeros pasos.", 6, "10 metros", "90s"),
            ex("d-fis-2", "fisico", "Cambios de direccion (T-drill)", "Corre en forma de T para agilidad y cambios de ritmo.", 4, "1 recorrido", "90s"),
        ]},
        {"block": "Enfriamiento", "exercises": [
            ex("d-enf-1", "enfriamiento", "Estiramientos de isquiotibiales", "Sientate y alcanza los dedos de los pies con la pierna estirada.", 2, "30s por pierna", "-"),
            ex("d-enf-2", "enfriamiento", "Estiramientos de aductores", "Abre las piernas y inclina el tronco hacia cada lado.", 2, "30s por lado", "-"),
        ]},
    ],
    "centrocampista": [
        {"block": "Calentamiento", "exercises": [
            ex("m-cal-1", "calentamiento", "Rondos (4 contra 1)", "Manten la posesion en espacio reducido para activar toque y vision.", 1, "8 minutos", "-"),
            ex("m-cal-2", "calentamiento", "Movilidad de cadera y tobillos", "Circulos y desplazamientos para preparar la articulacion.", 2, "1 minuto", "-"),
            ex("m-cal-3", "calentamiento", "Skipping y trote coordinado", "Levanta las rodillas mientras avanzas para activar el core.", 2, "30 segundos", "45s"),
        ]},
        {"block": "Tecnica", "exercises": [
            ex("m-tec-1", "tecnica", "Control orientado y pase", "Recibe orientando el cuerpo y pasa al companero en dos toques.", 3, "10 repeticiones", "60s"),
            ex("m-tec-2", "tecnica", "Pase en corto y pared (give & go)", "Pase rapido y recibo de devolucion en movimiento.", 3, "12 repeticiones", "45s"),
            ex("m-tec-3", "tecnica", "Pase largo a banda", "Dirige el juego con pases precisos de 30-40 metros.", 3, "6 por lado", "60s"),
            ex("m-tec-4", "tecnica", "Disparo desde fuera del area", "Remate con efecto y potencia desde fuera del area grande.", 3, "8 repeticiones", "75s"),
        ]},
        {"block": "Tactica", "exercises": [
            ex("m-tac-1", "tactica", "Posicionamiento entre lineas", "Ubicate entre defensa y mediocampo rival para recibir y girar.", 1, "10 minutos", "-"),
            ex("m-tac-2", "tactica", "Transicion ataque-defensa", "Perdida del balon y presion inmediata para recuperar.", 3, "4 minutos", "90s"),
        ]},
        {"block": "Fisico", "exercises": [
            ex("m-fis-1", "fisico", "Resistencia continua (footing)", "Carrera ligera continua para mantener el ritmo 90 minutos.", 1, "20 minutos", "-"),
            ex("m-fis-2", "fisico", "Intervalos HIIT (30s/30s)", "30 segundos sprint y 30 segundos trote ligero.", 8, "30 segundos", "30s"),
        ]},
        {"block": "Enfriamiento", "exercises": [
            ex("m-enf-1", "enfriamiento", "Estiramientos de gemelos y soleo", "Apoya manos en pared y estira la parte posterior de la pierna.", 2, "30s por pierna", "-"),
            ex("m-enf-2", "enfriamiento", "Respiracion profunda y relajacion", "Sientate y respira profundo para bajar la frecuencia cardiaca.", 1, "2 minutos", "-"),
        ]},
    ],
    "delantero": [
        {"block": "Calentamiento", "exercises": [
            ex("dl-cal-1", "calentamiento", "Activacion de gemelos y tobillos", "Saltitos ligeros y movilidad articular.", 2, "1 minuto", "-"),
            ex("dl-cal-2", "calentamiento", "Skipping A y C", "Levanta rodillas y talones mientras avanzas.", 2, "20 metros", "45s"),
            ex("dl-cal-3", "calentamiento", "Aceleraciones progresivas", "Aumenta la velocidad gradualmente en 20 metros.", 4, "20 metros", "60s"),
        ]},
        {"block": "Tecnica", "exercises": [
            ex("dl-tec-1", "tecnica", "Control y disparo de primera", "Recibe y remata al arco en un solo movimiento fluido.", 3, "8 repeticiones", "60s"),
            ex("dl-tec-2", "tecnica", "Remate de cabeza", "Salta y remata centros al area con direccion a porteria.", 3, "6 repeticiones", "75s"),
            ex("dl-tec-3", "tecnica", "Finta y disparo", "Haz un amago para deshacerte del defensor y dispara.", 3, "6 repeticiones", "60s"),
            ex("dl-tec-4", "tecnica", "Definicion ante el portero", "Regatea al portero y define con calma al arco vacio.", 3, "5 repeticiones", "90s"),
        ]},
        {"block": "Tactica", "exercises": [
            ex("dl-tac-1", "tactica", "Desmarques y rupturas", "Haz cortes hacia atras o diagonales para recibir desmarcado.", 1, "10 minutos", "-"),
            ex("dl-tac-2", "tactica", "Presion alta al portero", "Presiona la salida de balon del portero y defensa rival.", 1, "8 minutos", "-"),
            ex("dl-tac-3", "tactica", "Juego de espaldas al arco", "Recibe de espaldas, protege el balon y gira para definir.", 3, "4 repeticiones", "90s"),
        ]},
        {"block": "Fisico", "exercises": [
            ex("dl-fis-1", "fisico", "Aceleraciones explosivas", "Sprint de 20 metros desde parado con maxima potencia.", 6, "20 metros", "90s"),
            ex("dl-fis-2", "fisico", "Saltos pliometricos", "Salta sobre cajon o plataforma para explosividad.", 3, "8 repeticiones", "90s"),
        ]},
        {"block": "Enfriamiento", "exercises": [
            ex("dl-enf-1", "enfriamiento", "Estiramientos de cuadriceps", "De pie, jala el talon hacia el gluteo con la mano.", 2, "30s por pierna", "-"),
            ex("dl-enf-2", "enfriamiento", "Estiramientos de aductores e inguinal", "Abre piernas e inclina el tronco suavemente hacia cada lado.", 2, "30s por lado", "-"),
        ]},
    ],
}
