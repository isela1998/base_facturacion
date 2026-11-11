# Módulo de taller (control de equipos) — base_facturacion

Documento de seguimiento. Se actualiza al cerrar cada etapa. Reemplaza al módulo de dispositivos que se eliminó (ver `AUDITORIA.md`).

## Forma de trabajo
- Una rama por etapa (`taller/eNN-...`) desde `master` actualizado, con su PR en borrador.
- Se prueba en local; si está bien, se fusiona a `master` y se pasa a la siguiente etapa.
- Sin tests automáticos en el repositorio (decisión heredada). Las pruebas las hace el usuario manualmente.
- Respaldos: el usuario ya hizo uno general y pidió no recordarlos.
- Código nuevo en la app `mf/workshop` (etiqueta `workshop`). Las tablas `Client`, `Product`, `Budget` y `Sale` **no se modifican**: las tablas nuevas apuntan a ellas.

## Decisiones de negocio
- **Clientes:** se reutiliza `Client` y su proceso tal cual (mismos campos obligatorios).
- **Productos y mano de obra:** son `Product`. La mano de obra tiene stock ficticio alto; los repuestos sin stock se ajustan a mano, de forma temporal. No se toca.
- **Presupuesto:** reutiliza `Budget`/`DetBudget`; no descuenta stock (solo la factura). Un presupuesto por equipo. Se puede editar (función global) salvo que el equipo esté entregado o que el presupuesto tenga una factura vinculada no anulada. Si la factura se anula, vuelve a poder editarse y facturarse. Si el equipo ya está entregado, gana "entregado".
- **Factura:** se genera desde el módulo de presupuestos (botón "Facturar"). Usa los **precios del presupuesto**; si el precio actual de un producto cambió, se avisa en esa línea. El total en Bs usa la tasa del día. El vínculo presupuesto–venta se crea en la misma transacción de la venta y se impide facturar dos veces. "Facturado" se calcula (venta vinculada con estado distinto de anulada), no se guarda.
- **Ventas del taller:** una venta es del taller si está vinculada a un presupuesto que pertenece a un equipo. Se filtra por origen y los reportes se separan.
- **Diagnóstico gratis.** Si el cliente no acepta el presupuesto, no se cobra nada.
- **Entrega:** resultado obligatorio. «Reparado» exige factura vinculada del mismo cliente y no anulada. Los otros resultados no. Cuatro resultados: reparado, presupuesto no aceptado, no se pudo reparar, retirado sin diagnóstico.
- **Estados:** 8 estados; «Entregado al cliente» es final y lleva el resultado aparte. Las transiciones permitidas están en una **tabla editable**.
- **Historial:** cada cambio guarda estado anterior, estado nuevo, resultado (si aplica), comentario, usuario y fecha y hora (automática).
- **Técnicos:** catálogo propio, asociado a cada equipo.
- **Componentes y condiciones por tipo de equipo:** lista configurable. Estados de un componente: Bueno, Dañado, No revisado, No tiene.
- **Equipos anteriores del cliente:** salen de sus ingresos anteriores (tipo, marca, modelo); al elegir uno se precargan los datos. No hay serial.
- **Permisos:** abiertos. Cualquier usuario con sesión tiene acceso completo al módulo (`WorkshopAccessMixin` es el único sitio a cambiar para restringir). No se ofrece borrar el historial de estados.
- **PDF:** el sistema solo genera el PDF (recepción, presupuesto, nota de entrega); el usuario los envía. La nota de entrega y el comprobante de recepción usan el `id` del ingreso como número.

### Transiciones de estado acordadas
| Estado actual | Puede pasar a |
|---|---|
| Ingresado (por defecto) | Diagnosticado · Entregado (retirado sin diagnóstico) |
| Diagnosticado | Presupuesto enviado al cliente |
| Presupuesto enviado al cliente | En cola de reparación · Listo para entregar |
| En cola de reparación | En espera de repuesto · En proceso de reparación |
| En espera de repuesto | En proceso de reparación |
| En proceso de reparación | En espera de repuesto · Listo para entregar |
| Listo para entregar | Entregado (reparado / presupuesto no aceptado / no se pudo reparar) |
| Entregado al cliente | — (cerrado) |

