# -*- coding: utf-8 -*-
"""
Datos de entrenamientos de FutbolTrain.

Método Train Effective, por posición:
Calentamiento -> Técnica -> Táctica -> Físico -> Enfriamiento

Las claves de categoría ("tecnica", "tactica", ...) son identificadores
internos ASCII usados para colores y lógica; el texto visible usa
CATEGORY_LABELS y los nombres de bloque, con tildes.
"""

POSITIONS = [
    {
        "key": "portero",
        "name": "Portero",
        "short": "POR",
        "description": "Atajadas, salidas, juego con los pies y explosividad.",
        "color": "#1e3a8a",
        "exercise_count": 13,
    },
    {
        "key": "defensa",
        "name": "Defensa",
        "short": "DEF",
        "description": "Cortes, entradas, cabeceo, cobertura y marca.",
        "color": "#0f766e",
        "exercise_count": 14,
    },
    {
        "key": "centrocampista",
        "name": "Centrocampista",
        "short": "MED",
        "description": "Control orientado, pases, resistencia y transiciones.",
        "color": "#7c2d12",
        "exercise_count": 13,
    },
    {
        "key": "delantero",
        "name": "Delantero",
        "short": "DEL",
        "description": "Definición, remates, desmarques y presión alta.",
        "color": "#be123c",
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

CATEGORY_LABELS = {
    "calentamiento": "Calentamiento",
    "tecnica": "Técnica",
    "tactica": "Táctica",
    "fisico": "Físico",
    "enfriamiento": "Enfriamiento",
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
            ex("p-cal-2", "calentamiento", "Carreras cortas de activación", "Sprints suaves de 10-15 metros, vuelta al trote.", 4, "15 metros", "60s"),
            ex("p-cal-3", "calentamiento", "Saltos suaves con ambos pies", "Salto vertical ligero para activar piernas y core.", 2, "15 repeticiones", "45s"),
        ]},
        {"block": "Técnica", "exercises": [
            ex("p-tec-1", "tecnica", "Atajada a pierna cambiada", "Colócate en posición y ataja disparos simulados a pierna izquierda y derecha.", 3, "8 por lado", "60s"),
            ex("p-tec-2", "tecnica", "Atajada alta (atrapar o puñetear)", "Salta y atrapa o puñetea balones lanzados al área.", 3, "6 repeticiones", "75s"),
            ex("p-tec-3", "tecnica", "Saque de mano preciso", "Lanza el balón con la mano hacia el compañero más cercano con precisión.", 3, "10 saques", "45s"),
            ex("p-tec-4", "tecnica", "Salidas en falso y recorte", "Simula salida para recortar al delantero y recuperar posición.", 3, "6 repeticiones", "60s"),
        ]},
        {"block": "Táctica", "exercises": [
            ex("p-tac-1", "tactica", "Posicionamiento en el área", "Mantente entre el balón y la portería, cubre ángulos de tiro.", 1, "10 minutos", "-"),
            ex("p-tac-2", "tactica", "Juego con los pies (saque desde atrás)", "Recibe pases de la defensa y distribuye con pie izquierdo y derecho.", 3, "8 pases por pie", "45s"),
        ]},
        {"block": "Físico", "exercises": [
            ex("p-fis-1", "fisico", "Explosividad vertical", "Salto con rodillas al pecho para ganar altura en atajadas.", 3, "10 repeticiones", "90s"),
            ex("p-fis-2", "fisico", "Reacciones con pelota de tenis", "Atrapa pelotas de tenis lanzadas al azar para reflejos rápidos.", 3, "12 repeticiones", "60s"),
        ]},
        {"block": "Enfriamiento", "exercises": [
            ex("p-enf-1", "enfriamiento", "Estiramientos de gemelos y sóleo", "Apoya las manos en la pared y estira la parte posterior de la pierna.", 2, "30s por pierna", "-"),
            ex("p-enf-2", "enfriamiento", "Respiración profunda y relajación", "Siéntate, cierra los ojos y respira profundo para bajar las pulsaciones.", 1, "2 minutos", "-"),
        ]},
    ],
    "defensa": [
        {"block": "Calentamiento", "exercises": [
            ex("d-cal-1", "calentamiento", "Trote ligero y movimientos laterales", "Avanza y retrocede en zigzag para activar cadera y rodillas.", 2, "2 minutos", "-"),
            ex("d-cal-2", "calentamiento", "Estiramientos dinámicos de piernas", "Balanceos de pierna adelante-atrás y lado a lado.", 2, "10 por pierna", "45s"),
            ex("d-cal-3", "calentamiento", "Rondos de activación", "Pase y movimiento en espacio reducido con compañeros.", 1, "5 minutos", "-"),
        ]},
        {"block": "Técnica", "exercises": [
            ex("d-tec-1", "tecnica", "Corte de balón y despeje", "Posición corporal correcta para cortar y despejar lejos del área.", 3, "8 repeticiones", "60s"),
            ex("d-tec-2", "tecnica", "Entrada limpia sin falta", "Practica el momento exacto de la entrada para quitar el balón sin cometer falta.", 3, "6 por lado", "60s"),
            ex("d-tec-3", "tecnica", "Cabeceo de despeje", "Salta y remata de cabeza para sacar el balón del área.", 3, "8 repeticiones", "75s"),
            ex("d-tec-4", "tecnica", "Pase largo de cambio de orientación", "Lanza pases precisos de 30-40 metros para cambiar el juego.", 3, "6 por lado", "60s"),
        ]},
        {"block": "Táctica", "exercises": [
            ex("d-tac-1", "tactica", "Cobertura y apoyo al compañero", "Cuando un defensa va al corte, el otro cubre el espacio dejado.", 1, "10 minutos", "-"),
            ex("d-tac-2", "tactica", "Línea de fuera de juego", "Sube la línea defensiva en coordinación para dejar en fuera de juego al rival.", 1, "8 minutos", "-"),
            ex("d-tac-3", "tactica", "Marcaje 1 contra 1", "Mantén distancia y posición corporal frente al atacante.", 3, "3 min por repetición", "90s"),
        ]},
        {"block": "Físico", "exercises": [
            ex("d-fis-1", "fisico", "Aceleraciones de 10 metros", "Sprint explosivo desde parado, enfocado en los primeros pasos.", 6, "10 metros", "90s"),
            ex("d-fis-2", "fisico", "Cambios de dirección (T-drill)", "Corre en forma de T para ganar agilidad y cambios de ritmo.", 4, "1 recorrido", "90s"),
        ]},
        {"block": "Enfriamiento", "exercises": [
            ex("d-enf-1", "enfriamiento", "Estiramientos de isquiotibiales", "Siéntate y alcanza los dedos de los pies con la pierna estirada.", 2, "30s por pierna", "-"),
            ex("d-enf-2", "enfriamiento", "Estiramientos de aductores", "Abre las piernas e inclina el tronco hacia cada lado.", 2, "30s por lado", "-"),
        ]},
    ],
    "centrocampista": [
        {"block": "Calentamiento", "exercises": [
            ex("m-cal-1", "calentamiento", "Rondos (4 contra 1)", "Mantén la posesión en espacio reducido para activar el toque y la visión.", 1, "8 minutos", "-"),
            ex("m-cal-2", "calentamiento", "Movilidad de cadera y tobillos", "Círculos y desplazamientos para preparar la articulación.", 2, "1 minuto", "-"),
            ex("m-cal-3", "calentamiento", "Skipping y trote coordinado", "Levanta las rodillas mientras avanzas para activar el core.", 2, "30 segundos", "45s"),
        ]},
        {"block": "Técnica", "exercises": [
            ex("m-tec-1", "tecnica", "Control orientado y pase", "Recibe orientando el cuerpo y pasa al compañero en dos toques.", 3, "10 repeticiones", "60s"),
            ex("m-tec-2", "tecnica", "Pase en corto y pared (give & go)", "Pase rápido y recepción de la devolución en movimiento.", 3, "12 repeticiones", "45s"),
            ex("m-tec-3", "tecnica", "Pase largo a banda", "Dirige el juego con pases precisos de 30-40 metros.", 3, "6 por lado", "60s"),
            ex("m-tec-4", "tecnica", "Disparo desde fuera del área", "Remate con efecto y potencia desde fuera del área grande.", 3, "8 repeticiones", "75s"),
        ]},
        {"block": "Táctica", "exercises": [
            ex("m-tac-1", "tactica", "Posicionamiento entre líneas", "Ubícate entre la defensa y el mediocampo rival para recibir y girar.", 1, "10 minutos", "-"),
            ex("m-tac-2", "tactica", "Transición ataque-defensa", "Pérdida del balón y presión inmediata para recuperarlo.", 3, "4 minutos", "90s"),
        ]},
        {"block": "Físico", "exercises": [
            ex("m-fis-1", "fisico", "Resistencia continua (footing)", "Carrera ligera continua para mantener el ritmo durante 90 minutos.", 1, "20 minutos", "-"),
            ex("m-fis-2", "fisico", "Intervalos HIIT (30s/30s)", "30 segundos de sprint y 30 segundos de trote ligero.", 8, "30 segundos", "30s"),
        ]},
        {"block": "Enfriamiento", "exercises": [
            ex("m-enf-1", "enfriamiento", "Estiramientos de gemelos y sóleo", "Apoya las manos en la pared y estira la parte posterior de la pierna.", 2, "30s por pierna", "-"),
            ex("m-enf-2", "enfriamiento", "Respiración profunda y relajación", "Siéntate y respira profundo para bajar la frecuencia cardíaca.", 1, "2 minutos", "-"),
        ]},
    ],
    "delantero": [
        {"block": "Calentamiento", "exercises": [
            ex("dl-cal-1", "calentamiento", "Activación de gemelos y tobillos", "Saltitos ligeros y movilidad articular.", 2, "1 minuto", "-"),
            ex("dl-cal-2", "calentamiento", "Skipping A y C", "Levanta rodillas y talones mientras avanzas.", 2, "20 metros", "45s"),
            ex("dl-cal-3", "calentamiento", "Aceleraciones progresivas", "Aumenta la velocidad gradualmente en 20 metros.", 4, "20 metros", "60s"),
        ]},
        {"block": "Técnica", "exercises": [
            ex("dl-tec-1", "tecnica", "Control y disparo de primera", "Recibe y remata al arco en un solo movimiento fluido.", 3, "8 repeticiones", "60s"),
            ex("dl-tec-2", "tecnica", "Remate de cabeza", "Salta y remata centros al área con dirección a portería.", 3, "6 repeticiones", "75s"),
            ex("dl-tec-3", "tecnica", "Finta y disparo", "Haz un amago para deshacerte del defensor y dispara.", 3, "6 repeticiones", "60s"),
            ex("dl-tec-4", "tecnica", "Definición ante el portero", "Regatea al portero y define con calma al arco vacío.", 3, "5 repeticiones", "90s"),
        ]},
        {"block": "Táctica", "exercises": [
            ex("dl-tac-1", "tactica", "Desmarques y rupturas", "Haz cortes hacia atrás o diagonales para recibir desmarcado.", 1, "10 minutos", "-"),
            ex("dl-tac-2", "tactica", "Presión alta al portero", "Presiona la salida del balón del portero y la defensa rival.", 1, "8 minutos", "-"),
            ex("dl-tac-3", "tactica", "Juego de espaldas al arco", "Recibe de espaldas, protege el balón y gira para definir.", 3, "4 repeticiones", "90s"),
        ]},
        {"block": "Físico", "exercises": [
            ex("dl-fis-1", "fisico", "Aceleraciones explosivas", "Sprint de 20 metros desde parado con máxima potencia.", 6, "20 metros", "90s"),
            ex("dl-fis-2", "fisico", "Saltos pliométricos", "Salta sobre un cajón o una plataforma para ganar explosividad.", 3, "8 repeticiones", "90s"),
        ]},
        {"block": "Enfriamiento", "exercises": [
            ex("dl-enf-1", "enfriamiento", "Estiramientos de cuádriceps", "De pie, jala el talón hacia el glúteo con la mano.", 2, "30s por pierna", "-"),
            ex("dl-enf-2", "enfriamiento", "Estiramientos de aductores e inguinal", "Abre las piernas e inclina el tronco suavemente hacia cada lado.", 2, "30s por lado", "-"),
        ]},
    ],
}
