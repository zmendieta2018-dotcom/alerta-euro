import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

CHAT_ID = "7239171487"
API_URL = "https://open.er-api.com/v6/latest/EUR"
TZ = ZoneInfo("America/Lima")
TOLERANCIA_MIN = 45
HORARIOS = {"00:25": 0 * 60 + 25, "10:00": 10 * 60, "13:00": 13 * 60, "15:00": 15 * 60}


def obtener_eur_pen():
    resp = requests.get(API_URL, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    if data.get("result") != "success":
        raise RuntimeError(f"Respuesta inválida de la API: {data}")
    return float(data["rates"]["PEN"])


def horarios_permitidos(tasa):
    if tasa < 1.00:
        return []
    if tasa <= 3.90:
        return ["00:25", "10:00"]
    if tasa < 4.00:
        return ["00:25", "10:00", "13:00"]
    return ["00:25", "10:00", "13:00", "15:00"]


def horario_actual(ahora):
    minutos = ahora.hour * 60 + ahora.minute
    for nombre, objetivo in HORARIOS.items():
        if abs(minutos - objetivo) <= TOLERANCIA_MIN:
            return nombre
    return None


def enviar_telegram(texto):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    resp = requests.post(
        url,
        json={"chat_id": CHAT_ID, "text": texto},
        timeout=20,
    )
    resp.raise_for_status()


def main():
    ahora = datetime.now(TZ)
    tasa = obtener_eur_pen()
    permitidos = horarios_permitidos(tasa)
    franja = horario_actual(ahora)

    print(f"[{ahora:%Y-%m-%d %H:%M} Lima] EUR/PEN = {tasa:.4f} | franja: {franja} | permitidos: {permitidos}")

    if not permitidos:
        print("EUR/PEN menor a 1.00: no se envía alerta.")
        return
    if franja is None:
        print("Fuera de la ventana horaria de alerta: no se envía.")
        return
    if franja not in permitidos:
        print(f"La franja {franja} no corresponde para este nivel de precio: no se envía.")
        return

    mensaje = (
        "💶 Alerta EUR/PEN (PRUEBA)\n\n"
        f"Hola Zaid, el euro está en S/ {tasa:.4f}.\n"
        f"🕒 Hora (Lima): {ahora:%d/%m/%Y %H:%M}\n"
        f"📍 Franja de alerta: {franja}"
    )
    enviar_telegram(mensaje)
    print("Alerta enviada.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
