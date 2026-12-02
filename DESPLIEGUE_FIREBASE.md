# 🚀 Despliegue 100% Gratis (Sin Tarjeta) con Streamlit Cloud + Firebase `.web.app`

Esta guía deja tu aplicación funcionando **sin costo y sin tarjeta de crédito**:
- **Backend Python + Streamlit:** alojado gratis en **Streamlit Community Cloud** (`https://tu-app.streamlit.app`).
- **Base de datos (usuarios, roles y planes Pro):** **Firebase Firestore** (plan gratuito Spark).
- **Dominio limpio `.web.app`:** **Firebase Hosting** (plan gratuito Spark) mostrando tu app en `https://tu-proyecto.web.app`.

---

## 1. Cuenta de Administrador Inicial

* **Correo:** `admin@deporte.com`
* **Contraseña:** no hay contraseña por defecto. Define `ADMIN_DEFAULT_PASS` (10 caracteres o más) en los Secrets de Streamlit Cloud antes del primer arranque; sin ella la cuenta no se crea.
* **Cuenta Pro de demostración** (`pro@scoreline.app`): solo existe si defines `PRO_DEMO_PASS` (10 caracteres o más).
* Si ya desplegaste antes con `admin123` o con la contraseña fija de la cuenta demo, cámbialas o borra esas cuentas en Firestore: el código ya no las crea, pero las existentes siguen ahí.

> Desde el panel superior de administrador puedes ver clientes, crear cuentas Pro con vencimiento y activar/desactivar planes. Todo se guardará en Firestore en cuanto conectes Firebase.

---

## 2. Paso 1 — Crear Firebase + Firestore (Gratis, plan Spark)

