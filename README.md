# SVD Launcher — APK para Sonic vs Darkness T.N.R. Demo 1.5.0

Este proyecto genera un **APK de Android** que funciona como launcher del juego *Sonic vs Darkness T.N.R. Demo 1.5.0* bajo Termux + Wine/Box64.

## ¿Qué hace el APK?

Al tocar el icono "SVD Launcher" en tu pantalla de inicio:

1. Pide permiso para ejecutar comandos en Termux (`RUN_COMMAND`).
2. Inicia `svd_launcher.py` dentro de Termux (servidor web local en el puerto 8765).
3. Muestra una interfaz web a pantalla completa con:
   - **Selector de archivo ZIP** del juego
   - Botón **"Jugar"** que lanza el juego bajo Wine/Box64
   - **Controles táctiles visuales** (D-pad, A=saltar, S=boost, abajo=agacharse, Enter=pausa, Backspace=volver)
4. Puedes cerrar el juego desde la misma interfaz.

## Requisitos en tu Android (Infinix X669)

Antes de instalar el APK, configura Termux:

```bash
# 1. Instala Termux (F-Droid o GitHub version — NO la de Play Store)
# 2. Abre Termux y ejecuta:
pkg install python
echo "allow-external-apps=true" >> ~/.termux/termux.properties
# 3. Cierra Termux completamente y vuélvelo a abrir.
# 4. Instala Termux:X11 (ya deberías tenerlo).
```

## Cómo obtener el APK compilado (GitHub Actions)

Como no tenemos el SDK de Android (`dx`/`d8`) en este dispositivo, el APK se compila en **GitHub Actions** de forma automática y gratuita:

### Paso 1: Sube este proyecto a GitHub

1. Crea un repositorio nuevo en GitHub (llamalo `svd-launcher` bajo tu usuario `brandonFer-tech`).
2. Sube **todos** los archivos de esta carpeta (incluida la carpeta oculta `.github/`).
3. Asegúrate de que la rama se llame `main` o `master`.

### Paso 2: Ejecuta la compilación

1. Ve a la pestaña **Actions** de tu repositorio.
2. Verás el workflow "Build SVD Launcher APK".
3. Haz clic en **Run workflow** (o simplemente haz un `git push`).
4. Cuando termine (verde ✅), entra en la ejecución y descarga el artefacto **svd-launcher-apk**.
5. Descomprime el ZIP y obtendrás `app-debug.apk`.

### Paso 3: Instala en tu Android

1. Copia el `app-debug.apk` a tu Infinix X669.
2. Instálalo (permite "Instalar apps desconocidas" si te lo pide).
3. Abre "SVD Launcher".
4. Concede el permiso de ejecutar comandos en Termux.
5. Selecciona el `.zip` del juego y pulsa **Jugar**.

## Archivos incluidos

| Archivo | Descripción |
|---------|-------------|
| `svd_launcher.py` | Servidor web Python que corre en Termux con la interfaz del launcher |
| `app/src/main/java/com/svd/launcher/MainActivity.java` | Activity de Android con WebView que carga la interfaz |
| `app/src/main/AndroidManifest.xml` | Permisos y declaración de la app |
| `app/build.gradle` | Configuración de compilación Android |
| `build.gradle` / `settings.gradle` / `gradle.properties` | Configuración de Gradle |
| `.github/workflows/build.yml` | Workflow de GitHub Actions que compila el APK automáticamente |

## Notas importantes

- El APK **no contiene el juego**. El juego sigue corriendo bajo Wine/Box64 en Termux; el APK es solo el launcher con interfaz visual.
- Los controles táctiles son visuales; para que lleguen al juego necesitas Input Bridge (Mobox) o el teclado en pantalla de Android.
- Si el launcher no inicia, verifica que `allow-external-apps=true` esté en `~/.termux/termux.properties` y que hayas reiniciado Termux.
