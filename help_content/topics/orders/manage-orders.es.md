---
title: Gestión de pedidos
---

Esta guía cubre todo lo que necesita para gestionar los pedidos de los clientes: desde la revisión de pedidos nuevos hasta el procesamiento de envíos y la gestión de reembolsos.

## Lista de pedidos

Vaya a **Pedidos > Todos los pedidos** en la barra lateral para ver todos los pedidos. La lista muestra el número, el estado, el cliente, el total y la fecha de cada pedido.

![Lista de pedidos](/static/core/admin/img/help/manage-orders/order-list.webp)

Use los filtros de la parte superior para filtrar pedidos por estado, rango de fechas o buscar por número de pedido o nombre del cliente.

## Detalle del pedido

Haga clic en cualquier pedido para abrir su página de detalle. Aquí encontrará toda la información sobre el pedido organizada en secciones claras.

![Detalle del pedido](/static/core/admin/img/help/manage-orders/order-detail.webp)

### Información del pedido

La sección superior muestra:

- **Número de pedido** — El identificador único de este pedido
- **Estado** — Estado actual del pedido (Pendiente, En proceso, Enviado, Entregado, Cancelado, Reembolsado)
- **Pago** — Estado del pago (Sin pagar, Parcialmente pagado, Pagado, Reembolsado, Parcialmente reembolsado, Fallido, Pendiente)
- **Origen** — Cómo llegó el cliente: Directo, Referencia, Correo electrónico, Redes sociales, Programa de fidelización, Búsqueda orgánica, Campaña UTM
- **Prueba** — Una insignia TEST aparece en los pedidos realizados a través de cuentas de pago de sandbox/prueba
- **Cliente** — Nombre y correo electrónico del cliente que realizó el pedido
- **Creado** — Cuándo se realizó el pedido

### Artículos del pedido

La sección de artículos enumera todo lo que el cliente pidió:

- Nombre del producto y SKU
- Cantidad pedida
- Precio unitario y total de la línea
- Descuentos aplicados

### Detalles del pago

Muestra el método de pago utilizado, el ID de la transacción y el estado del pago. Para los pedidos que esperan el pago, puede hacer seguimiento del estado de la pasarela de pago aquí.

#### Pedidos parcialmente pagados

Un pedido está **Parcialmente pagado** cuando se recibió un pago pero no cubre el total. Esto generalmente significa que una tarjeta de regalo o crédito de la tienda que se aplicó al pedido ya no está disponible para él, por ejemplo, porque el cliente cambió su carrito y la usó para un pedido más reciente. **Importe pagado** muestra lo que ha recibido.

No envíe el pedido todavía. Abra sus notas para ver cuánto se debe aún y luego haga una de las siguientes acciones:

- **Cobrar el resto** — Acuerde el importe faltante con el cliente. Cuando lo tenga, haga clic en **Marcar como pagado** y registre cómo se pagó.
- **Reembolsar el pago** — Reembóselo en la aplicación Spwig Merchant.

Encontrará estos pedidos bajo **Pendiente de pago** en la parte superior de la lista de pedidos.

#### Notas sobre pagos inusuales

Spwig añade una nota privada a un pedido cuando un pago requiere su atención. Los clientes no pueden ver estas notas. Recibirá una cuando:

- un pedido está solo parcialmente pagado
- llega un pago para un pedido que ya fue cancelado
- llega un pago para un pedido que el cliente reemplazó con uno más reciente
- llega un segundo pago para un pedido que ya estaba pagado. Reembolse este en el panel de su proveedor de pagos, porque no forma parte de los pagos del pedido en Spwig.

### Dirección de envío

La dirección de entrega del cliente. Si la dirección de facturación es diferente, se muestran ambas.

El método de envío elegido por el cliente, como entrega exprés o recogida local, se muestra junto al costo de envío en los totales del pedido. Los pedidos realizados antes de Spwig 1.9.1 no lo muestran.

## Ciclo de vida del pedido

Los pedidos generalmente pasan por estos estados:

1. **Pendiente** — Nuevo pedido recibido, a la espera de confirmación de pago
2. **En proceso** — Pago confirmado, preparando el envío
3. **Enviado** — Pedido despachado con información de seguimiento
4. **Entregado** — El cliente recibió el pedido
5. **Cancelado** — Pedido cancelado antes del cumplimiento
6. **Reembolsado** — El pedido ha sido reembolsado

## Procesamiento de un pedido

### 1. Revisar el pedido

Verifique que:

- Los artículos y cantidades sean correctos
- La dirección de envío esté completa
- Se haya recibido el pago
- Se hayan atendido las notas del cliente

### 2. Crear un envío

Para enviar el pedido:

1.

Haga clic en **Crear envío** en la página de detalle del pedido
2.

Seleccione qué artículos incluir (para envíos parciales, seleccione solo algunos artículos)
3.

Elija el transportista y el servicio de envío
4.

Introduzca el número de seguimiento
5.

Haga clic en **Guardar envío**

El estado del pedido se actualiza automáticamente a **Enviado** y el cliente recibe un correo electrónico de notificación de envío con la información de seguimiento.

### 3. Marcar como Entregado

Una vez que el cliente confirme la entrega o el seguimiento indique que ha sido entregado, actualice el estado a **Entregado**.

## Acciones de pedido

### Agregar notas

Agregue notas internas o mensajes visibles para el cliente:

1. Desplácese hasta la sección **Notas** en la página de detalles del pedido
2. Escriba su mensaje
3. Elija si es una nota interna (solo personal) o una notificación para el cliente
4. Haga clic en **Agregar nota**

Las notas visibles para el cliente generan una notificación por correo electrónico.

### Procesar un reembolso

Puede reembolsar un pedido en tres lugares:

