---
title: Planes de suscripción
---

Los planes de suscripción le permiten ofrecer facturación recurrente para sus productos, ideal para consumibles, servicios, cajas curadas o cualquier producto que los clientes compren repetidamente. Esta guía explica cómo crear y configurar planes, establecer niveles de precios, agregar períodos de prueba y adjuntar complementos opcionales.

## Introducción

Navegue a **Suscripciones > Planes de suscripción** en la barra lateral de administración. La lista de planes muestra todos sus planes con su modelo de precios, el número de suscriptores activos y el estado de visibilidad.

![Lista de planes de suscripción](/static/core/admin/img/help/subscription-plans/plan-list.webp)

Para crear un nuevo plan, haga clic en el botón **Crear con Asistente**; esto abre el asistente de creación de planes, que lo guía a través de la configuración paso a paso. El botón **+ Agregar Plan** junto a él abre un formulario en blanco para los comerciantes que prefieren configurar todo manualmente.

Un plan por sí solo no es comprable; es una plantilla. Una vez que lo haya creado aquí, adjúntelo a uno o más productos desde la pestaña **Suscripciones** del producto (solo productos simples, variables y digitales) para que los clientes puedan suscribirse de hecho. Consulte [Venta de productos como suscripciones](/help/selling-products-as-subscriptions) para ese paso.

## El editor de planes

Abrir un plan existente (haga clic en su nombre o en el icono de lápiz desde la lista) lo lleva al editor de planes. El encabezado muestra el nombre del plan, su modelo de precios, las insignias de estado **Activo**/**Inactivo** y **Público**/**Privado**, y la fecha en que se creó. Los dos botones en la esquina superior derecha del encabezado guardan sus cambios: el icono de círculo con marca de verificación guarda y regresa a la lista, mientras que el icono de verificación simple guarda y lo mantiene en la página para que pueda continuar editando.

Debajo del encabezado, una franja de estadísticas resume el plan de un vistazo: **Suscripciones Activas**, **Niveles de Precios**, **Complementos** y **Ingresos Totales**.

El resto del formulario está organizado en cinco pestañas:

| Pestaña | Contenido |
|-----|-------------------|
| **General** | Información del Plan (nombre, slug, descripción) y Estado (activo/público) |
| **Precios** | Configuración de Precios, Período de Prueba y Límites y Restricciones |
| **Niveles y Complementos** | Los editores de Niveles de Precios y Complementos |
| **Ciclo de vida** | Política de Cancelación y Comportamiento al Cambiar de Plan |
| **Avanzado** | Integración con Proveedor y Estadísticas |

Las secciones a continuación detallan la configuración de cada pestaña. Cuando crea un plan completamente nuevo directamente desde **+ Agregar Plan** (en lugar del asistente), los mismos campos aparecen en un formulario único desplazable en lugar de pestañas; guarde el plan una vez y vuelva a abrirlo para obtener el editor completo con pestañas.

## Información del plan (pestaña General)

La tarjeta **Información del Plan** captura la identidad central de su plan.

- **Nombre del Plan** — El nombre que ven los clientes al suscribirse. Haga clic en el icono del globo para agregar traducciones para otros idiomas de la tienda.
- **Slug** — Un identificador apto para URL generado automáticamente a partir del nombre (p. ej., `premium-plan`). Se usa internamente y en integraciones.
- **Descripción** — Texto opcional que describe lo que incluye el plan. Admite traducciones.

