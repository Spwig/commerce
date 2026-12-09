---
title: Gestión de suscripciones de clientes
---

La sección de suscripciones de clientes le brinda una vista completa de todas las suscripciones recurrentes activas, pausadas y canceladas en su tienda. Desde aquí puede supervisar la salud de los pagos, ver los detalles individuales de la suscripción y tomar acciones cuando surjan problemas.

## Visualización de suscripciones de clientes

Navegue hasta **Suscripciones > Suscripciones de clientes** para ver la lista completa de suscripciones de todos los clientes.

![Lista de suscripciones de clientes](/static/core/admin/img/help/managing-subscriptions/subscription-list.webp)

La lista muestra el cliente, el nombre del plan, el estado actual, la fecha de próximo cobro y la cantidad de ciclos de facturación completados de cada suscripción.

### Filtros y búsqueda

Use el panel de filtros en el lado derecho para reducir las suscripciones por:

- **Estado** — Filtrar por Activo, Prueba, Vencido, Pausado, Cancelado o Expirado
- **Plan** — Ver las suscripciones para un plan específico
- **Modo del proveedor** — Nativo (gestionado por Stripe/PayPal) o Respaldo (facturación interna)
- **Primera orden: Nunca pagada** — Suscripciones cuya primera orden no fue pagada o cancelada

Las suscripciones comienzan cuando su primera orden es pagada. Con transferencia bancaria o efectivo, es cuando marca la orden como pagada. Antes de la versión 1.9.1, una suscripción podía comenzar sin pago. Revise las que estén en **Activo** con **Primera orden: Nunca pagada** una vez actualizado. Si el dinero llegó, por ejemplo, mediante transferencia bancaria, marque la orden como pagada. De lo contrario, cancele la suscripción, ya que su próxima renovación se cobrará a la tarjeta guardada del cliente.

Reembolsar o cancelar una orden no finaliza una suscripción que ya haya comenzado. Si debe finalizar, cancele la suscripción también.

Use la barra de búsqueda para encontrar suscripciones por dirección de correo electrónico del cliente.

## Estados de suscripción

Entender cada estado le ayuda a identificar las suscripciones que requieren atención:

| Estado | Qué significa |
|--------|----------------|
| **Prueba** | El cliente está en período de prueba gratuito o con precio reducido |
| **Activo** | La suscripción está sana — los pagos están al día y el acceso está activo |
| **Vencido** | Un intento de pago falló — el sistema está reintentando. El cliente mantiene el acceso durante el período de gracia |
| **Pausado** | La suscripción está suspendida temporalmente — no se efectúan pagos, no hay acceso |
| **Cancelado** | Se ha solicitado la cancelación. El cliente puede tener acceso hasta la fecha de finalización del período |
| **Expirado** | La suscripción ha finalizado por completo — la prueba expiró, se alcanzó el número máximo de ciclos de facturación o el período de cancelación ha finalizado |

Las suscripciones que estén en **Vencido** requieren más atención — si los pagos continúan fallando y el período de gracia finaliza, la suscripción se suspenderá.

## Visualización de los detalles de una suscripción

Haga clic en cualquier suscripción para abrir la vista de detalles. Esto muestra:

### Período de facturación actual

- **Inicio del período actual / Fin del período** — Las fechas de la ventana de facturación activa
- **Fecha del próximo cobro** — Cuándo se intentará el próximo cargo
- **Fecha del último cobro** y **Estado del último cobro** — Resultado del intento de facturación más reciente
- **Cantidad de ciclos de facturación** — Cuántos ciclos de facturación exitosos se han completado

### Información de la suscripción

- **Plan** y **Nivel de precios** — Qué plan y frecuencia de facturación tiene el cliente
- **Producto / Variante** — El producto del catálogo vinculado a esta suscripción (si aplica)
- **Cantidad** — Número de asientos o unidades (para planes basados en cantidad)
- **Token de pago** — El método de pago guardado que se utiliza para la facturación recurrente

