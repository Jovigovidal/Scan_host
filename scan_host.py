import psutil
from twilio.rest import Client
import platform
import socket
import re
import uuid  # Importamos uuid para obtener la dirección MAC
import os

# Intentamos importar wmi solo si estamos en Windows
wmi = None
if platform.system() == "Windows":
    import wmi  # Solo para Windows

# Función para obtener el modelo de la CPU dependiendo del sistema operativo
def obtener_cpu_modelo():
    if platform.system() == "Windows" and wmi:
        # En Windows, usamos WMI para obtener la información de la CPU
        c = wmi.WMI()
        for cpu in c.query("SELECT * FROM Win32_Processor"):
            return cpu.Name  # Devuelve el nombre de la CPU, por ejemplo, "AMD FX(tm)-8350 Eight-Core Processor"
    elif platform.system() == "Linux":
        # En Linux, leemos el archivo /proc/cpuinfo
        with open("/proc/cpuinfo", "r") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":")[1].strip()  # Devuelve el nombre del modelo de la CPU
    return "Desconocido"

# Función para obtener el modelo del monitor dependiendo del sistema operativo
def obtener_monitor_modelo():
    if platform.system() == "Windows" and wmi:
        # En Windows, usamos WMI para obtener la información del monitor
        c = wmi.WMI()
        for monitor in c.query("SELECT * FROM Win32_DesktopMonitor"):
            return monitor.Caption  # Devuelve el nombre del monitor, por ejemplo, "HP 524SF"
    elif platform.system() == "Linux":
        # En Linux, usamos la librería screeninfo para obtener el modelo del monitor
        from screeninfo import get_monitors
        monitors = get_monitors()
        if monitors:
            return monitors[0].name  # Devuelve el nombre del primer monitor conectado
    return "Desconocido"

# Función para obtener información del sistema
def obtener_info_sistema():
    # Obtener modelo de CPU (ahora obtenemos el modelo completo)
    cpu_info = obtener_cpu_modelo()

    # Obtener información de RAM
    ram_info = psutil.virtual_memory()
    ram_total = ram_info.total / (1024 ** 3)  # Convertir de bytes a GB

    # Obtener información de almacenamiento (solo discos, no particiones)
    discos = psutil.disk_partitions()
    almacenamiento_info = {}
    for disco in discos:
        if 'sd' in disco.device or 'nvme' in disco.device:  # Filtrar solo discos tipo "sda", "sdb", "nvme", etc.
            # Obtener el uso del disco
            disco_info = psutil.disk_usage(disco.mountpoint)
            tipo = 'SSD' if 'ssd' in disco.device.lower() else 'HDD'
            
            # Solo agregar si el disco no ha sido agregado antes
            if disco.device not in almacenamiento_info:
                almacenamiento_info[disco.device] = {'tipo': tipo, 'capacidad': disco_info.total}

    # Sumar las capacidades de los discos
    capacidad_total_hdd = sum(info['capacidad'] for disco, info in almacenamiento_info.items() if info['tipo'] == 'HDD')
    capacidad_total_ssd = sum(info['capacidad'] for disco, info in almacenamiento_info.items() if info['tipo'] == 'SSD')

    # Obtener información de la red
    ip_info = socket.gethostbyname(socket.gethostname())

    # Obtener dirección MAC
    mac_info = ':'.join(re.findall('..', '%012x' % (uuid.getnode(),)))

    # Obtener el sistema operativo
    os_info = platform.system()  # Windows, Linux, Darwin (macOS)
    os_version = platform.version()  # Versión del SO (por ejemplo, Windows 11)

    # Verificar si hay unidades de red compartidas activas (Windows)
    unidades_red = []
    if os_info == "Windows":
        # En Windows, usamos os.popen para obtener las unidades de red montadas
        resultado = os.popen("net use").read()
        # Buscamos las líneas que contienen los recursos compartidos
        if "OK" in resultado:
            for linea in resultado.splitlines():
                if "OK" in linea:
                    partes = linea.split()
                    if len(partes) > 1:
                        unidades_red.append(partes[1])  # El nombre del recurso compartido

    # Obtener el modelo del monitor
    monitor_info = obtener_monitor_modelo()

    return cpu_info, ram_total, capacidad_total_hdd, capacidad_total_ssd, ip_info, mac_info, os_info, os_version, unidades_red, monitor_info

# Función para enviar mensaje por WhatsApp
def enviar_mensaje_whatsapp(mensaje):
    # Credenciales de Twilio leídas de forma segura desde el sistema operativo
    account_sid = os.environ.get('TWILIO_ACCOUNT_SID', 'TU_ACCOUNT_SID_AQUI')
    auth_token = os.environ.get('TWILIO_AUTH_TOKEN', 'TU_AUTH_TOKEN_AQUI')
    from_whatsapp = 'whatsapp:+14155238886'  # Este es el número de Twilio para WhatsApp
    to_whatsapp = 'whatsapp:+51967872814'  # Tu número de WhatsApp

    if account_sid == 'TU_ACCOUNT_SID_AQUI' or auth_token == 'TU_AUTH_TOKEN_AQUI':
        print("Error: Por favor configura tus variables de entorno de Twilio en la terminal.")
        return

    client = Client(account_sid, auth_token)

    message = client.messages.create(
        body=mensaje,
        from_=from_whatsapp,
        to=to_whatsapp
    )

    print(f"Mensaje enviado: {message.sid}")

# Solicitar al usuario los datos
nombre = input("Ingrese su nombre y apellido: ")
dni = input("Ingrese su DNI: ")

# Obtener información del sistema
cpu_info, ram_total, capacidad_total_hdd, capacidad_total_ssd, ip_info, mac_info, os_info, os_version, unidades_red, monitor_info = obtener_info_sistema()

# Crear el mensaje para WhatsApp
mensaje = f"""
Información del Sistema:

Nombre y Apellido: {nombre}
DNI: {dni}

Sistema Operativo: {os_info} {os_version}

CPU Modelo: {cpu_info}
RAM Total: {ram_total:.2f} GB
Monitor: {monitor_info}
"""

# Solo agregar los discos SSD y HDD con su capacidad total
if capacidad_total_hdd > 0:
    mensaje += f"HDD: {capacidad_total_hdd / (1024 ** 3):.2f} GB\n"
if capacidad_total_ssd > 0:
    mensaje += f"SSD: {capacidad_total_ssd / (1024 ** 3):.2f} GB\n"

# Verificar si hay unidades de red activas
if unidades_red:
    mensaje += "Unidad de red: SI - " + ", ".join(unidades_red) + "\n"
else:
    mensaje += "Unidad de red: NO\n"

mensaje += f"""
IP: {ip_info}
MAC: {mac_info}
PERIFÉRICOS: SI
"""

# Enviar el mensaje por WhatsApp
enviar_mensaje_whatsapp(mensaje)
