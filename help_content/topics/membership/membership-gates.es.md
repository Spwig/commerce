---
title: Puertas exclusivas para miembros
---

Una puerta controla lo que puede ver o hacer un no miembro en un producto específico, independientemente del precio. Use una puerta cuando desee que un producto esté reservado solo para miembros: ya sea ocultar su precio, bloquear el botón de compra, o ocultar el producto por completo.

## Los tres modos de puerta

Navegue a **Membership > Product Gates**, encuentre (o agregue) el producto que desee restringir y elija un **modo exclusivo para miembros**:

| Modo | Lo que ve un no miembro |
|---|---|
| **Abierto a todos** | Sin restricción: el predeterminado para cada producto |
| **Ocultar precio a no miembros** | La página del producto y las listas muestran el producto, pero el precio se oculta hasta que el cliente sea un miembro calificado |
| **Mostrar precio, bloquear compra por no miembros** | El precio es visible, pero el carrito de compras y el pago están bloqueados para los no miembros |
| **Ocultar producto por completo a no miembros** | El producto no aparece en ningún lugar donde un no miembro lo pueda ver: listas, búsquedas o un enlace directo |

Opcionalmente, establezca un **nivel requerido** : déjelo en blanco para permitir que *cualquier* miembro activo pase por la puerta, o elija un nivel específico (por ejemplo, solo VIP) para que otros miembros sean tratados igual que los no miembros para este producto.

## Elección de un modo: el intercambio de SEO

**Ocultar precio** y **Mostrar precio, bloquear compra** mantienen el producto descubrible: está indexado por motores de búsqueda, aparece en su mapa del sitio y en sus flujos de productos, y puede impulsar tráfico orgánico e interés de "sabor" incluso de personas que aún no son miembros. Esta es generalmente la mejor opción si desea que la exclusividad sea parte de su marketing.

**Ocultar producto por completo** elimina el producto de las listas de tienda, búsquedas y (ya que no se renderiza para visitantes anónimos) efectivamente de la indexación de motores de búsqueda también. Elija esto solo cuando un producto realmente no deba ser descubierto por el público en general: por ejemplo, un catálogo de comercio interno, o una línea de productos bajo embargo hasta un lanzamiento.

Si no está seguro, comience con **Ocultar precio** o **Mostrar precio, bloquear compra** : puede ajustar a **Ocultar por completo** más tarde, pero recuperar la visibilidad de búsqueda después de ocultar un producto es más lento.

## Configuración predeterminada para toda la tienda

Por defecto, cada producto está **Abierto a todos**. Para hacer que *toda la tienda* sea exclusiva para miembros en un solo lugar, establezca **Modo exclusivo para toda la tienda** en **Configuración del sitio > Comercio electrónico** (opcionalmente combinándolo con un **nivel requerido para toda la tienda**). Cada producto hereda entonces ese gate, excepto los productos que tengan su propia puerta, que siempre anula la configuración predeterminada de toda la tienda (incluyendo volver a establecer un producto individual en **Abierto a todos**).

## Cómo funciona la calificación

Un visitante "califica" para una puerta cuando tiene una membresía activa (consulte [Visión general de membresías](membership-overview) para ver qué cuenta como activa) y, si la puerta especifica un **nivel requerido**, su membresía está en ese nivel exacto. Un visitante calificado ve el producto exactamente como un producto sin restricciones: precio completo, completamente comprable, completamente visible.

## Ejemplo: Un lanzamiento de acceso anticipado

**Escenario:** Una nueva línea de productos debe ser visible y comprable solo por su nivel VIP durante sus primeras dos semanas.

1. Publique el producto como es.
2. Vaya a **Membership > Product Gates**, seleccione el producto y establezca **modo exclusivo para miembros** en **Ocultar producto por completo a no miembros**.
3. Establezca **nivel requerido** en `VIP`.
4. Después de finalizar la ventana de acceso anticipado, cambie el modo a **Abierto a todos** para hacerlo disponible en toda la tienda.

## Consejos

Preserve todos los formatos de markdown, las rutas de imágenes, los bloques de código y los términos técnicos.

- Una puerta de acceso es independiente de [Precios solo para miembros](member-pricing): puede ocultar la visibilidad de un producto sin ofrecerle un descuento a los miembros, y viceversa.
- Si un producto debe permanecer completamente visible pero simplemente recompensar a los miembros con un precio más bajo, no necesita una puerta de acceso en absoluto: los Precios solo para miembros lo gestionan por sí solos.
- Combine **Nivel requerido** con su nivel más alto para crear una gama genuinamente "exclusiva VIP", distinta de los niveles inferiores que solo reciben un descuento.
- Revise periódicamente los productos con puerta de acceso: un producto que se quede en **Ocultar por completo** después de que cierre una ventana promocional será invisible para los clientes a los que ahora quizás quiera que lo visiten.
- Las puertas de acceso se aplican por producto, no por categoría: para aplicar una puerta a una categoría entera, aplique el mismo modo a cada producto de ella.