### Detalles de la prueba

Si la suscripción está en prueba, la **Fecha de finalización de la prueba** muestra cuándo expira la prueba del cliente y comienza el cobro completo.

### Detalles de cancelación

Para suscripciones canceladas, puede ver:

- **Tipo de cancelación** — Si la cancelación fue inmediata, al final del período, o programada
- **Cancelado a las** — Cuándo se solicitó la cancelación
- **Motivo de la cancelación** — Notas sobre por qué el cliente se canceló (si se registró)
- **Fecha límite de reactivación** — La última fecha en que el cliente puede reactivar sin volver a suscribirse desde cero

### Período de gracia y compromisos

Preserve all markdown formatting, image paths, code blocks, and technical terms.

- **Fecha límite de gracia** — Si un pago falla, esto muestra la fecha límite antes de que el acceso sea suspendido
- **Fecha de finalización del compromiso mínimo** — Para planes con compromisos mínimos, la fecha más temprana para cancelar

## Pausar una suscripción

Una suscripción pausada deja de facturar temporalmente mientras también suspende el acceso. Esto es útil para clientes que desean tomar un descanso sin cancelar por completo.

Para ver suscripciones pausadas, filtre por **Estado: Pausada**. La vista de detalle muestra:

- **Fecha de pausa** — Cuándo comenzó la pausa
- **Motivo de la pausa** — Notas sobre por qué se pausó
- **Fecha de reanudación automática** — Si se establece, la fecha en que la suscripción se reanudará automáticamente en cuanto a la facturación y al acceso

Las suscripciones se reanudan en la fecha de reanudación automática o cuando el cliente active manualmente la suscripción.

## Registros del ciclo de facturación

Cada intento de facturación — exitoso o fallido — se registra en el historial del ciclo de facturación. Navegue a **Suscripciones > Registros del ciclo de facturación** para ver este historial.

![Lista de registros del ciclo de facturación](/static/core/admin/img/help/managing-subscriptions/billing-cycle-log.webp)

### Leer una entrada del registro del ciclo de facturación

Cada entrada del registro registra:

- **Suscripción** — A qué suscripción del cliente pertenece este intento de facturación
- **Número de ciclo** — Ciclo de facturación secuencial (Ciclo 1 = primer cargo después de la prueba)
- **Fecha de facturación** — Cuándo se intentó el cargo
- **Estado** — Pendiente, Procesando, Exitoso, Fallido o Reintentando
- **Desglose de monto**:
  - **Monto base** — El precio del plan antes de cualquier ajuste
  - **Monto de cantidad** — Cargo adicional por la cantidad de asientos/unidades
  - **Monto de complementos** — Costo total de los complementos activos
  - **Monto de descuento** — Descuentos aplicados totales
  - **Monto total** — El monto final cobrado (o intentado)
- **Método de pago** — La tarjeta o método de pago utilizado
- **ID de transacción del proveedor** — El número de referencia del proveedor de pago (útil para búsquedas de reembolso)
- **Motivo del fallo** — Si la facturación falló, por qué falló (por ejemplo, tarjeta rechazada, fondos insuficientes)

### Diagnosticar fallos en pagos

Si un cliente se pone en contacto con usted sobre un problema de facturación, encuentre su suscripción y revise los registros del ciclo de facturación. El campo **Motivo del fallo** explica qué salió mal. Los motivos comunes de fallo incluyen:

- **Tarjeta rechazada** — La tarjeta del cliente fue rechazada por su banco
- **Fondos insuficientes** — El saldo de la cuenta era demasiado bajo en el momento de la facturación
- **Tarjeta caducada** — El método de pago guardado ha caducado
- **Error de red** — Un problema de conexión temporal con el proveedor de pago — generalmente se resuelve al reintentar

Para fallos persistentes, dirija al cliente a actualizar su método de pago en sus ajustes de cuenta.

## Cómo se cumplen las renovaciones