- **En la aplicación Spwig Merchant** — Abra el pedido y reembolse todo o una cantidad. El dinero se devuelve por el mismo medio de pago: primero a las tarjetas de regalo y al crédito de la tienda, luego a la tarjeta o al proveedor de pago.
- **En la caja registradora** — Reembolse todo el pedido o artículos individuales. El cajero puede entregar efectivo o devolver el dinero a la tarjeta, tarjeta de regalo o proveedor de pago de origen.
- **En el panel de administración** — Vaya a **Pedidos > Reembolsos**. Use esto para finalizar reembolsos y para registrar los que haya realizado usted mismo.

Spwig cuenta todos juntos, por lo que no puede devolver más de lo que pagó el cliente. El cliente recibe un correo electrónico por cada reembolso. Si reembolsa todo un pedido antes de enviarlo, su estado cambia a **Reembolsado** y sus artículos pueden venderse nuevamente.

Reembolse los pagos en línea en Spwig, no en el panel de su proveedor de pago. Spwig no ve los reembolsos que realice allí.

#### Registrar un reembolso que usted pagó

Haga esto si devolvió el dinero al cliente fuera de Spwig, por ejemplo, mediante transferencia bancaria o en una terminal de tarjeta separada:

1. Vaya a **Pedidos > Reembolsos** y haga clic en **Agregar reembolso**
2. Elija el pedido, el motivo y la cantidad
3. Establezca el estado en **Completado**
4. Guarde

#### Si el proveedor de pago no responde

A veces no está claro si el proveedor ha pagado un reembolso, por ejemplo, porque la conexión se interrumpió. Entonces, el reembolso permanece en **Procesando** y Spwig le indica qué hacer:

- **Reembolse la misma cantidad nuevamente.** Spwig finaliza el mismo reembolso y el cliente no se paga dos veces. Esto funciona durante 20 horas con la mayoría de los proveedores.
- **O busque en el panel del proveedor.** Luego vaya a **Pedidos > Reembolsos**, seleccione el reembolso y elija la acción que indique si el proveedor lo ha pagado.

Hasta entonces, no puede realizar otro reembolso para este pedido.

### Cancelar un pedido

Para cancelar:

1. Haga clic en **Cancelar pedido**
2. Seleccione un motivo de cancelación
3. Elija si desea reponer los artículos
4. Confirme

El cliente se notifica automáticamente y se inicia un reembolso si ya se había realizado el pago.

Los artículos que aún no haya enviado pueden venderse nuevamente de inmediato. Si canceló por error, devuelva el pedido al estado **Pendiente** o **Procesando**, y Spwig volverá a reservar sus artículos. Si para entonces quedan muy pocos, el pedido recibirá una nota privada.

Si el pedido no está pagado, Spwig también cancela el pago con su proveedor de pago, por lo que el cliente ya no puede pagarlo. Los artículos vuelven al inventario y las tarjetas de regalo pueden usarse nuevamente. Los códigos de cupón pueden usarse nuevamente una vez que el proveedor confirme que el pago ha sido cancelado. Si el pago llegó justo antes de que cancelara, Spwig le informa y mantiene el pedido.

### Pedidos que nunca se pagan

Algunos clientes inician un pago en línea y no lo completan. Spwig cancela estos pedidos aproximadamente 24 horas después de que se inició el pago, para que los artículos y los códigos de cupón queden libres nuevamente. Solo lo hace cuando el proveedor de pago confirma que el pedido ya no puede pagarse. Los pedidos que esperan efectivo o una transferencia bancaria nunca se cancelan automáticamente.

## Acciones masivas

Desde la lista de pedidos, puede seleccionar varios pedidos y aplicar acciones masivas:


- **Marcar como Procesando / Enviado / Entregado / Cancelado** — Mover pedidos al estado seleccionado de inmediato
- **Marcar como Pagado / No pagado / Pendiente de pago** — Actualizar el estado de pago en múltiples pedidos simultáneamente
- **Generar boletas de empaque** — Crear boletas de empaque imprimibles para pedidos seleccionados
- **Generar facturas comerciales** — Crear facturas comerciales (útil para envíos internacionales)
- **Generar formularios de aduanas** — Crear formularios de declaración aduanera para pedidos transfronterizos
- **Generar licencias** — Activar manualmente la generación de claves de licencia para productos digitales

## Documentos de envío

Una vez que se ha creado un envío para un pedido, los documentos de envío están disponibles en la sección **Documentos** en la página de detalle del pedido:

- **Boleta de empaque** — Lista imprimible de los artículos del envío
- **Factura comercial** — Requerida para pedidos internacionales
- **Formulario de aduana** — Declaración aduanera para envíos transfronterizos

Los documentos se pueden descargar como PDF desde la página de detalle del pedido, o generarlos por lotes desde la lista de pedidos.

## Notificaciones de pedidos

Los clientes reciben correos electrónicos automáticamente en etapas clave:

- **Confirmación del pedido** — Inmediatamente después de realizar el pedido
- **Recibo de pago** — Cuando se confirma el pago
- **Notificación de envío** — Cuando se crea un envío (incluye enlace de seguimiento)
- **Confirmación de entrega** — Cuando se marca como entregado

Configure las plantillas de correo electrónico en **Configuración > Configuración de correo electrónico**.

## Consejos

- Procesar pedidos diariamente para mantener tiempos de envío rápidos.
- Usar los filtros de estado para enfocarse en los pedidos que requieren atención (Pendiente y Procesando).
- Añadir notas internas para registrar cualquier requisito especial de manejo.
- Para períodos de alta volumetría, usar acciones por lotes para actualizar múltiples pedidos de una vez.
- Configurar reglas de envío para automatizar la selección del transportista según el peso del pedido y el destino.