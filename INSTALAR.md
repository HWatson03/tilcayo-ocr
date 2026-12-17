# Instalar Tilcayo en una VM

Guía para dejar Tilcayo funcionando como servicio en una máquina virtual Linux (para Windows, vea la sección
[Windows](#windows)). Usa **solo CPU**: no hace falta tarjeta de video.

## Qué se necesita

| | Mínimo | Recomendado |
|---|---|---|
| Sistema | Ubuntu 24.04 o Debian 12/13, de 64 bits (x86_64) | Ubuntu 24.04 |
| CPU | 2 vCPU | 4 vCPU |
| RAM | 2 GB | 4 GB |
| Disco libre | 1 GB | 2 GB |
| Python | 3.11, 3.12 o 3.13 (Ubuntu 22.04 trae 3.10: no sirve) | 3.12 (la versión con la que se probó) |
| Red | Internet solo durante la instalación, para bajar las librerías | |

Una vez instalado, Tilcayo no se conecta a Internet: los modelos de OCR vienen dentro de las librerías.

## 1. Copiar y descomprimir

Copie `tilcayo.zip` a la VM, por ejemplo con `scp tilcayo.zip usuario@vm:/tmp/`, y ejecute:

```bash
sudo apt update && sudo apt install -y python3 python3-venv unzip curl
sudo useradd --system --no-create-home --shell /usr/sbin/nologin tilcayo
sudo mkdir -p /opt/tilcayo
sudo unzip /tmp/tilcayo.zip -d /opt/tilcayo
```

Revise que `/opt/tilcayo/servicio.py` exista. Si quedó dentro de `/opt/tilcayo/tilcayo/`, mueva el contenido
un nivel arriba.

## 2. Instalar las librerías

```bash
cd /opt/tilcayo
sudo python3 -m venv .venv
sudo .venv/bin/pip install --upgrade pip
sudo .venv/bin/pip install -r requirements.txt
sudo chown -R root:tilcayo /opt/tilcayo && sudo chmod -R g+rX /opt/tilcayo
```

Tarda unos minutos y ocupa unos 410 MB.

## 3. Configurar

```bash
sudo cp despliegue/tilcayo.env.ejemplo /etc/tilcayo.env
sudo chmod 600 /etc/tilcayo.env
openssl rand -hex 24          # copie el resultado: será la clave
sudo nano /etc/tilcayo.env
```

En el archivo:

- `TILCAYO_API_KEY`: pegue la clave. Entréguela solo a los sistemas que van a usar Tilcayo, como MUKE.
- `TILCAYO_HOST`: déjelo en `0.0.0.0` si lo usan otras máquinas, o cámbielo a `127.0.0.1` si solo se usa
  desde la misma VM.
- `TILCAYO_PROCESOS` y `TILCAYO_HILOS`: multiplicados no deben pasar de los vCPU de la VM:
  - 2 vCPU: 1 × 2.
  - 4 vCPU: 2 × 2.
  - 8 vCPU: 2 × 4.
- `TILCAYO_GEMINI_KEY`: déjelo **vacío**. Si se llena, los documentos se envían a Google.

## 4. Encender el servicio

```bash
sudo cp despliegue/tilcayo.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now tilcayo
sudo systemctl status tilcayo
```

Cuando el registro muestra `Tilcayo escuchando en http://0.0.0.0:8766`, ya está listo. La carga tarda unos 10 s.
El servicio arranca solo al encender la VM y se reinicia si se cae.

## 5. Probar

```bash
curl http://127.0.0.1:8766/salud
# {"ok": true, "motor": "tilcayo", "procesos": 2, "ia": false}

curl -s -X POST --data-binary @un-titulo.pdf -H "X-Api-Key: LA_CLAVE" \
     "http://127.0.0.1:8766/ocr/auto?nombre=un-titulo.pdf"
```

La segunda orden debe devolver un JSON con `"ok": true`, los `campos` y la `categoria`.

## 6. Abrir el puerto solo a quien lo usa

Si otras máquinas lo usan, permita el puerto 8766 **solo** desde la IP del servidor que llama, por ejemplo MUKE:

```bash
sudo ufw allow from IP_DEL_SERVIDOR_MUKE to any port 8766 proto tcp
sudo ufw enable
```

No exponga el puerto a Internet: Tilcayo usa HTTP sin cifrar. Si debe cruzar redes, póngalo detrás de un proxy
con HTTPS, como nginx o Caddy, o use una VPN.

En MUKE, configure `app.ocr.url=http://IP_DE_LA_VM:8766` y `app.ocr.api-key=LA_CLAVE`.

## Uso diario

```bash
sudo systemctl status tilcayo      # ¿está encendido?
sudo systemctl restart tilcayo     # reiniciar, por ejemplo tras cambiar /etc/tilcayo.env
sudo journalctl -u tilcayo -f      # ver el registro en vivo
```

El registro solo anota la ruta, el tamaño y el tiempo de cada documento. No guarda el texto ni los datos leídos.

## Actualizar

```bash
sudo systemctl stop tilcayo
sudo unzip -o /tmp/tilcayo.zip -d /opt/tilcayo
sudo /opt/tilcayo/.venv/bin/pip install -r /opt/tilcayo/requirements.txt
sudo chown -R root:tilcayo /opt/tilcayo && sudo chmod -R g+rX /opt/tilcayo
sudo systemctl start tilcayo
```

`/etc/tilcayo.env` no se toca: la configuración se conserva.

## Windows

Tilcayo funciona igual en Windows 10 u 11 de 64 bits, o en Windows Server 2019 o posterior: todas las librerías
tienen paquete para Windows y no hay que compilar nada. Los comandos van en **PowerShell como administrador**.
La carpeta de ejemplo es `C:\Tilcayo`.

1. **Python.** Instale Python 3.12 de 64 bits: `winget install Python.Python.3.12`, o desde python.org marcando
   «Add python.exe to PATH».
2. **Copiar y descomprimir:**

   ```powershell
   Expand-Archive tilcayo.zip -DestinationPath C:\Tilcayo
   cd C:\Tilcayo
   ```

   Revise que exista `C:\Tilcayo\servicio.py`.
3. **Instalar las librerías** (unos minutos; es el único paso que necesita Internet):

   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\python -m pip install --upgrade pip
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

4. **Configurar:**

   ```powershell
   Copy-Item despliegue\tilcayo.env.ejemplo tilcayo.env
   .venv\Scripts\python -c "import secrets; print(secrets.token_hex(24))"   # copie el resultado: será la clave
   notepad tilcayo.env
   icacls tilcayo.env /inheritance:r /grant:r "*S-1-5-18:F" "*S-1-5-32-544:F"   # solo SYSTEM y administradores
   ```

   Llene `TILCAYO_API_KEY` y ajuste `TILCAYO_PROCESOS` y `TILCAYO_HILOS` como en Linux. No ponga espacios
   alrededor del `=`.
5. **Encender al arrancar Windows** (tarea programada que corre como SYSTEM, sin sesión iniciada):

   ```powershell
   $accion  = New-ScheduledTaskAction -Execute "C:\Tilcayo\despliegue\windows\iniciar.bat"
   $inicio  = New-ScheduledTaskTrigger -AtStartup
   $ajustes = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -Priority 4 `
              -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
   Register-ScheduledTask -TaskName "Tilcayo" -Action $accion -Trigger $inicio -Settings $ajustes `
              -User "SYSTEM" -RunLevel Highest
   Start-ScheduledTask -TaskName "Tilcayo"
   ```

6. **Abrir el puerto**, solo si lo usan otras máquinas de la red:

   ```powershell
   New-NetFirewallRule -DisplayName "Tilcayo" -Direction Inbound -Protocol TCP -LocalPort 8766 `
                       -Action Allow -Profile Domain,Private
   ```

7. **Probar:** espere unos 10 s y abra `http://127.0.0.1:8766/salud` en el navegador, o
   `Invoke-RestMethod http://127.0.0.1:8766/salud`. En Windows debe decir `"rendimiento_windows": "ecoqos: desactivado; prioridad: normal; núcleos: …"`; en un i7-12700, `rápidos (16 de 20 hilos)`.

**Velocidad en Windows 11 (Intel y AMD).** Windows puede poner en «modo de eficiencia» a un proceso que
considera de segundo plano (tarea programada, consola minimizada o tapada): le baja la frecuencia y, si el
procesador es híbrido, lo manda a los núcleos de bajo consumo. Cada proceso de OCR de Tilcayo, al arrancar:

1. Pide no entrar en modo de eficiencia. Sirve en cualquier procesador.
2. Si su prioridad es baja o «por debajo de lo normal» (la tarea programada arranca así), la sube a normal.
3. Si el procesador es híbrido (Intel de 12.ª generación o posterior), se queda en los núcleos rápidos, siempre
   que haya al menos un núcleo físico rápido por hilo de OCR; si no alcanzan (laptops con 2-4 núcleos P), usa
   todos. En un Ryzen de escritorio, con todos los núcleos iguales, no cambia nada. `TILCAYO_NUCLEOS=todos` lo
   desactiva.

`/salud` y `tilcayo.log` muestran lo que consiguió cada proceso, con el código de error de Windows si algo falló.
Además:

- `-Priority 4` en la tarea programada (prioridad normal; por defecto es 7, por debajo de lo normal).
- Modo de energía en «Mejor rendimiento» (Configuración → Sistema → Energía) en un equipo que hace de servidor.
- `TILCAYO_PROCESOS` × `TILCAYO_HILOS` no debe pasar de los núcleos físicos rápidos (i7-12700: 2 × 4 para sus
  8 núcleos P; Ryzen 7 de 8 núcleos: 2 × 4).

Si sigue lento, mire en el Administrador de tareas → Rendimiento → CPU la velocidad **mientras lee** un documento.
Si no pasa de ~1 GHz con la ventana de Tilcayo al frente, el freno es del equipo (plan de energía, temperatura o
BIOS) y no de Tilcayo.

Uso diario:

```powershell
Get-Content C:\Tilcayo\tilcayo.log -Tail 20 -Wait          # ver el registro en vivo
Stop-ScheduledTask Tilcayo; Start-ScheduledTask Tilcayo     # reiniciar, por ejemplo tras cambiar tilcayo.env
# si tras detenerla quedan procesos de Tilcayo:
Get-Process python | Where-Object Path -like "C:\Tilcayo\*" | Stop-Process
```

Para actualizar: detenga la tarea, descomprima el zip nuevo encima con `Expand-Archive -Force`, repita el
`pip install -r requirements.txt` y vuelva a iniciar la tarea. `tilcayo.env` y `tilcayo.log` no vienen en el zip:
se conservan. El registro crece sin límite: bórrelo de vez en cuando con la tarea detenida.

## Problemas comunes

| Síntoma | Causa y solución |
|---|---|
| `curl: (7) Failed to connect` | El servicio no está encendido o sigue cargando. Revise `journalctl -u tilcayo -n 50` |
| Responde `401 No autorizado` | Falta la cabecera `X-Api-Key` o la clave no coincide con `/etc/tilcayo.env` |
| Responde `503` seguido | Hay más documentos de los que la CPU puede leer a la vez. Suba vCPU o `TILCAYO_TIEMPO_LIMITE` |
| `pip install` falla con `No matching distribution` | Python es anterior a 3.11 (`python3 -V`) o el sistema no es x86_64 de 64 bits |
| Se queda sin memoria | Baje `TILCAYO_PROCESOS` a 1. Cada proceso usa unos 250 MB |
