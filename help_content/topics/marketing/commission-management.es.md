---
title: Gestión de comisiones
---

La gestión de comisiones es el proceso de revisar y aprobar las ganancias de los afiliados para garantizar que solo se acrediten ventas legítimas. Esta guía le muestra cómo revisar las comisiones pendientes, aprobar las válidas, rechazar los pedidos fraudulentos o devueltos y gestionar las comisiones de manera eficiente mediante acciones masivas.

## Panel de comisiones

Vaya a **Marketing > Commissions** para acceder al panel de gestión de comisiones.

El panel proporciona una visión general de la actividad de comisiones en todos los programas de afiliados:

| Estadística | Descripción |
|-----------|-------------|
| **Comisiones pendientes** | Número de comisiones que esperan su revisión |
| **Comisiones aprobadas** | Comisiones confirmadas y listas para el pago |
| **Comisiones pagadas** | Comisiones que se han pagado a los afiliados |
| **Comisiones rechazadas** | Comisiones denegadas debido a fraude, devoluciones o incumplimientos de la política |
| **Importe pendiente de pago** | Valor total de las comisiones aprobadas pero no pagadas |

Estas estadísticas le ayudan a rastrear su carga de trabajo de revisión y a supervisar el impacto financiero de su programa de afiliados.

![Panel de comisiones](/static/core/admin/img/help/commission-management/commission-dashboard.webp)

## Visualización de comisiones

La lista de comisiones muestra todos los registros de comisiones en orden cronológico.

### Columnas de la lista

| Columna | Descripción |
|--------|-------------|
| **Afiliado** | Nombre y código único del afiliado |
| **Programa** | El programa de afiliados que generó esta comisión |
| **Pedido** | Número de pedido (haga clic para ver todos los detalles del pedido) |
| **Importe** | Valor de la comisión en la moneda de su tienda |
| **Estado** | Pendiente, Aprobada, Rechazada o Pagada |
| **Creada** | Cuándo se generó la comisión |

### Filtrado de comisiones

Use la barra lateral de filtros para acotar las comisiones:

- **Por estado** — Mostrar solo comisiones pendientes, aprobadas, rechazadas o pagadas
- **Por clic propio del cliente** — Mostrar comisiones con o sin un clic registrado por el cliente que realizó el pedido
- **Por afiliado** — Ver comisiones de un socio específico
- **Por programa** — Ver comisiones de un programa de afiliados en particular
- **Por rango de fechas** — Filtrar por fecha de creación

### Búsqueda de comisiones

Use la barra de búsqueda para encontrar comisiones específicas:

- Introduzca un **número de pedido** para encontrar una comisión de una venta específica
- Introduzca un **código de afiliado** para ver todas las comisiones de un socio

## Detalles de la comisión

Haga clic en cualquier comisión de la lista para ver todos sus detalles.

### Campos de detalle

La vista de detalle muestra:

- **Información del pedido** — Haga clic en el número de pedido para ver el pedido completo en una nueva pestaña, incluyendo artículos, dirección de envío, estado del pago y detalles del cliente
- **Información del afiliado** — Nombre, código, correo electrónico de pago y estado de membresía en el programa del afiliado
- **Detalles del programa** — Nombre del programa, tipo de comisión (porcentaje o fijo) y tasa de comisión
- **Marcas de tiempo** — Fecha de creación, fecha de aprobación/rechazo y fecha de pago
- **Sección de notas** — Notas internas visibles solo para los comerciantes (explicado a continuación)

Esta información le ayuda a verificar la legitimidad de la comisión antes de aprobarla.

## Aprobación de comisiones

Aprobar una comisión confirma que es válida y la añade al saldo disponible del afiliado, haciéndola elegible para el pago.

### Cuándo aprobar

Aprobe las comisiones cuando:

- **Pedido cumplido con éxito** — Producto enviado o bienes digitales entregados
- **Sin devoluciones ni reembolsos** — El cliente no ha solicitado una devolución (considere esperar de 14 a 30 días después del cumplimiento)
- **Se cumplen los estándares de calidad** — La venta cumple con los términos de su programa (p. ej., no es una auto-referencia, el cliente usó un método de pago genuino)
- **No se detecta fraude** — El pedido supera la detección de fraude (verifique IP, discrepancia entre dirección de facturación/envío, patrones de pedido inusuales)

### Cómo aprobar

**Aprobación de una sola comisión:**

1.

Vaya a **Marketing > Commissions**
2.

Haga clic en la comisión que desea aprobar
3.

Haga clic en el botón **Aprobar** en la parte superior de la página de detalles
4.

Opcionalmente, agregar una nota (por ejemplo, "Aprobado tras la entrega exitosa")
5.

El estado cambia a **Aprobado** y la comisión se agrega al saldo del afiliado

