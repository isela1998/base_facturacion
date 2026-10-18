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
| 1. Base | **E1** Catálogos | App `workshop`; tipos de equipo, elementos de revisión, técnicos, estados; datos iniciales; pantallas y menú | **En prueba** |
| | **E2** Reglas de transición | Tabla editable y su pantalla | Pendiente |
| 2. Recepción | **E3** Recepción del equipo | Ingreso, formulario por tipo, equipos anteriores, historial inicial | Pendiente |
| | **E4** Comprobante de recepción | PDF | Pendiente |
| | **E5** Listado y ficha | Filtros y ficha con historial | Pendiente |
| 3. Estados | **E6** Cambio de estado | Opciones válidas, validación en servidor, historial (todo menos la entrega) | Pendiente |
| 4. Presupuesto y factura | **E7** Presupuesto del equipo | Crear desde la ficha, vinculado a cliente y equipo, PDF | Pendiente |
| | **E8** Editar presupuesto | Función global con sus bloqueos (**toca código existente**) | Pendiente |
| | **E9** Facturar desde el presupuesto | Botón, precios del presupuesto, vínculo atómico (**toca `addSale`**) | Pendiente |
| 5. Entrega | **E10** Entrega | Resultado, regla de factura, nota de entrega PDF | Pendiente |
| 6. Reportes | **E11** Ventas del taller | Filtro de origen, dos reportes de ventas y dos de productos (**toca ventas**) | Pendiente |
| | **E12** Créditos del taller | Filtros y dos reportes de créditos (**toca créditos**) | Pendiente |
| 7. Cierre | **E13** Permisos y revisión final | Permisos abiertos, revisión con criterios de la auditoría, guía de despliegue | Pendiente |

## E1 — Catálogos (esta etapa)
- Tablas nuevas: `workshop_checkitem`, `workshop_equipmenttype` (+ relación con elementos), `workshop_equipmentstatus`, `workshop_technician`. Migraciones `workshop.0001_initial` y `workshop.0002_initial_data` (tipos, estados y elementos acordados).
- Pantallas en `/taller/`: `tipos-equipo/`, `elementos-revision/`, `tecnicos/`, `estados/`. Los catálogos no se borran: se **desactivan**. Los estados son fijos (solo se renombran o desactivan) porque la lógica se apoya en su `code`.
- Datos iniciales — Computadora de mesa y Laptop: Memoria RAM, Disco duro, Fuente de poder, Placa, ¿Enciende?, ¿Da video?, ¿Inicia el sistema operativo?. Impresora: Fuente de poder, Placa, ¿Enciende?, ¿Imprime?. Otro: ¿Enciende?.
- No toca ninguna tabla ni pantalla existente salvo el menú lateral (sección TALLER), `INSTALLED_APPS` y las rutas.