La tarjeta **Estado** en la misma pestaña controla los interruptores **Activo** y **Público**; consulte [Visibilidad y estado](#visibility-and-status) a continuación.

![Pestaña General del editor de planes](/static/core/admin/img/help/subscription-plans/edit-form-general-tab.webp)

## Modelo de precios (pestaña Precios)

La tarjeta **Configuración de Precios** controla cómo se estructura la fijación de precios para este plan:

| Modelo de Precios | Ideal Para |
|---------------|----------|
| **Precios por Niveles** | Ofrecer opciones de compromiso mensual, trimestral y anual con descuentos por plazos más largos |
| **Basado en Cantidad** | Precios por asiento o por usuario donde el total escala con la cantidad (p. ej., licencias de equipo) |
| **Tarifa Plana** | Un precio fijo único sin variaciones |

Para los planes **Basados en Cantidad**, marque **Permitir Cantidad** y establezca la **Cantidad Mínima** (asientos mínimos requeridos) y, opcionalmente, una **Cantidad Máxima** para limitar cuántos asientos puede comprar un suscriptor.

![Pestaña de precios del editor de planes](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)

## Niveles de precio (Pestaña Niveles y Complementos)

Los niveles de precio definen la frecuencia de facturación y las opciones de descuento disponibles para los clientes en este plan. Agréguelos en la tarjeta **Niveles de precio** en la pestaña **Niveles y complementos**, junto al editor de complementos.

Cada nivel tiene estos campos:

- **Nombre del nivel** — La etiqueta mostrada a los clientes (p. ej., `Mensual`, `Anual — Ahorre 20%`). Admite traducciones.
- **Ciclo de facturación** — Con qué frecuencia se cobra al cliente: Diario, Semanal, Mensual, Trimestral, Semestral o Anual.
- **Intervalo de facturación** — El multiplicador para el ciclo de facturación. Establezca `2` con Mensual para facturar cada 2 meses.
- **Porcentaje de descuento** — El descuento aplicado al precio del producto para este nivel. Establezca `0` para el precio completo, o `20` para dar un 20% de descuento. Este descuento se acumula sobre cualquier precio de venta del propio producto.
- **Nivel predeterminado** — Marque un nivel como predeterminado para preseleccionarlo para los clientes cuando vean las opciones de suscripción.

El descuento se aplica a partir del primer ciclo de facturación del cliente, no solo en las renovaciones: un nivel con un 20% de descuento cobra un 20% de descuento desde el primer día (o desde el primer cargo después de una prueba, si el plan la tiene).

### Ejemplo: plan por niveles con tres opciones

Para un plan de suscripción "Club de Café":

| Nombre del nivel | Ciclo de facturación | Descuento |
|-----------|---------------|----------|
| Mensual | Mensual | 0% |
| Trimestral — Ahorre 10% | Trimestral | 10% |
| Anual — Ahorre 20% | Anual | 20% |

## Complementos del plan (Pestaña Niveles y Complementos)

Los complementos son extras opcionales que los suscriptores pueden adjuntar a su plan. Agréguelos en la tarjeta **Complementos**, directamente debajo de Niveles de precio en la misma pestaña:

- **Nombre del complemento** — El nombre mostrado a los clientes. Admite traducciones.
- **Descripción** — Qué proporciona el complemento.
- **Precio** — Costo del complemento.
- **Frecuencia de facturación** — Si el complemento se cobra **Por ciclo de facturación** (recurrente) o **Pago único** al inicio de la suscripción.
- **Permitir cantidad** — Habilite para permitir que los clientes compren múltiples unidades del complemento.
- **Obligatorio** — Marque esto para incluir automáticamente el complemento en todas las nuevas suscripciones. Los complementos obligatorios no pueden ser eliminados por el cliente.

![Pestaña Niveles y Complementos del editor de planes](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)

## Período de prueba (Pestaña de precios)

Un período de prueba permite a los clientes probar su suscripción antes de su primer cargo completo. Configure esto en la tarjeta **Período de prueba**, debajo de Configuración de precios:

- **Período de prueba (Días)** — Número de días de prueba gratuita. Establezca `0` para deshabilitar las pruebas. El máximo es de 365 días.
- **Precio de prueba** — Precio reducido opcional durante la prueba (p. ej., $1 para el primer mes). Deje vacío para una prueba completamente gratuita.

## Límites y restricciones (Pestaña de precios)

La tarjeta **Límites y restricciones**, también en la pestaña de precios, contiene:

- **Ciclos de facturación máximos** — El número total de ciclos de facturación antes de que la suscripción termine automáticamente. Deje vacío para facturación recurrente ilimitada. Útil para planes de cuotas o suscripciones con tiempo limitado.

**Tarifa de configuración** y **Orden de clasificación** no forman parte de esta tarjeta: se establecen una vez, cuando crea el plan por primera vez a través del flujo **Crear con asistente**, y no se pueden cambiar desde la pantalla de edición después. Si necesita ajustar cualquiera de los dos valores, desactive el plan y créelo de nuevo con el asistente en lugar de editar el existente. Tenga en cuenta que las tarifas de configuración aún no se cobran automáticamente al finalizar la compra en esta versión: trate el campo como reservado para una actualización futura en lugar de un cargo funcional.

## Política de cancelación (Pestaña Ciclo de vida)

Controle cómo los clientes pueden cancelar su suscripción en la tarjeta **Política de cancelación**:


| Política | Descripción |
|--------|-------------|
| **Cancelar en cualquier momento** | Los clientes pueden cancelar de inmediato en cualquier momento |
| **Cancelar al final del período** | La cancelación surte efecto al final del período pagado: los clientes mantienen el acceso hasta la fecha de vencimiento |
| **Compromiso mínimo requerido** | Los clientes deben completar un número mínimo de ciclos de facturación antes de cancelar |

Configuración adicional:

- **Compromiso mínimo (ciclos)** — Al utilizar la política de compromiso, establezca el número de ciclos de facturación requeridos (p. ej., `3` para un mínimo de 3 meses).
- **Período de gracia (días)** — Días de acceso continuo tras un fallo de pago antes de que la suscripción se suspenda. Establezca `0` para una suspensión inmediata.
- **Período de reactivación (días)** — Días tras la cancelación durante los cuales un cliente puede reactivar su suscripción sin volver a suscribirse desde cero.

## Comportamiento al cambiar de plan (pestaña Ciclo de vida)

La tarjeta **Comportamiento al cambiar de plan**, situada debajo de Política de cancelación, controla lo que ocurre cuando los clientes actualizan o degradan entre planes:

- **Comportamiento de actualización** — Establezca en **Inmediato** (cobrar la cantidad prorrateada ahora) o **Al renovar** (cambiar en la próxima fecha de facturación).
- **Comportamiento de degradación** — Establezca en **Inmediato** (aplicar el crédito a la próxima factura) o **Al renovar** (cambiar en la próxima fecha de facturación).

![Pestaña Ciclo de vida del editor de planes](/static/core/admin/img/help/subscription-plans/edit-form-lifecycle-tab.webp)

## Pestaña Avanzado

La pestaña **Avanzado** contiene configuraciones que rara vez necesitará en el día a día:

- **Integración con proveedor** — Asocie este plan con los IDs de plan/precio de sus proveedores de pago (p. ej., `{"stripe": "price_xxx", "paypal": "P-xxx"}`), para tiendas que gestionan las suscripciones de forma nativa a través del proveedor en lugar del propio motor de facturación de Spwig.
- **Estadísticas** — Cifras de solo lectura: **Suscripciones activas**, **Ingresos totales** y las marcas de tiempo **Creado el** / **Actualizado el** del plan. Estas reflejan la franja de estadísticas en la parte superior de la página.

![Pestaña Avanzado del editor de planes](/static/core/admin/img/help/subscription-plans/edit-form-advanced-tab.webp)

## Visibilidad y estado (pestaña General)

- **Activo** — Desmarque para desactivar un plan, de modo que no se puedan crear nuevas suscripciones. Las suscripciones existentes no se ven afectadas.
- **Público** — Desmarque para ocultar el plan de las páginas orientadas al cliente (útil para planes internos o heredados en los que los suscriptores existentes permanecen).

## Consejos

- Utilice un **período de prueba** para reducir la vacilación: incluso una prueba gratuita corta de 7 días puede mejorar significativamente las tasas de conversión en productos de suscripción.
- Configure **tres niveles de precios** (mensual, trimestral, anual) con descuentos crecientes para fomentar los compromisos anuales y mejorar su flujo de caja.
- Para suscripciones basadas en servicios, establezca la **Política de cancelación** en **Cancelar al final del período** para que los clientes mantengan el acceso durante su período pagado: esto se percibe como justo y reduce las disputas de cargos.
- Mantenga el **Período de gracia** en 3–7 días para fallos de pago. Esto da a los clientes tiempo para actualizar su método de pago antes de perder el acceso.
- Use la marca **Obligatorio** en los complementos con moderación: úsela solo para cosas que sean genuinamente obligatorias (p. ej., un acuerdo de servicio), no como una forma de inflar los precios.
- Desactive los planes sin suscriptores en lugar de eliminarlos: esto preserva los datos históricos para cualquier cliente que se haya suscrito previamente.