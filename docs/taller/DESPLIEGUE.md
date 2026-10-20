# Guía de despliegue — módulo de taller

Para la PC con Windows donde corre el sistema (`C:\Users\User\Desktop\APPS\base_facturacion`, servido con `waitress` desde `IniciarSistema.vbs`).
Probado: partiendo de una base **anterior al taller** con ventas, créditos y presupuestos, se aplican las 8 migraciones nuevas sin tocar nada existente.

## 1. Qué cambia
- **Migraciones nuevas** (solo crean tablas nuevas, no modifican ninguna tabla existente): `workshop 0001` a `0008`. Siembran los catálogos iniciales (8 estados, tipos de equipo con sus elementos de revisión y las reglas de transición).
- **Sin dependencias nuevas**: `requirements.txt` no cambió.
- Código existente tocado (ya probado): ventas (`addSale`, listado y reportes), presupuestos (editar, facturar), créditos (origen y reportes) y el menú lateral (sección **TALLER**).

## 2. Pasos
1. Cerrar el sistema (cerrar la ventana de `waitress` o terminar el proceso `waitress-serve`).
2. Copia de la base de datos `adtech` antes de migrar.
3. En una ventana de comandos, en la carpeta del proyecto:
   ```
   cd C:\Users\User\Desktop\APPS\base_facturacion
   env\Scripts\activate
   git fetch origin
   git checkout master
   git pull origin master
   set PYTHONPATH=%CD%\app
   python manage.py check
   python manage.py migrate
   python manage.py taller_verificar
   ```
   - `migrate` debe mostrar `Applying workshop.0001 … 0008 … OK`.
   - `taller_verificar` (solo lectura) debe terminar con «Sin errores de coherencia».
4. Solo si `DJANGO_DEBUG=False`: `python manage.py collectstatic --noinput` (con `DEBUG=True`, que es el valor por defecto actual, no hace falta).
5. Iniciar el sistema con `IniciarSistema.vbs`.
6. En cada navegador abierto, recargar con **Ctrl + F5** (los archivos JS nuevos se guardan en caché).

## 3. Revisión después de desplegar (10 minutos)
1. Menú lateral: aparece la sección **TALLER** (Equipos recibidos, Registrar equipo, Tipos de equipo, Elementos de revisión, Técnicos, Estados, Reglas de transición).
2. Crear un técnico (Técnicos) y revisar que los tipos de equipo traen sus componentes y condiciones.
3. Registrar un equipo de prueba → se imprime el comprobante de recepción.
4. Cambiar su estado hasta «Listo para entregar».
5. Crear su presupuesto, editarlo e imprimir el PDF.
6. Facturarlo desde el presupuesto (contado o crédito) y revisar la factura en **Ventas → Listado de ventas** (marca «Taller»).
7. Entregarlo como «Reparado» e imprimir la nota de entrega.
8. Generar los 4 reportes de ventas/productos y los 2 de créditos y comprobar que cada uno trae solo lo suyo.
9. Anular la factura de prueba (flujo normal de ventas) y entonces correr `python manage.py taller_verificar`: debe mostrar un **AVISO** («Reparado sin factura vigente»). Es lo esperado (ver §5).

## 4. Permisos
- Todas las pantallas del módulo de taller son accesibles a **cualquier usuario con sesión** (decisión del negocio). Si algún día se quiere restringir, el único lugar a cambiar es `WorkshopAccessMixin` en `app/mf/workshop/mixins.py`.
- Lo que toca ventas, créditos y presupuestos conserva los permisos del sistema: facturar un presupuesto exige `add_sale`; editar un presupuesto de **ventas** exige `change_budget` (o ser superusuario; los de un equipo siguen la regla abierta del taller); los reportes y listados de créditos exigen `view_credit`/`change_credit`.
- Revisar en **Usuarios → grupos** que quien deba facturar o abonar tenga esos permisos.

## 5. Cosas que conviene saber
- **Deuda aparte del taller:** una venta a crédito de un presupuesto de equipo va a una deuda del taller del cliente; las demás van a su deuda general. Un cliente puede aparecer con dos deudas en **Créditos** (la del taller con la marca «Taller»).
- **Factura anulada después de entregar:** si se anula la factura de un equipo ya entregado como «Reparado», el equipo sigue entregado (sin bloqueo). `taller_verificar` lo señala como AVISO para revisarlo.
- **Tablero de inicio y margen de ganancia** siguen contando todas las ventas juntas (generales y del taller).
- **Catálogos editables:** tipos de equipo, elementos de revisión, técnicos, nombres de estados y reglas de transición se editan desde el menú TALLER; no se borran, se desactivan. Los estados son fijos (se pueden renombrar o desactivar).
- **Verificación periódica:** `python manage.py taller_verificar` (solo lectura) detecta datos incoherentes (equipos entregados sin fecha, dos facturas vigentes del mismo presupuesto, historial que no coincide, deudas con saldo negativo…).

## 6. Si hay que volver atrás
- **Código:** `git checkout <commit anterior>` y reiniciar. Las tablas nuevas quedan sin uso y no estorban (no se modificó ninguna tabla existente).
- **Quitar también las tablas del taller:** `python manage.py migrate workshop zero` (**borra todos los datos del taller**: equipos, presupuestos vinculados, historial, vínculos con facturas y la marca de deudas del taller; las ventas, presupuestos y deudas en sí NO se borran).
