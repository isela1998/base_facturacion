# AUDITORÍA — base_facturacion

- Fecha: 2026-10-08
- Alcance: todo el repositorio (Django 3.1.6 / PostgreSQL). Base de comparación: la auditoría de `jeantren` (`AUDITORIA.md` en `isela1998/jeantren`, rama `master`, PR #1).
- Método: se auditó este código y se comparó contra el código previo de `jeantren`. Donde el escenario es el mismo, se aplicó **la misma decisión** que en `jeantren` (aplicada → se portó el mismo cambio; descartada → se descarta igual). Lo que es propio de este proyecto queda como `PENDIENTE` para decidirlo en el wizard.
- Estados: `PENDIENTE` · `EN REVISIÓN` · `APLICADO` · `MODIFICADO` · `POSPUESTO` · `DESCARTADO` · `NO APLICA`.
- Esfuerzo: **S** (< 2 h) · **M** (2 h – 1 día) · **L** (> 1 día).
- Limitación: no se ejecutó la aplicación ni se instaló Django (no hay entorno). Lo portado se verificó leyendo el código, compilando la sintaxis y con una comprobación estática de nombres. **Nada se ha probado contra una base de datos.** Los hallazgos de carrera y de red son razonados, no reproducidos.
- Regla heredada de `jeantren`: no se agregan tests automáticos; las pruebas las hace el usuario manualmente al terminar.

---

## 1. Qué es este proyecto y en qué se diferencia de `jeantren`

Misma aplicación base (facturación, inventario, crédito, caja, cuentas por pagar, presupuestos, PDFs, moneda dual USD/Bs), con estas diferencias:

| Tema | jeantren | base_facturacion |
|---|---|---|
| Uso | Tienda | Taller técnico (tenía un módulo de **tipos de dispositivo** y **diagnósticos/recibos**, eliminado el 2026-10-18 para rehacerlo desde cero) |
| Despliegue | Heroku + gunicorn (`Procfile`) | **PC con Windows en red local**: `IniciarSistema.vbs` ejecuta `waitress-serve --host=192.168.1.153 --port=8000` desde `C:\Users\User\Desktop\APPS\base_facturacion\app` |
| Base de datos | `jeantren` | `adtech` (PostgreSQL local, `master/master` en `settings.py`) |
| Lista al mayor | Sí | No |
| Migraciones | hasta 0326 antes de la auditoría | hasta 0332 antes de la auditoría (las de la auditoría se renumeraron 0333-0336; la 0337 elimina el módulo de dispositivos) |

Consecuencia: las decisiones de `jeantren` que dependen de Heroku (variables de entorno de Heroku, HTTPS obligatorio, `Procfile`, almacenamiento efímero) **no se pueden portar tal cual** y quedan para el wizard.

---

## 2. Estado de los 40 puntos de la auditoría de `jeantren` en este proyecto

Leyenda de origen: **P** = portado tal cual desde `jeantren`; **A** = adaptado; **=** = ya estaba así.

| ID | Decisión en jeantren | Estado aquí | Detalle |
|---|---|---|---|
| VI-01 | Aplicado | **APLICADO** (P) | `update_prices` en un solo `UPDATE` atómico (`dashboard/views.py`). |
| VI-02 | Aplicado (opción B) | **APLICADO** (P) | `edit` de producto bloquea la fila y rechaza si el stock cambió (`product/views.py`, `products/js/list.js`). |
| VI-03 | Descartado | **DESCARTADO** | Misma decisión: sin idempotencia. Riesgo aceptado: un reintento puede duplicar la venta. |
| VI-04 | Aplicado | **APLICADO** (P) | Anulación con `select_for_update`, revalidación de estado y `F()`. |
| VI-05 | Aplicado | **APLICADO** (P) | `IncreaseProduct` con `F()`+`Decimal`; `delete` solo guarda `code` y `status`. |
| VI-06 | Descartado | **DESCARTADO** | Sin historial de movimientos de stock. |
| VI-07 | Aplicado | **APLICADO** (P) | `logger` en las vistas y `LOGGING` al final de `settings.py`. |
| VI-08 | Aplicado | **APLICADO** (P) | Numeración de facturas/presupuestos con `pg_advisory_xact_lock`. Sin `unique` (igual que allá). |
| VI-09 | Descartado | **DESCARTADO** | El servidor sigue confiando en totales/pagos del navegador. |
| VI-10 | Aplicado parcial | **APLICADO PARCIAL** (P) | Mismo alcance que en `jeantren` (abonos con bloqueo y `Decimal`; sobrepago permitido; `delete` de crédito con `group != 1` intacto). |
| VI-11 | Aplicado | **APLICADO** (P) | Validación de cantidad < 0. Sin `CheckConstraint`. |
| VI-12 | Aplicado | **APLICADO** (P) | `DetSale.quantity` a 3 decimales → migración **0333**. |
| VI-13 | Aplicado | **APLICADO** (P) | Motivo/usuario/fecha de anulación → migración **0334** y cuadro de motivo en `sale/js/list.js`. |
| VI-14 | Aplicado | **APLICADO** (P) | Bloqueo ordenado de productos en `addSale`. |
| VI-15 | Aplicado (ampliado) | **APLICADO** (P) | `UserError`, `error_message`, `log_error` en `functions.py`. |
| SEG-01 | Aplicado | **NO APLICA** (=) | `SaleCreateView(LoginRequiredMixin, ValidatePermissionMixin, CreateView)` ya tenía el orden correcto en este repo. |
| SEG-02 | Aplicado | **APLICADO** (P) | Usuarios solo para superusuario; `edit` no cambia la clave si viene vacía; menú oculto. |
| SEG-03 | Aplicado (alcance corregido) | **APLICADO** (P) | `require_perm` en anular venta, caja, cliente, abonos, cuentas por pagar y presupuestos. **Revisar permisos de grupos** (ver §5). |
| SEG-04 | Aplicado | **DESCARTADO** | No se porta: el despliegue es distinto (PC local). Ver BF-06 (descartado). |
| SEG-05 | Aplicado | **DESCARTADO** | No se porta: `SECURE_SSL_REDIRECT`/cookies seguras romperían el acceso por `http://192.168.1.153`. Ver BF-06 (descartado). |
| SEG-06 | Aplicado | **APLICADO** (P+) | Token CSRF global en `home.html`; sin `csrf_exempt`. |
| SEG-07 | Descartado | **DESCARTADO** | Sin límite de intentos ni validación de contraseñas. |
| SEG-08 | Aplicado | **APLICADO** (P) | Escape de HTML en los JS de todos los módulos. |
| SEG-09 | Descartado | **DESCARTADO** | Django 3.1.6 sin actualizar. |
| SEG-10 | Descartado | **DESCARTADO** | Misma decisión. Matiz: aquí el logo ya usa la URL del propio servidor y el disco es de la PC (persistente), así que el riesgo de pérdida por reinicio no existe; sigue sin validarse tipo/tamaño al subir. |
| SEG-11 | Aplicado | **APLICADO** (P) | `is_superuser` en vez de `group.id == 1`; `ValidatePermissionMixin` sin `except:` desnudo. |
| BP-01 | Aplicado parcial | **APLICADO PARCIAL** (P) | `resolve_pdf_uri` en las vistas con PDF (refactor a capa de servicios pospuesto, igual que en `jeantren`). |
| BP-02 | Aplicado | **APLICADO** (P) | Defaults de fecha dinámicos en 13 campos → migración **0335**. |
| BP-03 | Aplicado parcial | **APLICADO PARCIAL** (P) | Cuentas por pagar con `Decimal` y bloqueo; `datehour` sigue como texto. |
| BP-04 | Aplicado | **APLICADO** (P) | `__str__` corregidos (`Client` ya estaba bien). |
| BP-05 | Aplicado | **APLICADO** (P) | PDFs registran el error y avisan; se quitó el `print`/consulta de depuración de caja. El reporte por productos ya inicializaba sus variables en este repo. |
| BP-06 | Aplicado parcial | **APLICADO PARCIAL** (P) | `.gitignore` ampliado y 1.256 `.pyc` fuera del índice de git. `manage.py` raíz / `app/manage.py` sin tocar. |
| BP-07 | Pospuesto | **POSPUESTO** | Squash de migraciones cuando haya entorno de pruebas. |
| AUT-01 | Descartado | **DESCARTADO** | Sin tests automáticos. |
| AUT-02 | Descartado | **DESCARTADO** | Sin CI/linters. |
| AUT-03 | Descartado | **POSPUESTO (distinto)** | En `jeantren` los respaldos dependían de Heroku. Aquí es una PC local: ver BF-07 (pospuesto). |
| REN-01 | Aplicado parcial | **APLICADO PARCIAL** (P) | `select_related`/`Prefetch` en listados; reporte por productos en una pasada. |
| REN-02 | Aplicado | **APLICADO** (P) | Índices → migración **0336**. |
| REN-03 | Aplicado | **NO APLICA** | Es configuración de `gunicorn`/`Procfile` (Heroku). Aquí corre `waitress`, que ya usa 4 hilos por defecto. Los dos `Procfile` quedan sin uso (BF-06). |
| REN-04 | Aplicado | **APLICADO** (P) | Rechaza ventas/abonos/caja con tasa 0 o inexistente. |

Resumen: **26 aplicados** (5 de ellos parciales: VI-10, BP-01, BP-03, BP-06, REN-01), **10 descartados** (VI-03, VI-06, VI-09, SEG-04, SEG-05, SEG-07, SEG-09, SEG-10, AUT-01, AUT-02), **2 pospuestos** (BP-07, AUT-03), **2 no aplican** (SEG-01, REN-03) (AUT-03 se pospone: ver BF-07).

---

## 3. Hallazgos propios de base_facturacion (para el wizard)

Ordenados por prioridad. Todos `PENDIENTE`.

### BF-01 · Crear o editar un cliente probablemente falla: el campo `email` ya no existe en el modelo
- **Categoría:** Clientes / Modelo de datos · **Severidad:** Alta · **Estado:** APLICADO (opción A, pendiente de prueba manual)
- **Archivos:** `app/mf/crud/views/client/views.py:49,65`; `app/static/client/js/list.js:38,106`; `app/mf/crud/templates/client/list.html:73-74`; migraciones `0327_auto_20260513_1624.py` (agrega `Client.email`) y `0328_auto_20260518_0015.py` (lo quita).
- **Qué pasa:** el modelo `Client` no tiene `email` (no hay campo, ni en `ClientForm`), pero la vista hace `request.POST['email']` al crear y editar, y la plantilla/JS lo siguen usando. Como el formulario no genera ese `input`, el `POST` no trae `email` y la vista lanza `MultiValueDictKeyError` → el usuario ve un error y el cliente no se guarda. Aunque llegara, `cli.email = ...` no se guarda en ninguna columna. La tabla de clientes también tiene una columna `email` vacía.
- **Ejemplo:** en Clientes → Nuevo cliente → Guardar: "campo obligatorio faltante: email". (Hay que **confirmarlo en la app**; la pantalla de ventas crea clientes por otra ruta que no usa `email` y sí funciona.)
- **Solución propuesta (dos opciones):** (A) quitar `email` de la vista, la plantilla y el JS, y la columna de la tabla (lo que reflejan las migraciones); o (B) volver a agregar el campo al modelo con migración (no es "corrección", es función).
- **Esfuerzo:** S

### BF-02 · Módulos de dispositivos sin control de permisos
- **Categoría:** Seguridad / Autorización · **Severidad:** Alta · **Estado:** DESCARTADO (módulo eliminado; se rehará desde cero)
- **Archivos:** `app/mf/crud/views/deviceDiagnostic/views.py:27-30,134-141,165-166`; `app/mf/crud/views/deviceType/views.py:13-16,28-46`
- **Qué pasa:**
  - `DeviceDiagnosticListView` solo usa `LoginRequiredMixin`; `permission_required = 'view_devicediagnostic'` se declara pero nadie lo comprueba. Cualquier usuario autenticado puede crear diagnósticos, comentar, cambiar estados y borrar comentarios.
  - `deleteItem` usa `group.id != 1` (el mismo patrón de SEG-11) y falla si el usuario no tiene grupo.
  - `DeviceTypeListView` exige solo `view_devicetype` al entrar; `add`/`edit`/`delete` no comprueban `add_`/`change_`/`delete_`.
  - `ReceiptPdfView` (recibo) exige `view_product` (un permiso de inventario) en lugar de uno de diagnósticos.
- **Solución propuesta:** `ValidatePermissionMixin` en `DeviceDiagnosticListView`; `require_perm(...)` por acción (`add_devicediagnostic`, `change_devicediagnostic`, `delete_devicecomments`, `add/change/delete_devicetype`); `is_superuser` en `deleteItem`; permiso correcto en el recibo. **Requiere dar esos permisos a los grupos** antes de desplegar, igual que SEG-03.
- **Esfuerzo:** S

### BF-03 · Dispositivos: errores internos al usuario, sin log, PDF que falla en silencio
- **Categoría:** Manejo de errores / Trazabilidad · **Severidad:** Media · **Estado:** DESCARTADO (módulo eliminado; se rehará desde cero)
- **Archivos:** `deviceDiagnostic/views.py:90-91,148-149,155,206-209,226-228` (`str(e)`, `print(data)`, `except: pass`, `link_callback` copiado); `deviceType/views.py:44-45`
- **Qué pasa:** igual que VI-07/VI-15/BP-05/BP-01 en el resto del sistema: las excepciones se muestran tal cual, no se registran, el recibo en PDF vuelve a la lista sin avisar si falla, y se imprime el contenido del diagnóstico en la consola. Además `action == 'add'` guarda con un `try` interno que oculta el origen del error.
- **Solución propuesta:** `logger`/`log_error`/`error_message` en `post`; `resolve_pdf_uri`; avisar si el PDF falla; quitar el `print`.
- **Esfuerzo:** S

### BF-04 · Posible XSS almacenado en las pantallas de dispositivos
- **Categoría:** Seguridad / XSS · **Severidad:** Media · **Estado:** DESCARTADO (módulo eliminado; se rehará desde cero)
- **Archivos:** `app/static/deviceDiagnostic/js/list.js`, `app/static/deviceType/js/list.js` (plantillas de cadena con datos del cliente, marca, modelo, observaciones insertadas como HTML)
- **Qué pasa:** igual que SEG-08: el texto de un diagnóstico (que escribe un usuario) se inserta sin escapar y se ejecutaría en la sesión de quien abra la lista.
- **Solución propuesta:** `escapeHtml()` y `render: $.fn.dataTable.render.text()` en esos dos JS (la función ya existe en `static/js/functions.js`).
- **Esfuerzo:** S

### BF-05 · Modelos de dispositivos: fechas congeladas y `__str__` rotos
- **Categoría:** Modelo de datos · **Severidad:** Media · **Estado:** DESCARTADO (módulo eliminado; se rehará desde cero)
- **Archivos:** `app/mf/crud/models.py` (`DeviceDiagnostic.datejoined`; `DeviceComments.datejoined/datehour`; `__str__` de `DeviceDiagnostic` y `DeviceComments`)
- **Qué pasa:** `default=date.today().strftime(...)` se evalúa al arrancar el servidor (mismo problema que BP-02): en una PC que se deja encendida varios días, un registro sin fecha explícita tomaría la fecha de arranque. `DeviceDiagnostic.__str__` devuelve una fecha y `DeviceComments.__str__` devuelve un objeto (mismo problema que BP-04): el admin de Django lanza excepción.
- **Solución propuesta:** `default=date.today` / `today_str` y `__str__` que devuelvan `str`; nueva migración (solo estado, sin cambios en la base).
- **Esfuerzo:** S

### BF-06 · Despliegue en PC local: configuración insegura por defecto y archivos de Heroku sin uso
- **Categoría:** Seguridad / Configuración · **Severidad:** Alta · **Estado:** DESCARTADO
- **Archivos:** `app/config/settings.py` (`SECRET_KEY` por defecto, `DEBUG=True` por defecto, `ALLOWED_HOSTS=["*"]`, credenciales `master/master`), `app/config/settings_production.py`, `app/IniciarSistema.vbs`, `Procfile` y `app/Procfile`
- **Qué pasa:** la `SECRET_KEY` está en el repositorio (y en su historial); `DEBUG=True` por defecto expone trazas y rutas a cualquiera de la red; cualquier equipo de la LAN puede entrar; la base de datos usa una clave débil. En `jeantren` se corrigió con variables de entorno de Heroku, pero aquí **no se puede copiar**: `SECURE_SSL_REDIRECT` y las cookies `Secure` dejarían el sistema inaccesible por `http://192.168.1.153:8000`, y `DEBUG=False` deja de servir `/media/` (el logo).
- **Solución propuesta (a decidir):** `SECRET_KEY` y clave de BD desde un archivo `.env` (no versionado); `DEBUG=False` con el logo servido como estático; `ALLOWED_HOSTS` = IP/nombre de la PC; **sin** redirección HTTPS ni cookies seguras salvo que se ponga HTTPS en la LAN; retirar o documentar los `Procfile`; `IniciarSistema.vbs` con la ruta/IP como configuración.
- **Esfuerzo:** M

### BF-07 · Sin respaldos verificables en una PC local
- **Categoría:** Automatización / Continuidad · **Severidad:** Alta · **Estado:** POSPUESTO
- **Archivos:** ninguno (ausencia)
- **Qué pasa:** `jeantren` descartó AUT-03 porque Heroku ofrece copias de PostgreSQL. Aquí la base `adtech` vive en un disco de una PC: una falla de disco, un borrado o un virus pierde ventas, inventario sin posibilidad de recuperarlos. No hay evidencia de `pg_dump` programado ni de copia fuera de la PC.
- **Solución propuesta:** tarea programada de Windows con `pg_dump` diario a otra unidad o a la nube, retener N días, y probar una restauración. No es código de la aplicación.
- **Esfuerzo:** S–M

### BF-08 · El reporte de créditos está sombreado por una copia que no importa `Credit`
- **Categoría:** Reportes / Estructura · **Severidad:** Alta · **Estado:** APLICADO (opción A, pendiente de prueba manual)
- **Archivos:** `app/mf/crud/views/cashMovement/views.py:85-` (clase `CreditReportPdfView`); `app/mf/crud/views/credit/views.py:216`; `app/mf/crud/urls.py:12-26,52`
- **Qué pasa:** hay dos clases `CreditReportPdfView`. `urls.py` importa con `import *` primero `credit` y después `cashMovement`; la última gana, así que la ruta `reportCredits` usa la copia de `cashMovement`, que llama a `Credit.objects...` sin tenerlo importado (`NameError`). Como `getCredit` captura la excepción, el reporte sale **vacío**. (Detectado con la comprobación estática; el problema existe igual en `jeantren`, la auditoría de allá no lo vio.)
- **Solución propuesta:** borrar la copia de `cashMovement/views.py` y dejar la de `credit/views.py`, con su plantilla (`credit/reportCredit.html`); verificar que ambas plantillas coincidan.
- **Esfuerzo:** S

### BF-09 · Residuos de depuración en el dashboard
- **Categoría:** Buenas prácticas · **Severidad:** Baja · **Estado:** APLICADO (pendiente de prueba manual)
- **Archivos:** `app/mf/crud/views/dashboard/views.py:40,119,160` (`print(request)`, `print(f"Error ...")`)
- **Solución propuesta:** reemplazar por `logger.exception`. (En `jeantren` quedaron igual tras su auditoría.)
- **Esfuerzo:** S

---

## 4. Registro de decisiones

| ID | Decisión | Fecha | Notas |
|---|---|---|---|
| — | Regla general heredada: sin tests automáticos. | 2026-10-08 | Igual que en `jeantren`. |
| VI-01…VI-15 (salvo VI-03/06/09) | APLICADO (portado de `jeantren`) | 2026-10-08 | Mismos cambios que en `jeantren/master`; migraciones renumeradas 0333-0336. |
| VI-03, VI-06, VI-09 | DESCARTADO (misma decisión que en `jeantren`) | 2026-10-08 | Riesgos aceptados descritos en §2. |
| SEG-02, SEG-03, SEG-06, SEG-08, SEG-11 | APLICADO (portado) | 2026-10-08 | SEG-06 también en las 2 vistas de dispositivos. |
| SEG-07, SEG-09, SEG-10, AUT-01, AUT-02 | DESCARTADO (misma decisión) | 2026-10-08 | |
| BP-01…BP-06 | APLICADO / PARCIAL (portado) | 2026-10-08 | Ver §2. |
| REN-01, REN-02, REN-04 | APLICADO (portado) | 2026-10-08 | |
| SEG-01, REN-03 | NO APLICA | 2026-10-08 | Ya estaba correcto / es de Heroku. |
| SEG-04, SEG-05, AUT-03 | DESCARTADO / DESCARTADO / POSPUESTO | 2026-10-18 | Dependen del despliegue (PC local); ver BF-06 (descartado) y BF-07 (pospuesto). |
| BF-01 | APLICADO (opción A) | 2026-10-18 | Se quitó `email` de la vista de clientes (crear/editar), de la plantilla (encabezado "Correo" y campo del modal) y de `client/list.js` (columna, carga del modal y `targets` de CI/RIF de `[-5]` a `[-4]`). Anchos: Nombres 25 %, Domicilio 45 %. Sin migración. Sin tests. Prueba manual sugerida: en Clientes crear, editar y borrar un cliente y revisar que la tabla no se desalinee. |
| BF-08 | APLICADO (opción A) | 2026-10-18 | Se borró la copia de `CreditReportPdfView` en `cashMovement/views.py`; `reportCredits` usa ahora la de `credit/views.py` (con `Credit` importado). La plantilla duplicada `cashMovement/reportCredit.html` queda sin uso y no se tocó. Sin migración. Sin tests. El mismo problema existe en `jeantren` y no se tocó allá. Prueba manual sugerida: generar el reporte de créditos de un rango con créditos y confirmar que lista clientes y total. |
| BF-02, BF-03, BF-04, BF-05 | DESCARTADO (módulo eliminado) | 2026-10-18 | Decisión del usuario: se elimina todo el módulo de dispositivos para rehacerlo desde cero, así que estos hallazgos ya no aplican. Al rehacerlo, tener en cuenta lo que describían (permisos por acción, logs y mensajes de error, escape de HTML, defaults de fecha dinámicos y `__str__` que devuelvan texto). |
| Módulo de dispositivos | ELIMINADO | 2026-10-18 | Borrados: vistas `deviceType`/`deviceDiagnostic`, plantillas y JS (`deviceType`, `deviceDiagnostic`), los 3 formularios, los 3 modelos (`DeviceType`, `DeviceDiagnostic`, `DeviceComments`) y las constantes `OPTION_CHOICES`/`OPTION_MOOD`, las rutas (`device_list`, `diagnostic_list`, `diagnostic_pdf`) y los 2 enlaces del menú. Nueva migración **0337_delete_device_models** (las migraciones 0329-0332 se conservan: son historial). **Al ejecutar `migrate` se borran las tablas y sus datos.** Sin tests. |
| BF-06 | DESCARTADO | 2026-10-18 | Decisión del usuario. Riesgos aceptados: `SECRET_KEY` en el código y en el historial de git, `DEBUG=True` por defecto (trazas visibles en la red local), `ALLOWED_HOSTS=["*"]` y clave de base de datos `master/master`. Tampoco se portan SEG-04/SEG-05 de `jeantren`. |
| BF-07 | POSPUESTO | 2026-10-18 | Decisión del usuario; hoy **no existe ningún respaldo**. Propuesta lista: script `respaldo/respaldar_adtech.bat` (pg_dump diario fuera del disco del sistema, retención de 30 días, log) + tarea programada con `schtasks` + prueba de restauración. Datos que faltan: versión/ruta de PostgreSQL, destino (otra unidad y/o nube) y hora. **Mínimo indispensable: respaldo manual con `pg_dump` antes de ejecutar `migrate` (la 0337 borra tablas).** |
| BF-09 | APLICADO | 2026-10-18 | Se quitaron los 3 `print` de `dashboard/views.py`; los dos de error ahora usan `logger.exception`. Sin migración. Sin tests. Prueba manual: abrir el inicio y las gráficas. |

---

## 5. Antes de desplegar lo aplicado

1. **Migraciones** en este orden, con el despliegue (las pantallas de ventas fallarán si el código nuevo corre sin ellas): `0333_alter_detsale_quantity`, `0334_sale_cancellation_fields`, `0335_dynamic_date_defaults`, `0336_add_indexes` (mejor sin ventas activas) y `0337_delete_device_models` (**borra las tablas del módulo de dispositivos y todos sus datos: diagnósticos, observaciones y tipos**; exportar antes lo que se quiera conservar). Comando: `python manage.py migrate`. Se escribieron a mano; si `makemigrations --check` detecta diferencias, avisar. Hacer **respaldo de la base `adtech` antes** (ver BF-07).
2. **Permisos de grupos** en `/interno/` → Grupos (SEG-03): el grupo de vendedores necesita `add_sale`, `change_sale` (anular), `add_cashmovement`, `add_client`, `change_credit`, `add_debt`, `change_debt`, `delete_debt`, `delete_budget`, según lo que deba hacer.
3. **Reiniciar** el servicio (`IniciarSistema.vbs`) para cargar el código nuevo.

### Pruebas manuales sugeridas
- **Ventas:** contado y crédito (stock descontado, factura consecutiva), anulación con motivo (stock devuelto una sola vez), stock insuficiente, sin tasa del dólar.
- **Inventario:** cambiar la tasa con ventas en curso (stock intacto), editar un producto solo cambiando precio, entrada de mercancía, intentar stock negativo.
- **Crédito y cuentas por pagar:** abono, eliminar abono (una sola vez), "marcar todo como pagado".
- **Seguridad:** `/panel/ventas/registrar/` sin sesión → login; usuario de ventas sin menú "Usuarios"; **una acción de escritura en cada pantalla** (CSRF, SEG-06).
- **PDFs y reportes:** factura, reporte de ventas, por productos, inventario, créditos (ver BF-08), cuentas por pagar.
