---
title: Inventario y almacenes
---

El sistema de almacenes le permite gestionar el inventario en múltiples ubicaciones, establecer prioridades de cumplimiento y realizar un seguimiento de los niveles de existencias en tiempo real. Vaya a **Productos > Almacenes** en la barra lateral de administración para gestionar sus ubicaciones de almacén.

![Lista de almacenes](/static/core/admin/img/help/inventory-warehouses/warehouse-list.webp)

## Almacenes

### Lista de almacenes

La página de almacenes muestra todas sus ubicaciones de inventario como tarjetas con:

- **Nombre y código** — Identificador del almacén (p. ej., "Almacén Principal", código "MAIN-WH")
- **Región de ventas** — Asignación de región geográfica
- **Insignias de estado** — Activo/inactivo, ubicación minorista
- **Estadísticas** — Productos en stock, prioridad de cumplimiento, porcentaje de margen de seguridad de existencias
- **Ubicación** — Ciudad y país
- **Última actualización** — Cuándo se modificaron por última vez los niveles de existencias

### Crear un almacén

1. Haga clic en **+ Añadir almacén**
2. Rellene la **Información básica**:
   - **Nombre** — Etiqueta descriptiva (p. ej., "Almacén Este de EE. UU.")
   - **Código** — Identificador único corto (p. ej., "US-EAST") — debe ser único en todos los almacenes
   - **Región de ventas** — Asigne a una región geográfica para la enrutación del cumplimiento
   - **Activo** — Habilite para incluirlo en el cumplimiento
3. Rellene la sección **Dirección** con la dirección completa del almacén
4. Configure los **Ajustes de cumplimiento**:
   - **Prioridad de cumplimiento** — Números más altos = mayor prioridad para el cumplimiento de pedidos
   - **Porcentaje de margen de seguridad de existencias** — Porcentaje de existencias que se reservará como margen de seguridad (0–100)
   - **Ubicación de envío** — Opcionalmente, vincule a una ubicación de recogida si este almacén admite la recogida por parte del cliente
5. Configure la **Visualización para el cliente** (opcional):
   - **Nombre para mostrar** — Etiqueta orientada al cliente (p. ej., "Envía desde Australia"). Deje en blanco para usar el nombre del almacén.
   - **Mostrar en el frontend** — Muestra el origen de este almacén a los clientes en las páginas de producto
6. Configure **POS / Tienda minorista** (opcional):
   - **Ubicación minorista** — Marque si este almacén también sirve como tienda física con terminales POS
   - **Nombre para mostrar en POS** — Nombre corto que se muestra en la interfaz POS
   - **Grupo de tiendas** — Asigne a un grupo de tiendas POS para la herencia de ajustes
7. Añada la **Información de contacto** si es necesario (nombre, correo electrónico, teléfono)
8. Haga clic en **Guardar**

### Prioridad de cumplimiento

Cuando llega un pedido, el sistema selecciona el mejor almacén en función de:

1. **Valor de prioridad** — Se prefieren los almacenes con mayor prioridad
2. **Disponibilidad de existencias** — Debe tener existencias suficientes
3. **Coincidencia de región** — Se prefieren los almacenes de la región del cliente

Por ejemplo, si tiene un almacén en EE. UU. (prioridad 100) y un almacén en la UE (prioridad 60), los pedidos de EE. UU. se cumplirán primero desde el almacén de EE. UU.

### Margen de seguridad de existencias

El margen de seguridad de existencias reserva un porcentaje del inventario que no se venderá en línea. Esto es útil para:
- Tiendas minoristas físicas que necesitan existencias en el suelo
- Existencias de seguridad para evitar ventas excesivas
- Inventario reservado para pedidos mayoristas

Un margen de seguridad del 10 % sobre 100 unidades significa que solo 90 unidades están disponibles para pedidos en línea.

## Artículos de existencias

Los artículos de existencias representan el inventario real de un producto específico en un almacén específico.

### Ver niveles de existencias

1. Haga clic en el **icono de existencias** en cualquier tarjeta de almacén para ver sus artículos de existencias
2. O vaya a la pestaña **Inventario** de un producto para ver las existencias en todos los almacenes

Cada artículo de existencias muestra:
- **Nombre del producto** y variante (si aplica)
- **En mano** — Inventario físico total
- **Asignado** — Cantidad reservada para pedidos pendientes
- **Disponible** — En mano menos asignado (lo que se puede vender)

### Cómo los pedidos cambian sus existencias