**Aprobación por lote:"

1. Navegue a **Marketing > Comisiones**
2. Marque las casillas junto a las comisiones que desee aprobar
3. Seleccione **Aprobar seleccionados** desde el menú desplegable **Acciones**
4. Haga clic en **Ir**
5. Todas las comisiones seleccionadas cambian al estado **Aprobado**

Las comisiones aprobadas aparecen en el panel de control del afiliado como saldo disponible y pueden incluirse en el próximo lote de pagos.

## Rechazo de comisiones

Rechazar una comisión la elimina del saldo del afiliado y la marca como no elegible para pago.

### Cuándo rechazar

Rechace las comisiones cuando:

- **Pedido fraudulento** - El pedido muestra señales de fraude (método de pago robado, coincidencia de IP no válida, el afiliado usa su propio enlace)
- **El cliente devolvió el producto** - El cliente devolvió los artículos para un reembolso completo
- **Problemas de calidad** - La venta no cumple con los términos del programa (por ejemplo, el afiliado violó las pautas de publicidad)
- **Violación de términos** - El afiliado usó métodos de promoción prohibidos (correo basura, compra de marcas registradas, relleno de cookies)
- **Pedido cancelado** - El cliente canceló antes de la cumplimentación

### Cómo rechazar

**Rechazo de una comisión individual:"

1. Navegue a **Marketing > Comisiones**
2. Haga clic en la comisión que desee rechazar
3. Haga clic en el botón **Rechazar** en la parte superior de la página de detalle
4. **Agregar una nota** explicando la razón (recomendado altamente para resolver disputas)
5. El estado cambia a **Rechazado"

**Rechazo por lote:"

1. Navegue a **Marketing > Comisiones**
2. Marque las casillas junto a las comisiones que desee rechazar
3. Seleccione **Rechazar seleccionados** desde el menú desplegable **Acciones**
4. Haga clic en **Ir**
5. Todas las comisiones seleccionadas cambian al estado **Rechazado"

Las comisiones rechazadas se eliminan del saldo del afiliado y no se pueden pagar. Permanecen visibles en el historial de comisiones para registro.

### Comisiones sin el clic propio del cliente

Antes de la versión 1.9.1, Spwig podía atribuir una comisión a un afiliado por un pedido de un cliente que nunca usó su enlace. Para encontrar estas comisiones:

1. Abra **Marketing > Comisiones**
2. Filtrar por **Estado: Pendiente** y **Clic del cliente: No registrado**
3. Revise los pedidos con su afiliado si no está seguro, ya que los verdaderos referidos de antes de la versión 1.9.1 no tienen registro de clic tampoco
4. Rechace los que el afiliado no ganó

Las comisiones que ya haya aprobado o pagado no se verán afectadas por la actualización.

## Acciones por lote

Las acciones por lote le permiten aprobar o rechazar múltiples comisiones a la vez, ahorrando tiempo al procesar lotes grandes.

### Uso de acciones por lote

1. Navegue a **Marketing > Comisiones**
2. Filtre la lista para mostrar solo las comisiones que desee procesar (por ejemplo, filtre por estado **Pendiente**)
3. Marque la casilla junto a cada comisión, o haga clic en la casilla de encabezado para seleccionar todas las de la página actual
4. Elija una acción desde el menú desplegable **Acciones**:
   - **Aprobar seleccionados** - Marque todas las comisiones seleccionadas como aprobadas
   - **Rechazar seleccionados** - Marque todas las comisiones seleccionadas como rechazadas
5. Haga clic en **Ir**
6. Revise el mensaje de confirmación que muestra cuántas comisiones se actualizaron

### Procesamiento eficiente por lote

- **Filtrar por programa** - Aprobar todas las comisiones de un afiliado de confianza de alto rendimiento de una vez
- **Filtrar por rango de fechas** - Procesar comisiones mayores de 14 días (pasado tu ventana de devolución)
- **Revisar por separado las de alto valor** - Usar acciones por lote para comisiones pequeñas, revisar manualmente las grandes

## Notas de comisiones

El campo de notas le permite documentar sus decisiones y comunicarse con su equipo.

### Añadir notas

Las notas se pueden añadir:

- **Durante la aprobación** - Haga clic en la comisión, añada una nota en el campo de notas y luego haga clic en **Aprobar**
- **Durante el rechazo** - Añada una nota explicando la razón del rechazo
- **En cualquier momento** - Haga clic en la comisión, añada o edite la nota en el campo de notas y guarde

### Cuándo usar notas

Preserve all markdown formatting, image paths, code blocks, and technical terms.

