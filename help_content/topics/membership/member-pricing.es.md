---
title: Precios exclusivos para miembros
---

El precio exclusivo para miembros significa que un miembro de un nivel calificado ve y paga un precio más bajo que el resto en un producto elegible. Cómo se calcula ese precio más bajo depende del **modo de precios** del nivel, establecido en el propio [nivel de membresía](membership-tiers).

## Los Dos Modos de Precios

**Porcentaje de descuento sobre el precio regular** — se establece una vez en el nivel (por ejemplo, `15` para un 15% de descuento) y se aplica automáticamente al precio regular de cada producto elegible. Esta es la opción más sencilla: no se requiere configuración por producto.

**Lista de precios por producto** — estableces un precio explícito para cada producto (incluso para cada variante) individualmente, en **Membresía > Precios de miembros**. Úsalo cuando un porcentaje fijo no funcione — por ejemplo, precios al por mayor/trading que varían según la margen del producto en lugar de una tasa de descuento única.

## Configuración de una lista de precios

Si el modo de precios de un nivel es **Lista de precios por producto**, navega a **Membresía > Precios de miembros** y agrega una fila por cada producto que desees precios para ese nivel:

| Campo | Descripción |
|---|---|
| **Nivel** | Qué nivel le aplica a este precio |
| **Producto** | El producto que está siendo preciado |
| **Variante** | Deja en blanco para preciar todo el producto; establece uno específico para preciar una variante en particular |
| **Precio de miembro** | El precio que paga un miembro de este nivel |
| **Activo** | Desmarca para deshabilitar esta fila sin borrarla |

Un producto puede tener como máximo una fila de lista de precios por nivel (más, opcionalmente, filas adicionales para variantes específicas) — Spwig evita duplicados para combinaciones de nivel/producto/variante. El **Precio de miembro** debe ingresarse en la moneda base de la tienda (establecida en Configuración del sitio); Spwig lo convierte automáticamente cuando un miembro compra en una moneda diferente.

Si un nivel de lista de precios no tiene fila para un producto, ese producto simplemente no se descuenta para ese nivel — no hay descuento de respaldo.

## La regla que protege tus márgenes y ventas

Ya sea que un nivel utilice qué modo de precios, un miembro siempre es cobrado **el menor entre el precio de venta regular y el precio de miembro** — el descuento de miembro nunca se suma a una venta activa, y un miembro nunca está peor que un no miembro. Concretamente:

- Si un producto no está en venta, el miembro ve y paga su precio con descuento.
- Si un producto está en una venta más profunda que el descuento de miembro, el miembro simplemente obtiene el precio de venta — lo mismo que todos los demás.
- Si la venta del producto es más superficial que el descuento de miembro, el miembro aún obtiene su precio de miembro.

Esta comparación — y el precio que realmente se le cobra a un miembro en el momento de pagar — se resuelve de la misma manera en todas partes donde se muestra: páginas de productos, carrito, pago y confirmaciones de pedido siempre coinciden.

## Qué productos reciben precios de miembro

Los precios de miembro aplican a productos **Simples**, **Variables** y **Digitales**. No aplican a **Paquetes de productos**, **Tarjetas de regalo**, **Productos personalizables**, **Productos configurables** o **Productos de reserva** — esos tipos de productos se cobran a través de sus propios caminos de precios que actualmente no admiten un descuento para miembros. Si necesitas un beneficio exclusivo para miembros en uno de esos tipos de producto, considera restringir el acceso a él en su lugar (ver [Membresía exclusiva](membership-gates)) en lugar de depender de un precio con descuento.

## Ejemplo: Un nivel de comercio con precios por lista de precios

**Escenario:** Tu nivel de comercio obtiene precios al por mayor que varían por producto, no un porcentaje fijo.

1. En el nivel de comercio, establece **Modo de precios** en **Lista de precios por producto**.
2. Ve a **Membresía > Precios de miembros** y agrega una fila: Nivel = `Comercio`, Producto = `Maceta de cerámica — Grande`, Precio de miembro = `18.00`.
3. Repite para cada producto que desees al por mayor. Los productos para los que no agregues una fila mantienen su precio regular para los miembros del comercio.

## Ejemplo: Un nivel VIP con un descuento fijo

**Escenario:** Tu nivel VIP obtiene un 15% de descuento en todo, sin configuración por producto.

1.

En el nivel VIP, establece **Modo de precios** en **Porcentaje de descuento sobre el precio regular**.
2.

Establece **Porcentaje de descuento** en `15`.

Cada producto simple, variable y digital de su catálogo ahora tiene un 15% de descuento para los miembros VIP, a menos que ya exista una venta en vivo que ofrezca un descuento mayor.

## Consejos

- Utilice una lista de precios para un pequeño conjunto seleccionado de productos que gestione activamente (como un catálogo mayorista); utilice un porcentaje para un beneficio general de la tienda que sea fácil de comprender.
- Los precios para miembros de variantes le permiten fijar, por ejemplo, el precio de la talla pequeña de forma diferente al de la talla grande: establezca la fila del nivel del producto como valor predeterminado y agregue filas de variante solo donde el precio sea genuinamente diferente.
- Recuerde que los precios para miembros y una venta en vivo no se pueden combinar: si no ve el descuento esperado para los miembros, verifique si ya existe un precio de venta activo que sea más bajo.
- Pruebe un precio para miembros iniciando sesión como (o imitando) un miembro real y viendo la página del producto: es la forma más rápida de confirmar que una fila de lista de precios esté correctamente configurada.
- Los productos de paquete, tarjetas de regalo, personalizables, configurables y de reservas no mostrarán un precio para miembros: no gaste tiempo tratando de resolver un error en una fila de lista de precios de uno de estos; agregue una puerta "Solo para miembros" si quiere restringir quién puede comprarlo.

Mantenga todos los formatos de markdown, rutas de imágenes, bloques de código y términos técnicos.