Spwig mantiene estas cifras en línea con el estado de cada pedido:

| Qué sucede | En mano | Asignado | Disponible |
|---|---|---|---|
| Un cliente hace un pedido | Se mantiene igual | Aumenta | Disminuye |
| Marca el pedido como Enviado o Entregado | Disminuye | Disminuye | Se mantiene igual |
| Cancela el pedido antes de enviarlo | Se mantiene igual | Disminuye | Aumenta |
| Establece un pedido enviado de nuevo a Procesando | Aumenta | Aumenta | Se mantiene igual |

Si cancela un pedido después de haberlo enviado, las mercancías no se devuelven al inventario.

Añádalas usted mismo cuando regresen y puedan venderse de nuevo.

Al contar su inventario, también cuente las mercancías de los pedidos que aún no ha enviado. Todavía están **en existencia**.

### Añadir inventario

1. Vaya a **Productos > Artículos de inventario** y haga clic en **+ Añadir artículo de inventario**, o
2. Abra el formulario de edición de un producto y use la sección en línea **Artículos de inventario** en la parte inferior
3. Seleccione el **producto** y el **almacén** (y opcionalmente una **variante** para productos variables)
4. Introduzca la cantidad **en existencia**
5. Establezca el **umbral de bajo stock** — este umbral por artículo activa una alerta de bajo stock
6. Guarde

### Movimientos de inventario

Cada cambio en el inventario se registra como un **movimiento de inventario**:

| Tipo de movimiento | Descripción |
|--------------|-------------|
| **Recepción** | Nuevo inventario recibido del proveedor |
| **Venta** | Inventario descontado para un pedido cumplido |
| **Devolución** | Inventario devuelto por un cliente |
| **Ajuste** | Corrección manual (discrepancia en el conteo) |
| **Transferencia** | Movido entre almacenes |
| **Reserva** | Retenido temporalmente para un carrito activo |
| **Daño** | Dado de baja por estar dañado o perdido |
| **Reconteo** | Corregido para coincidir con un conteo físico de inventario |

Los movimientos de inventario proporcionan un registro de auditoría completo de los cambios en el inventario. Además de la acción **Ajustar niveles de inventario**, Spwig también ofrece acciones masivas en la lista de Artículos de inventario para transferir, dar de baja y recontear el inventario de muchos artículos a la vez — consulte [Acciones masivas de inventario](/help/stock-bulk-actions).

## Seguimiento de inventario en productos

### Habilitar el seguimiento de inventario

En la sección **Inventario** de un producto:

1. Active **Seguir inventario** para habilitar la gestión de stock para este producto
2. Establezca el **Umbral de bajo stock** — activa alertas en el panel de control cuando el stock en cualquier almacén cae por debajo de este nivel
3. Configure **Permitir pedidos pendientes** si desea aceptar pedidos cuando no hay stock
4. Opcionalmente, establezca una **Acción sin stock** para anular el comportamiento de todo el sitio o de la categoría para este producto específico

Después de habilitar el seguimiento, gestione las cantidades reales de inventario usando la sección en línea **Artículos de inventario** en la parte inferior del formulario del producto, o a través de **Productos > Artículos de inventario**.

### Inventario multi-almacén

Cuando el seguimiento de inventario está habilitado, la pestaña Inventario muestra los niveles de inventario en todos los almacenes en una tabla de resumen:

- Total en existencia en todas las ubicaciones
- Desglose por almacén
- Cantidades disponibles después de las reservas y asignaciones

## Alertas de bajo stock

El sistema monitorea automáticamente los niveles de inventario y le alerta cuando:
- Un producto cae por debajo de su **umbral de bajo stock**
- Un producto alcanza **cero stock disponible**

Las alertas de bajo stock aparecen en:
- El **Panel de control de la tienda** en la sección Acciones requeridas
- La lista de productos con un indicador visual

## Consejos

- Comience con un solo almacén y añada más a medida que su negocio crezca.
- Establezca prioridades de cumplimiento basadas en la velocidad y el costo de envío a cada región.
- Use buffers de inventario para ubicaciones minoristas para garantizar la disponibilidad de stock en el piso de venta.
- Revise los movimientos de inventario regularmente para identificar mermas o discrepancias.
- Establezca umbrales de bajo stock basados en su tiempo de reposición — si tarda 2 semanas en reponer, establezca el umbral para cubrir 2 semanas de ventas.
- Habilite el seguimiento de inventario antes de ponerse en línea para evitar ventas excesivas.