- **Comisiones rechazadas** — Documente siempre el motivo ("El cliente devolvió el pedido #12345 el 2/10/26")
- **Comisiones de alto valor** — Anote los pasos de verificación realizados ("Entrega verificada mediante seguimiento #ABC123")
- **Comisiones en disputa** — Documente la comunicación con el afiliado
- **Patrones de fraude** — Anote la actividad sospechosa para referencia futura

Las notas son **solo internas** — los afiliados no pueden verlas. Sirven como su herramienta de registro.

## Flujo de comisiones

Este es el flujo de trabajo completo para la gestión de comisiones:

```
Order Placed → Commission Created (Pending)
                      ↓
              Merchant Reviews
                      ↓
                ┌─────┴─────┐
                ↓           ↓
            Approved     Rejected
                ↓           ↓
        Ready for Payout  Not Payable
                ↓
        Included in Payout
                ↓
              Paid
```

**Ejemplo de cronología:**

- **Día 1:** El cliente realiza un pedido de $100 a través de un enlace de afiliado → Se crea una comisión de $10 (Pendiente)
- **Día 15:** El pedido se cumple y ha pasado el plazo de devolución → El comerciante aprueba la comisión
- **Día 20:** El comerciante procesa el lote de pagos mensual → El estado de la comisión cambia a Pagada
- **Día 21:** El afiliado recibe el pago a través de PayPal

## Mejores prácticas

### Plazo de revisión

Establezca un horario de revisión constante:

- **Revisiones diarias** — Procese las comisiones pendientes cada mañana (recomendado para programas de alto volumen)
- **Revisiones semanales** — Reserve tiempo cada lunes para aprobar las comisiones de la semana anterior
- **Revisiones quincenales** — Alinee con su calendario de pagos (apruebe comisiones a mitad de mes, procese pagos a fin de mes)

### Controles de garantía de calidad

Antes de aprobar las comisiones, verifique:

1. **El pedido está cumplido** — Compruebe el estado del pedido en la administración
2. **El pago está confirmado** — Verifique que el método de pago se haya procesado con éxito
3. **Ha pasado el plazo de devolución** — Espere de 14 a 30 días después de la entrega para tener en cuenta las devoluciones
4. **Sin banderas de fraude** — Revise el pedido en busca de patrones sospechosos (direcciones no coincidentes, países de alto riesgo, múltiples pedidos desde la misma IP)
5. **El afiliado está en buen estado** — Revise el historial del afiliado en busca de fraudes o infracciones anteriores

### Prevención del fraude

Vigile estas señales de alerta:

- **Autoreferencias** — Un afiliado que realiza pedidos utilizando su propio enlace de seguimiento
- **Cookie stuffing** — Una relación anormalmente alta entre clics y conversiones con valores de pedido bajos
- **Pedidos duplicados** — Múltiples pedidos del mismo cliente/IP a través del mismo enlace de afiliado
- **Desajustes de geolocalización** — Un afiliado en el País A que genera ventas exclusivamente en el País B
- **Revocaciones de cargo** — Alta tasa de revocaciones de cargo en pedidos referidos por afiliados

Si detecta fraude, **rechace las comisiones** y considere terminar la membresía del afiliado en el programa.

### Comunicación con los afiliados

- **Establezca expectativas** — Documente claramente su política de aprobación de comisiones en los términos del programa
- **Sea transparente** — Si rechaza comisiones, considere enviar un correo electrónico al afiliado explicando por qué (use las notas como referencia)
- **Responda a las disputas** — Si un afiliado cuestiona un rechazo, revise las notas y los detalles del pedido
- **Publique directrices** — Cree una página "Política de Aprobación de Comisiones" en su portal de afiliados para evitar confusiones

## Consejos

- Apruebe las comisiones **después de que cierre su período de devoluciones** (típicamente 14-30 días) para evitar aprobar pedidos que los clientes devuelven posteriormente
- Utilice **acciones masivas con filtros** para procesar eficientemente las comisiones de afiliados de confianza, mientras revisa manualmente a nuevos socios o aquellos de alto riesgo
- Documente las razones de rechazo en el **campo de notas**: esto le protege si un afiliado impugna la decisión y le ayuda a identificar patrones
- Vigile las **auto-referencias**: es una infracción común en la que los afiliados usan sus propios enlaces para ganar comisiones en compras personales
- Establezca un **umbral mínimo de aprobación**: por ejemplo, apruebe automáticamente comisiones menores a $10, pero revise manualmente cualquier cantidad superior a $50 para equilibrar la eficiencia con el riesgo
- Cree una **lista de verificación de fraude**: estandarice su proceso de revisión con una lista de señales de alerta (desajustes de IP, patrones de pedidos sospechosos, métodos de pago de alto riesgo)
- Monitoree las **tasas de rechazo por afiliado**: si un afiliado tiene muchos rechazos, puede indicar fraude o la necesidad de capacitación adicional sobre los términos del programa