### Reportes (etapas E11 y E12)
- Reporte de ventas: "Generar reporte de ventas" (todas **menos** el taller) y "Generar reporte de ventas del taller" (solo taller). Los movimientos de caja manuales solo van en el general.
- Reporte de productos: también en dos (general y del taller).
- Créditos: se vuelve a habilitar el botón de reporte (hoy está comentado en `credit/list.html`), con dos botones y dos filtros en pantalla (general y taller). Un equipo reparado puede facturarse a crédito y recibir abonos; los abonos de ventas del taller van en el reporte del taller.

## Etapas
| Grupo | Etapa | Contenido | Estado |
|---|---|---|---|
| 1. Base | **E1** Catálogos | App `workshop`; tipos de equipo, elementos de revisión, técnicos, estados; datos iniciales; pantallas y menú | **Fusionada** (PR #2) |
| | **E2** Reglas de transición | Tabla editable y su pantalla | **En prueba** |
| 2. Recepción | **E3** Recepción del equipo | Ingreso, formulario por tipo, equipos anteriores, historial inicial | Pendiente |
| | **E4** Comprobante de recepción | PDF | **Fusionada** (PR #5) |
| | **E5** Listado | Listado con tarjetas, filtros y acciones (ver «Referencia de diseño»); la ficha básica ya viene de la E3 | **Fusionada** (PR #6) |
| 3. Estados | **E6** Cambio de estado | Opciones válidas, validación en servidor, historial (todo menos la entrega) | **Fusionada** (PR #7) |
| 4. Presupuesto y factura | **E7** Presupuesto del equipo | Crear desde la ficha, vinculado a cliente y equipo, PDF | **Fusionada** (PR #8) |
| | **E8** Editar presupuesto | Función global con sus bloqueos (**toca código existente**) | **Fusionada** (PR #9) |
| | **E9** Facturar desde el presupuesto | Botón, precios del presupuesto, vínculo atómico (**toca `addSale`**) | **Fusionada** (PR #10) |
| 5. Entrega | **E10** Entrega | Resultado, regla de factura, nota de entrega PDF | **Fusionada** (PR #11) |
| 6. Reportes | **E11** Ventas del taller | Filtro de origen, dos reportes de ventas y dos de productos (**toca ventas**) | **Fusionada** (PR #12) |
| | **E12** Créditos del taller | Filtros y dos reportes de créditos (**toca créditos**) | **Fusionada** (PR #13) |
| 7. Cierre | **E13** Permisos y revisión final | Permisos abiertos, revisión con criterios de la auditoría, guía de despliegue | **En prueba** |

## E1 — Catálogos (esta etapa)
- Tablas nuevas: `workshop_checkitem`, `workshop_equipmenttype` (+ relación con elementos), `workshop_equipmentstatus`, `workshop_technician`. Migraciones `workshop.0001_initial` y `workshop.0002_initial_data` (tipos, estados y elementos acordados).
- Pantallas en `/taller/`: `tipos-equipo/`, `elementos-revision/`, `tecnicos/`, `estados/`. Los catálogos no se borran: se **desactivan**. Los estados son fijos (solo se renombran o desactivan) porque la lógica se apoya en su `code`.
- Datos iniciales — Computadora de mesa y Laptop: Memoria RAM, Disco duro, Fuente de poder, Placa, ¿Enciende?, ¿Da video?, ¿Inicia el sistema operativo?. Impresora: Fuente de poder, Placa, ¿Enciende?, ¿Imprime?. Otro: ¿Enciende?.
- No toca ninguna tabla ni pantalla existente salvo el menú lateral (sección TALLER), `INSTALLED_APPS` y las rutas.

## E2 — Reglas de transición
- Tabla nueva `workshop_equipmentstatustransition` (estado actual, siguiente estado, resultado de la entrega, activa). Migraciones `0003` (esquema) y `0004` (las 13 reglas acordadas).
- Pantalla `/taller/transiciones/` (menú TALLER → Reglas de transición): alta, edición y activar/desactivar.
- Validaciones: el estado actual y el siguiente no pueden ser iguales; un estado final no puede tener salidas; si el destino es «Entregado al cliente» el resultado es obligatorio; si no lo es, no se admite resultado; no se repiten reglas.
- `mf/workshop/services.py::allowed_transitions(estado)` devuelve las reglas vigentes (activas y con ambos estados activos). Es la única fuente de verdad que usarán la pantalla y el servidor en la E6.
- Los catálogos muestran 25 filas por página.

## Referencia de diseño del listado de equipos (E5)
Imagen: `docs/taller/referencia_listado_equipos.png` (maqueta aportada por el usuario). Se construye con la misma estructura, adaptada al estilo del sistema (AdminLTE).
- **Cuatro tarjetas de resumen:** Ingresados, En reparación, Listos para entregar y Entregados en el mes.
- **Filtros:** Desde, Hasta, Estado (por defecto «Todos los estados»), Cliente (nombre o cédula), botones **Buscar** y **Limpiar filtros**, y el botón **Registrar equipo**.
- **Tabla «Listado de Equipos Recibidos»** con contador de registros. Columnas: N° recepción, Fecha ingreso, Cliente (nombre y cédula debajo, p. ej. V-17.333.444), Tipo, Marca / Modelo, Falla reportada (texto recortado), Estado (etiqueta de color) y Acciones.
- **Acciones por fila:** ver detalle (ficha con historial), imprimir (comprobante de recepción) y cambiar estado.
- **Por definir antes de construirla:**
- **Decidido:** el N° de recepción es el `id` del ingreso (no el código alfanumérico de la maqueta). Tarjetas: **Ingresados** = equipos hoy en estado Ingresado; **En reparación** = en cola + en proceso + en espera de repuesto; **Listos para entregar** = en estado Listo para entregar; **Entregados en el mes** = entregados con fecha de entrega en el mes en curso.

## E3 — Recepción del equipo
- Tablas nuevas: `workshop_receivedequipment` (el ingreso; su `id` es el N° de recepción), `workshop_receivedequipmentcheck` (respuesta a cada elemento de revisión, con copia de la descripción) y `workshop_equipmentstatushistory` (historial, solo se agrega). Migración `0005`.
- Pantalla **TALLER → Registrar equipo** (`/taller/recepcion/`): 1) buscar cliente por cédula o nombre, o registrarlo con los **mismos campos y obligatorios** que el módulo de Clientes (`ClientForm`); 2) datos del equipo, con selector de **equipos anteriores** del cliente que precarga tipo, marca, modelo y características; 3) revisión **según el tipo** (componentes con 4 estados, «No revisado» por defecto; condiciones Sí/No sin respuesta preseleccionada).
- Reglas en `mf/workshop/reception.py` (independientes de la pantalla): campos obligatorios, fecha de ingreso no futura, tipo y técnico activos, todos los elementos del tipo respondidos. Se guarda todo en **una transacción** (equipo + respuestas + primera línea de historial «Ingresado»); si algo falla no queda nada.
- **Sin duplicados:** cada pantalla genera un token; si el navegador reenvía la misma petición (doble clic, red lenta) se devuelve el ingreso ya guardado.
- **Ficha básica** del equipo (`/taller/equipos/<id>/`): cliente, equipo, falla, accesorios, observaciones, revisión e historial. Todo se muestra escapado. El comprobante en PDF llega en la E4.
- No modifica `Client` ni ninguna pantalla existente (usa el formulario de cliente tal cual).

## E4 — Comprobante de recepción (PDF)
- Ruta `/taller/equipos/<id>/comprobante/` (PDF, tamaño carta). Sin cambios en la base de datos: no hay migración.
- Contenido: logo y datos de la empresa, «Comprobante de recepción de equipo N° <id>», fecha de ingreso, estado, cliente, equipo, falla reportada, accesorios, componentes con su estado, condiciones de ingreso y líneas de firma (cliente / recibido por). **No imprime las observaciones internas.**
- Botones: al registrar un equipo la ficha muestra un aviso verde con **«Imprimir comprobante de recepción»**; la ficha normal tiene el botón «Comprobante de recepción».
- El logo se lee del disco (`media/img/logo/logo.png`), no por HTTP; si el archivo no existe, el PDF se genera igual sin logo. Si falla la generación, se vuelve a la ficha con un aviso (nunca una pantalla en blanco).
- Nota técnica: el `resolve_pdf_uri` compartido no sabe resolver rutas `/media/...`; este PDF usa su propio resolvedor, limitado a `MEDIA_ROOT`. No se modificó la función compartida.
- **Textos largos sin espacios:** xhtml2pdf solo corta líneas en los espacios y no soporta `word-wrap`; un texto pegado sin espacios se salía de la hoja. El filtro `softwrap` (`mf/workshop/templatetags/workshop_extras.py`) parte las «palabras» de más de N caracteres (20 a 55 según el ancho de cada recuadro) insertando un espacio. Las palabras normales no se tocan. La ficha en pantalla usa CSS (`overflow-wrap`).
- Mientras no exista el listado (E5), una ficha anterior se abre por su dirección: `/taller/equipos/<N° de recepción>/`.

## E5 — Listado de equipos recibidos
- Pantalla **TALLER → Equipos recibidos** (`/taller/equipos/`), construida según la maqueta (`docs/taller/referencia_listado_equipos.png`). Sin migraciones.
- **Tarjetas** (sobre todos los equipos, sin filtros): Ingresados; En reparación (= en cola + en proceso + en espera de repuesto); Listos para entregar; Entregados en el mes (por fecha de entrega, mes calendario en curso).
- **Filtros:** Desde / Hasta (fecha de ingreso, en hora local, ambos días incluidos), Estado y Cliente (nombre o cédula, con o sin puntos y letra). Botones **Buscar**, **Limpiar filtros** y **Registrar equipo**.
- **Tabla** con contador «N registro(s)», más reciente primero (por fecha de ingreso). Columnas: N° de recepción (el `id`), fecha, cliente con su cédula formateada (`V-17.333.444`), tipo, marca/modelo, falla (recortada con «…», completa al pasar el cursor), estado con color y acciones: **ver detalle** (ficha) e **imprimir comprobante** (PDF en pestaña nueva).
- Se muestran como máximo los 1000 equipos más recientes que coincidan (con aviso); para ver otros hay que filtrar.
- La acción «cambiar estado» de la maqueta se agrega en la **E6**.
- Búsquedas de cliente (listado y recepción): también prueban el texto en mayúsculas, porque los nombres se guardan en mayúsculas y algunas bases no ignoran mayúsculas en letras con acento.
- La ficha tiene el botón «Volver al listado».

## E6 — Cambio de estado
- Sin migraciones. Botón rojo **«Cambiar estado»** en cada fila del listado y en la ficha del equipo (diálogo compartido).
- El diálogo solo ofrece los cambios que permiten las **reglas de transición vigentes** (`allowed_transitions`: reglas activas con ambos estados activos), **sin las entregas**: «Entregado al cliente» (con su resultado, nota de entrega y la regla de la factura) se registra con la acción «Entregar» de la **E10**. Mientras tanto, un equipo en «Listo para entregar» (o «Ingresado» con retiro sin diagnóstico) no tiene la entrega disponible.
- Campos: nuevo estado (obligatorio), técnico asignado (opcional; precargado con el actual) y comentario (opcional, máx. 1000 caracteres).
- **El servidor valida todo otra vez** (`mf/workshop/status_change.py`): bloquea la fila del equipo, comprueba que el estado que el usuario vio siga siendo el actual (si otra persona o pestaña ya lo cambió, avisa y no pisa nada; también cubre el doble clic), comprueba la regla, rechaza las entregas y guarda el estado y la línea de historial en **una sola transacción** (si falla el historial no cambia ni el estado ni el técnico).
- Historial: cada línea guarda estado anterior, estado nuevo, comentario, usuario y fecha y hora automáticas. Si cambia el técnico se anota en la misma línea («Técnico: sin asignar → Nombre»).
- El comentario se muestra siempre escapado (HTML como texto).

## E7 — Presupuesto del equipo
- Migración `workshop/0006`: tabla `EquipmentBudget` (equipo ↔ `Budget`, uno a uno; el presupuesto es `PROTECT`, así que no se puede borrar desde «Presupuestos» mientras pertenezca a un equipo). `Budget`/`DetBudget` no se modifican.
- Botón **«Presupuesto»** en la ficha → `/taller/equipos/<id>/presupuesto/`. Sin presupuesto: se arma ahí (buscador de productos y servicios por nombre, marca o código; cantidad con hasta 2 decimales; descuento). Con presupuesto: se muestra y se imprime.
- Lógica en `mf/workshop/budget.py`: el **servidor** toma el precio de cada producto (no confía en el navegador), usa la tasa del día (si no está configurada avisa), numera con el mismo candado y la misma serie que los presupuestos de ventas y guarda cabecera, líneas y vínculo en **una sola transacción**. Bloquea la fila del equipo: dos clics no crean dos presupuestos. No descuenta stock y no cambia el estado del equipo.
- Rechaza: sin líneas, cantidad ≤ 0 / > 9999 / más de 2 decimales, producto repetido, inexistente o desactivado, más de 50 líneas, descuento negativo o mayor que el subtotal, equipo ya entregado o que ya tiene presupuesto.
- Cliente del presupuesto = cliente del equipo. La nota del presupuesto lleva «Equipo N° …: tipo marca modelo».
- PDF propio del taller (`.../presupuesto/pdf/`, acceso abierto como el resto del módulo) con la misma plantilla de los presupuestos de ventas. A esa plantilla solo se le agregó que muestre la **nota** en «Observaciones» (también aparece en los presupuestos de ventas que tengan nota).
- Editar el presupuesto llega en la **E8**; facturarlo, en la **E9**.

## E8 — Editar presupuesto
- Sin migraciones. Función **global**: sirve para cualquier presupuesto (del taller o de ventas). Pantalla `/taller/presupuestos/<id>/editar/`; botón **«Editar presupuesto»** en la pantalla del presupuesto del equipo y botón **Editar** (azul) en cada fila del listado general de presupuestos (`budget/js/list.js`, único cambio en código existente).
- Se pueden cambiar líneas (agregar, quitar, cantidades) y descuento. **Las líneas que ya estaban conservan su precio acordado** aunque el producto haya cambiado de precio; los productos nuevos toman el precio actual. Número, cliente, fecha y tasa no cambian. Un producto que ya estaba y luego se desactivó se conserva; uno nuevo desactivado se rechaza.
- **Bloqueos** (`edit_block_reason` en `mf/workshop/budget.py`, única fuente): equipo ya entregado (gana sobre todo). La regla «factura vinculada no anulada» se agrega en la **E9**, cuando exista el vínculo presupuesto–venta; el hueco ya está en esa función. La pantalla muestra el motivo con un candado y el servidor lo vuelve a comprobar.
- **Si cambió mientras se editaba:** la pantalla recibe una huella del contenido (`signature`); si otra persona o pestaña lo modificó antes, se avisa y no se pisa nada. Todo en una transacción, con el presupuesto bloqueado.
- **Permisos:** los presupuestos de un equipo siguen la regla abierta del taller; los de ventas exigen el permiso `change_budget` del grupo (o ser superusuario), igual que el resto del sistema. Sin permiso: error 403.
- Se registra en el log quién editó y los totales antes/después (no hay tabla de historial de presupuestos).
- No toca el stock (solo la factura lo descuenta).

## E9 — Facturar desde el presupuesto
- Migración `workshop/0007`: tabla `BudgetSale` (presupuesto ↔ venta). La venta es única por vínculo; un presupuesto puede tener varios vínculos a lo largo del tiempo (si se anula la factura se vuelve a facturar), pero **solo uno vigente** (venta no anulada). «Facturado» no se guarda: se calcula (`invoicing.active_link`).
- **Dónde se factura:** botón verde **Facturar** en el listado de presupuestos y en la pantalla del presupuesto del equipo. Abre la pantalla de venta de siempre con `?presupuesto=<id>` (`/panel/ventas/registrar/`). Aplica a cualquier presupuesto (global), con el permiso `add_sale` como siempre.
- **Pantalla de venta en modo presupuesto:** cliente, líneas, cantidades, precios y descuento vienen del presupuesto y no se pueden cambiar (se cambian editando el presupuesto, E8); solo se elige el método de pago (contado o crédito). Aviso con los productos que **cambiaron de precio** (se factura al precio del presupuesto; la línea lleva una nota roja) y aviso de **stock insuficiente** (deshabilita «Registrar venta»; hay que ajustar el stock a mano, como se acordó). Al terminar vuelve al listado de presupuestos.
- **Servidor (`addSale`, único cambio en lógica existente):** si llega `budget_id`, dentro de la **misma transacción** de la venta: bloquea el presupuesto, comprueba que no tenga factura vigente, **ignora** cliente/productos/total que mande el navegador y usa los del presupuesto, factura cada línea al **precio del presupuesto**, crea el vínculo y descuenta el stock. Si algo falla (stock, producto desactivado, cliente distinto…) no queda nada guardado. Dos facturaciones simultáneas del mismo presupuesto: solo una se registra (comprobado en PostgreSQL con dos hilos). Total en Bs con la tasa del día.
- **Sin presupuesto, la venta funciona exactamente igual que antes** (precio actual del producto, totales del navegador).
- **Bloqueos de la E8 completados:** un presupuesto con factura vigente no se edita (el equipo entregado sigue ganando como motivo) ni se puede borrar. Al **anular la factura** (flujo existente, repone stock) el presupuesto vuelve a poder editarse y facturarse.
- Se puede facturar aunque el equipo ya esté entregado (no se bloqueó: la regla de la E10 exige la factura para «Reparado», pero no impide facturar después).
- Cambios en código existente: `addSale` y `SaleCreateView` (modo presupuesto), `sale/create.html`, `sale/js/form.js` (líneas fijas, nota de precio, redirección), listado de presupuestos (`budget/views.py`, `budget/js/list.js`: factura vigente y botón Facturar).

## E10 — Entrega del equipo
- Sin migraciones. Botón amarillo **Entregar** (icono de apretón de manos) en el listado y en la ficha, solo cuando existe una regla de entrega vigente desde el estado actual (`delivery.delivery_rules`: reglas de transición activas cuyo destino es el estado final «Entregado» y que traen su resultado). Con eso, el listado de reglas sigue siendo la única fuente: desde «Listo para entregar» se ofrecen Reparado / Presupuesto no aceptado / No se pudo reparar, y desde «Ingresado» Retirado sin diagnóstico (si se desactiva una regla, deja de ofrecerse y el servidor la rechaza).
- Diálogo: resultado (obligatorio), recordatorio de los **accesorios con los que ingresó** (para devolverlos), comentario opcional (máx. 1000) y aviso de que la entrega es definitiva. Para «Reparado» muestra de antemano si la factura se cumple (verde con el N° de factura / roja con el motivo) y deshabilita el botón si no.
- **Regla de «Reparado»** (`delivery.invoice_status`, comprobada otra vez en el servidor): el equipo debe tener presupuesto, ese presupuesto una **factura vigente (no anulada)** y la factura debe ser **del mismo cliente** del equipo. Los otros resultados no exigen factura (aunque exista una).
- **Servidor** (`delivery.deliver`): una sola transacción; bloquea solo la fila del equipo, comprueba que el estado que el usuario vio siga siendo el actual (si otra persona o pestaña cambió algo, avisa y no pisa) y que la regla exista; guarda estado final, resultado y **fecha de entrega**, y una línea de historial con estado anterior, estado nuevo, resultado, comentario (+ «Factura N° …» si fue reparado), usuario y fecha automática. Dos entregas simultáneas: solo una se registra (comprobado con dos hilos en PostgreSQL). Un equipo entregado queda cerrado: no admite cambio de estado, presupuesto nuevo ni edición.
- **Nota de entrega (PDF, tamaño carta)** `/taller/equipos/<id>/nota-entrega/` (número = id del ingreso), solo para equipos entregados: cliente, equipo, fechas, resultado, falla reportada, accesorios que se devuelven, presupuesto y factura vigente (si la hay), observaciones de la entrega y firmas (cliente / quien entrega). Se abre sola en una pestaña nueva al registrar la entrega; también hay un botón **Nota de entrega** en la ficha y en cada fila entregada del listado. Textos largos sin espacios se parten (`softwrap`).
- La ficha muestra «Entregado el … · Resultado: …». La tarjeta «Entregados en el mes» del listado ya cuenta las entregas.
- Los mensajes del cambio de estado que anunciaban esta etapa ahora apuntan al botón «Entregar».
- **Pendiente de decisión (no se tocó):** si después de entregar como «Reparado» se **anula** la factura desde Ventas, el equipo sigue entregado (la nota de entrega dice «Sin factura vigente»). Bloquear esa anulación afectaría el flujo existente de ventas.

## E11 — Ventas del taller y reportes separados
- Migración `workshop/0008`: tabla `WorkshopCredit` (marca una deuda `Credit` como del taller). **Decisión del usuario: deuda aparte para el taller.** Un cliente puede tener una deuda general y, aparte, una del taller; los abonos se registran sobre una u otra, así que cada reporte sale exacto. Las deudas que no están marcadas son generales (todas las existentes siguen igual).
- **Origen de una venta:** es del taller si está vinculada a un presupuesto que pertenece a un equipo (`mf/workshop/origin.py`, única fuente). Origen de una deuda: marcada en `WorkshopCredit`.
- **`addSale` (crédito):** al facturar a crédito un presupuesto de equipo se usa (o se crea) la deuda **del taller** del cliente; cualquier otra venta a crédito sigue usando la deuda **general**. Anular una venta a crédito del taller descuenta de su propia deuda (por el flujo existente).
- **Listado de ventas:** selector **Origen** (Todas / Generales / Del taller) junto a las fechas y marca **«Taller»** al lado del número de factura.
- **Reportes** (`SalesPdfView`, el mismo código con un parámetro de origen): `ventas/reporte/pdf/1` ventas generales (sin el taller) · `2` productos generales · **`3` ventas del taller · `4` productos del taller**. Cuatro botones en el listado de ventas (los del taller en amarillo). Cada reporte filtra ventas, abonos (por la deuda a la que se abonó), descuentos, tipos de venta y conciliación por método de pago. Los **movimientos de caja manuales solo van en el general** (el del taller lo indica con una nota). Los títulos del taller dicen «DEL TALLER». Un tipo de reporte no válido vuelve al listado.
- **Listado de créditos:** la deuda del taller lleva la marca «Taller» junto al cliente (los filtros y los reportes de créditos, con sus dos botones, llegan en la **E12**).
- Cambios en código existente: `addSale` (qué deuda usar), `SaleListView` (filtro y marca), `SalesPdfView` (origen), plantillas `sale/list.html`, `sale/reportSales.html`, `sale/reportProducts.html`, `sale/js/list.js`, `credit/views.py` y `credit/js/list.js` (marca).
- Sin cambios (a propósito): el tablero de inicio y el margen de ganancia siguen contando todas las ventas juntas.

## E12 — Créditos del taller
- Sin migraciones (la deuda aparte del taller se creó en la E11).
- **Filtro de origen** en la pantalla de créditos (Todas / Generales / Del taller) junto a «Todas las fechas» e «Incluir pagados». Un cliente con deuda general y deuda del taller aparece en dos filas; la del taller lleva la marca «Taller». El modal de abono dice **«(deuda del taller)»** cuando corresponde, y cada abono se aplica a la deuda de la fila elegida (por eso los reportes de ventas separan bien los abonos).
- **Dos botones de reporte** (se volvió a habilitar el que estaba comentado): «Generar reporte de ventas a crédito» (general) y «Generar reporte de créditos del taller». Rutas `ventas/creditos/reporte/pdf/<general|taller>/<desde>/<hasta>/` (la ruta antigua sin origen sigue funcionando como general). El reporte respeta **«Incluir pagados»** (sin marcar, solo deudas con saldo, igual que la pantalla) y **«Todas las fechas»** (título «TODAS LAS FECHAS»). El del taller dice «DEL TALLER». Un origen no válido vuelve al listado.
- Cambios en código existente: `credit/views.py` (filtro y reporte por origen), `crud/urls.py` (ruta nueva), `credit/list.html`, `credit/reportCredit.html`, `credit/js/list.js`.

## E13 — Revisión final y despliegue
- **Guía de despliegue:** `docs/taller/DESPLIEGUE.md` (pasos en la PC con Windows, revisión posterior, permisos, límites conocidos y cómo volver atrás).
- **Comando de verificación** `python manage.py taller_verificar` (solo lectura): ERRORES (datos que no deberían existir: equipo entregado sin resultado o fecha, resultado en un equipo no entregado, dos facturas vigentes de un mismo presupuesto, historial que no coincide con el estado, equipos sin historial, ventas del taller en una deuda general o al revés, deudas con saldo negativo, más de una deuda del taller por cliente) y AVISOS (equipo entregado como «Reparado» cuya factura se anuló después; ventas del taller anuladas sin motivo). Código de salida 1 si hay errores.
- **Permisos:** abiertos en todo el módulo (`WorkshopAccessMixin`); lo que toca ventas/créditos/presupuestos conserva sus permisos (ver la guía §4). Comprobado: sin sesión, **todas** las rutas del taller (GET y POST) redirigen al acceso; con sesión, ninguna acción desconocida produce error 500; un POST sin token CSRF se rechaza en estado, entrega y edición de presupuestos.
- **Revisión con los criterios de la auditoría** (sobre `mf/workshop` y los cambios en ventas/créditos/presupuestos):
  - *Integridad y concurrencia (VI):* cada operación que cambia datos va en una sola transacción y bloquea solo lo necesario (equipo, presupuesto), **sin joins en los bloqueos** (PostgreSQL no permite `FOR UPDATE` sobre el lado nulable de un join; error que apareció en la E6). Factura, entrega, edición y cambio de estado comprobados con dos hilos reales en PostgreSQL. Importes con `Decimal`; cantidades validadas (>0, máximo, decimales); descuento ≤ subtotal; tasa del dólar obligatoria (REN-04).
  - *Seguridad (SEG):* sin `csrf_exempt`; sin `|safe`/`mark_safe` salvo el JSON del carrito de venta, ya escapado (`<`, `>`, `&`); el JS escapa todo texto del usuario; los PDF escapan y parten textos largos; el servidor no confía en el navegador para precios, líneas ni cliente al facturar un presupuesto.
  - *Buenas prácticas (BP):* ningún `except` desnudo ni `print`; todos los `except Exception` registran con `log_error` y muestran un mensaje claro (`UserError`/`error_message`); defaults de fecha dinámicos; `__str__` devuelven texto; los PDF avisan si fallan.
  - *Rendimiento (REN):* el listado de equipos hace 3 consultas con 31 o con 151 equipos; la ficha 11; `select_related`/`prefetch` en listados y reportes.
- **Actualización de una base antigua:** probado en PostgreSQL partiendo de una base en `crud 0337` con ventas, una deuda a crédito y un presupuesto: se aplican `workshop 0001–0008`, los datos antiguos quedan intactos y como «generales», y venta, abono, reportes y presupuesto siguen funcionando.
- **Sin cambios (decisión de la auditoría):** sin tests automáticos en el repositorio; `DEBUG`/`SECRET_KEY` y respaldos como estaban (BF-06 descartado, BF-07 pospuesto).
- **Pendiente de decisión:** qué hacer si se anula la factura de un equipo ya entregado como «Reparado» (hoy: se permite y `taller_verificar` lo avisa).
