# IIS Deployment Guide

Two supported patterns on IIS. **Reverse proxy to Waitress** (recommended —
simplest, robust) or **HttpPlatformHandler** (IIS launches the process directly).

---

## Pattern A — IIS as a reverse proxy to Waitress (recommended)

Waitress serves the Django app on `127.0.0.1:8000`; IIS handles the public
binding, TLS, and forwards requests.

### 1. Install IIS modules
- **URL Rewrite**: <https://www.iis.net/downloads/microsoft/url-rewrite>
- **Application Request Routing (ARR)**: <https://www.iis.net/downloads/microsoft/application-request-routing>

In IIS Manager → server node → *Application Request Routing Cache* → *Server Proxy
Settings* → check **Enable proxy**.

### 2. Run the app with Waitress
Follow [WINDOWS_DEPLOYMENT.md](WINDOWS_DEPLOYMENT.md) and run it as an NSSM
service on port 8000.

### 3. Create the IIS site
- Add a Website (e.g. `barcode.yourcompany.com`), physical path to the project,
  binding to https (with certificate).
- Put this `web.config` at the site root:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <system.webServer>
    <rewrite>
      <rules>
        <!-- Serve collected static files directly from IIS -->
        <rule name="StaticFiles" stopProcessing="true">
          <match url="^static/.*" />
          <action type="None" />
        </rule>
        <!-- Everything else -> Waitress -->
        <rule name="ReverseProxyToWaitress" stopProcessing="true">
          <match url="(.*)" />
          <action type="Rewrite" url="http://127.0.0.1:8000/{R:1}" />
          <serverVariables>
            <set name="HTTP_X_FORWARDED_PROTO" value="https" />
          </serverVariables>
        </rule>
      </rules>
    </rewrite>
  </system.webServer>
</configuration>
```

Map `/static` as a virtual directory pointing to the project `staticfiles\` folder,
or let Waitress/WhiteNoise serve it (the rewrite rule above leaves `/static` to IIS;
remove that rule to let WhiteNoise serve it).

`barcode_cloud.settings.prod` already trusts `X-Forwarded-Proto`, so HTTPS is
detected correctly and secure cookies / SSL redirect work.

---

## Pattern B — HttpPlatformHandler

IIS starts and supervises the Python process.

1. Install **HttpPlatformHandler**:
   <https://www.iis.net/downloads/microsoft/httpplatformhandler>
2. `web.config` at the project root:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <system.webServer>
    <handlers>
      <add name="httpPlatformHandler" path="*" verb="*"
           modules="httpPlatformHandler" resourceType="Unspecified" />
    </handlers>
    <httpPlatform
        processPath="C:\inetpub\barcode-cloud\.venv\Scripts\python.exe"
        arguments="C:\inetpub\barcode-cloud\scripts\serve_waitress.py"
        stdoutLogEnabled="true"
        stdoutLogFile="C:\inetpub\barcode-cloud\logs\httpplatform.log"
        startupTimeLimit="60">
      <environmentVariables>
        <environmentVariable name="DJANGO_SETTINGS_MODULE" value="barcode_cloud.settings.prod" />
        <environmentVariable name="PORT" value="%HTTP_PLATFORM_PORT%" />
        <environmentVariable name="HOST" value="127.0.0.1" />
      </environmentVariables>
    </httpPlatform>
  </system.webServer>
</configuration>
```

IIS injects `%HTTP_PLATFORM_PORT%`; `serve_waitress.py` reads `PORT`/`HOST`.

---

## TLS, app pool & permissions
- Bind an HTTPS certificate to the site (IIS → Bindings).
- App Pool identity (or NSSM service account) needs **read** on the project folder,
  **write** on `logs\`, and SQL Server access (use a domain account for Windows Auth,
  or SQL login credentials in `.env`).
- After deploys: `python manage.py migrate` and `collectstatic`, then recycle the pool.

## Verify
Browse `https://barcode.yourcompany.com/api/health` — expect `"status":"healthy"`.