Cada cargo exitoso de renovación crea un nuevo pedido pagado para ese ciclo de facturación — no es solo un registro de pago. Ese pedido pasa por su proceso normal de cumplimiento exactamente igual que un pedido realizado en el momento de la compra:

- **Productos físicos** — El pedido de renovación entra en la cola regular de cumplimiento para selección, empaque y envío. No se asigna automáticamente stock al instante en que se cobra la tarjeta, por lo que un déficit temporal de stock nunca bloquea un cargo que ya tuvo éxito — aún verá el pedido y podrá cumplirlo según la disponibilidad de stock.
- **Productos digitales** — El acceso (enlaces de descarga, claves de licencia) se vuelve a otorgar automáticamente en el momento en que se crea el pedido de renovación, de la misma manera que lo haría para una compra por primera vez.

Los pedidos de renovación copian los datos de envío y facturación del pedido que inició la suscripción, por lo que no necesita volver a ingresar nada. No llevan un sello especial en la lista de **Pedidos**, pero siempre puede rastrear un ciclo específico hacia su pedido: abra **Suscripciones > Registros del ciclo de facturación**, haga clic en la entrada del registro de ese ciclo y el campo **Pedido** lo llevará directamente a él.

## Correos electrónicos automáticos de suscripción

Spwig envía correos electrónicos de ciclo de vida de suscripción automáticamente, no necesita dispararlos manualmente. Los que más preguntan los comerciantes son:

| Correo electrónico | Cuándo se envía |
|-------|----------------|
| **Recordatorio de renovación** | Antes de un cargo de renovación inminente |
| **Finalización de prueba** | Antes de que una prueba gratuita o de precio reducido se convierta en facturación completa |
| **Pago fallido** | Inmediatamente después de que un cargo de renovación falle, y de nuevo como aviso final si el período de gracia está a punto de agotarse (dunning) |
| **Confirmación de cancelación** | Cuando una suscripción se cancela |

Spwig también envía correos de bienvenida, pago exitoso, pausa/reanudación, expiración, reactivación, cambio de plan y vencimiento del método de pago en los puntos relevantes del ciclo de vida de una suscripción. Todos estos son plantillas de correo ordinarias; consulte [Plantillas de correo electrónico](/help/email-templates) para revisar o personalizar su contenido y confirmar que están activas.

## Autogestión del cliente

Los clientes no necesitan contactarle para cambios rutinarios en sus suscripciones; pueden gestionar sus propias suscripciones desde su cuenta: ver detalles e historial de facturación, pausar, reanudar, cancelar y actualizar el método de pago registrado. Esto cubre la mayoría de lo que de otro modo llegaría a su cola de soporte, por lo que, cuando un cliente se pone en contacto sobre su suscripción, vale la pena comprobar primero si ha probado su página de cuenta antes de realizar usted el cambio por él en el panel de administración.

## Consejos

- Revise el filtro **Vencido** semanalmente para detectar suscripciones en riesgo de cancelación. Un correo rápido al cliente suele resolver los problemas de pago antes de que expire el período de gracia.
- Los registros del ciclo de facturación son de solo lectura: se crean automáticamente y no se pueden modificar. Esto garantiza una pista de auditoría fiable.
- Si la suscripción de un cliente aparece como **Vencida** pero ya ha actualizado su método de pago, el próximo reintento automático utilizará la nueva tarjeta. Los reintentos siguen el calendario del período de gracia configurado en el plan.
- Las suscripciones **Expiradas** no se eliminan; permanecen visibles para la generación de informes. Utilice los filtros de fecha para centrarse en las suscripciones actualmente activas.
- Para suscripciones en **Prueba**, consulte la **Fecha de fin de la prueba** para anticipar los primeros cargos inminentes y abordar proactivamente cualquier problema con el método de pago.
- Si un cliente indica que una renovación física "no se ha enviado", revise su cola de cumplimiento regular en lugar del registro de la suscripción: los pedidos de renovación se cumplen de la misma manera que cualquier otro pedido y no saltan la cola.