1. Ve a **[console.firebase.google.com](https://console.firebase.google.com/)** → **Agregar proyecto** (elige el nombre que quieras, p. ej. `scoreline-app`).
   * Ese nombre definirá tu enlace final: **`https://scoreline-app.web.app`**.
2. En el menú izquierdo entra a **Compilación → Firestore Database → Crear base de datos** (elige modo producción y una ubicación cercana).
3. Ve a ⚙️ **Configuración del proyecto → Cuentas de servicio**.
4. Haz clic en **"Generar nueva clave privada"** y guarda el archivo `.json` en tu PC (fuera del repositorio; **nunca lo subas a GitHub**).

---

## 3. Paso 2 — Subir el código a GitHub

En la carpeta del proyecto (`c:\xampp\htdocs\analisis_deportivo-main`), ejecuta:

```powershell
git init
git add .
git commit -m "ScoreLine listo para despliegue"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/TU_REPO.git
git push -u origin main
```

*(El archivo `.gitignore` ya protege `usuarios.json`, `usuarios_planes.json`, `.streamlit/secrets.toml` y archivos de credenciales Firebase para que no se suban).*

---

## 4. Paso 3 — Desplegar en Streamlit Community Cloud (Gratis)

1. Ve a **[share.streamlit.io](https://share.streamlit.io/)** e inicia sesión con tu cuenta de GitHub.
2. Haz clic en **"Create app"** → **"Yup, I have an app"** (o **"Deploy a public/private app from GitHub"**):
   * **Repository:** `TU_USUARIO/TU_REPO`
   * **Branch:** `main`
   * **Main file path:** `app.py`
3. Antes o justo después de desplegar, ve a **Settings → Secrets** de tu app en Streamlit Cloud y pega el contenido de tu archivo JSON de Firebase con este formato:

```toml
ADMIN_DEFAULT_PASS = "TuClaveAdminSegura123"

[firebase]
type = "service_account"
project_id = "tu-proyecto-id"
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "firebase-adminsdk-xxxx@tu-proyecto-id.iam.gserviceaccount.com"
client_id = "..."
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "..."
```

*(Opcional: si usas el lector de boletas con IA, agrega también `ANTHROPIC_API_KEY = "sk-ant-..."` arriba de `[firebase]`.)*

4. Guarda los Secrets y reinicia la app si es necesario. Cuando termine de cargar, copia la URL que te dio Streamlit (por ejemplo `https://scoreline-app.streamlit.app`).

---

## 5. Paso 4 — Conectar tu dominio `.web.app` con Firebase Hosting

1. Abre [`public/index.html`](public/index.html) y cambia la línea:
   ```js
   var STREAMLIT_APP_URL = "https://TU-APP.streamlit.app";
   ```
   por la URL real que te dio Streamlit Cloud en el paso anterior.
2. Instala Firebase CLI (si aún no lo tienes, requiere Node.js):
   ```powershell
   npm install -g firebase-tools
   ```
3. Inicia sesión, vincula tu proyecto y publica:
   ```powershell
   firebase login
   firebase use --add
   firebase deploy --only hosting
   ```

¡Listo! Tu aplicación quedará accesible en **`https://tu-proyecto.web.app`** sin tarjeta de crédito y con usuarios y planes guardados en Firestore.

> **Nota sobre navegadores con bloqueo estricto (ej. Brave):** Si algún usuario tiene bloqueadas las cookies de terceros dentro de iframes, puede pulsar el botón **"Abrir aplicación directamente"** o entrar por la URL directa `.streamlit.app`.

---

## 6. Paso 5 — «Continuar con Google» (opcional, gratis)

El botón aparece solo en la portada y en «Entrar» cuando este paso está hecho (si falta algo, simplemente no se muestra).
Quien entra con Google usa su cuenta de ScoreLine con el mismo correo (con su plan Pro o su rol de administrador); si no
tiene cuenta, se le crea una gratuita con su nombre de Google.

1. Entra a **[console.cloud.google.com](https://console.cloud.google.com/)** con tu cuenta de Google y elige (o crea) un
   proyecto. Puede ser el mismo de Firebase.
2. **APIs y servicios → Pantalla de consentimiento de OAuth** (o «Google Auth Platform → Branding»):
   * Tipo de usuario: **Externo**.
   * Nombre de la app: `ScoreLine`, tu correo de soporte y tu correo de contacto.
   * Permisos: `openid`, `email` y `profile` (son los básicos; no requieren verificación de Google).
   * Al terminar, en **Público** pulsa **Publicar app** (estado «En producción»). Si la dejas en «Prueba», solo podrán
     entrar los correos que agregues como usuarios de prueba.
3. **APIs y servicios → Credenciales → Crear credenciales → ID de cliente de OAuth**:
   * Tipo: **Aplicación web**.
   * **URI de redireccionamiento autorizados:** `https://TU-APP.streamlit.app/oauth2callback`
     (y, para probar en tu PC, también `http://localhost:8501/oauth2callback`).
   * Copia el **ID de cliente** y el **Secreto del cliente**.
4. En **Settings → Secrets** de tu app en Streamlit Cloud, agrega (además de lo de Firebase):

```toml
[auth]
redirect_uri = "https://TU-APP.streamlit.app/oauth2callback"
cookie_secret = "PEGA_AQUI_UNA_CADENA_LARGA_AL_AZAR"

[auth.google]
client_id = "xxxxxxxxxxxx-xxxxxxxx.apps.googleusercontent.com"
client_secret = "GOCSPX-xxxxxxxxxxxxxxxx"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

   Para `cookie_secret` genera una cadena al azar, por ejemplo con:
   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
   En tu PC, lo mismo va en `.streamlit/secrets.toml` con `redirect_uri = "http://localhost:8501/oauth2callback"`.
5. Guarda y reinicia la app. En la portada y en «Entrar» aparece **Continuar con Google**.

> **Importante con `.web.app`:** Google no permite su pantalla de inicio de sesión dentro de un iframe, y la página de
> `.web.app` muestra la app dentro de uno. Desde `.web.app` el botón puede no abrir o terminar en la dirección
> `.streamlit.app`. Para que todos puedan usarlo, conviene que `.web.app` redirija a la URL `.streamlit.app` en lugar de
> mostrarla dentro, o compartir directamente la dirección `.streamlit.app`.
