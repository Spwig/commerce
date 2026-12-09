---
title: Creando programas de afiliados
---

Los programas de afiliados definen cómo ganan comisiones sus socios cuando envían clientes a su tienda. Cada programa tiene su propia estructura de comisión, reglas de seguimiento y límites de pago. Puede crear varios programas para atender diferentes segmentos de afiliados: por ejemplo, influencers, creadores de contenido o socios de referidos en masa.

![Lista de programas](/static/core/admin/img/help/creating-affiliate-programs/programs-list.webp)

## Componentes del programa

Todo programa de afiliados consta de:

- **Nombre y descripción** — Identifique el programa y explique su funcionamiento a los afiliados
- **Estructura de comisión** — Cuánto ganan los afiliados por venta (porcentaje o monto fijo)
- **Vigencia de la cookie** — Durante cuántos días el seguimiento de referidos permanece activo tras un clic (1-365 días)
- **Aprobación automática** — Si los nuevos afiliados se unen automáticamente o requieren revisión manual
- **Límite de pago mínimo** — Cuánto deben ganar los afiliados antes de solicitar un pago
- **Estado** — Activo, pausado o archivado

## Tipos de comisión

Elija entre dos modelos de comisión al crear su programa:

| Tipo | Cómo funciona | Cuándo usarlo | Cálculo de ejemplo |
|------|---------------|---------------|--------------------|
| **Porcentaje** | El afiliado gana un porcentaje de lo que pagó el cliente por los productos, tras todos los descuentos | Recompensas escalables que crecen con el valor del pedido | 10% de un pedido de $150 = $15 de comisión |
| **Monto fijo** | El afiliado gana un monto fijo por venta | Costos predecibles; ideal para productos de alto volumen y bajo margen | $25 por venta, sin importar el valor del pedido |

**Comisiones por porcentaje** se escalan naturalmente: los afiliados ganan más cuando envían clientes de alto valor. Esto alinea sus incentivos con los suyos y es el modelo más común (generalmente del 5 al 15%).

El porcentaje se calcula sobre el valor de venta, no sobre el precio de lista: tras los precios de venta, precios para miembros y cupones, y sin envío, impuestos y tarjetas de regalo en el pedido. Por ejemplo, un cliente compra productos por $150 con un cupón del 50%. Una comisión del 10% sería de $7,50. Pagar con una tarjeta de regalo o crédito de la tienda no cambia la comisión.

**Comisiones fijas** funcionan bien para servicios, suscripciones o programas de referidos en masa donde desee costos predecibles por venta. Son fáciles de entender y presupuestar, pero podrían no compensar adecuadamente a los afiliados que traigan pedidos grandes.

## Creando un programa

Navegue hasta **Marketing > Programas de afiliados** y haga clic en **+ Añadir programa**.

### Configuración paso a paso

1. **Nombre del programa**
   Ingrese un nombre descriptivo visible para los afiliados (por ejemplo, "Programa de socios" o "Nivel de influencers").

2. **Slug**
   Un identificador amigable para URLs generado automáticamente a partir del nombre. Se usa en URLs e referencias internas. Puede personalizarlo si es necesario.

3. **Descripción**
   Texto opcional explicando los beneficios y términos del programa. Los afiliados lo ven al revisar los programas a los que pueden unirse.

4. **Tipo de comisión**
   Seleccione **Porcentaje** o **Monto fijo**.

5. **Valor de la comisión**
   - Para porcentaje: Ingrese un valor entre 0 y 100 (por ejemplo, `10` para 10%)
   - Para monto fijo: Ingrese el monto en dólares por venta (por ejemplo, `25.00` para $25)

6. **Días de vigencia de la cookie**
   Durante cuántos días dura la cookie de seguimiento (1-365). Vea la sección siguiente para orientación.

7. **Aprobación automática de afiliados**
   - **Seleccionado** — Los nuevos afiliados se unen automáticamente
   - **No seleccionado** — Usted revisa y aprueba manualmente cada solicitud

8. **Pago mínimo**
   El saldo mínimo que debe acumular un afiliado antes de solicitar un pago (por ejemplo, `50.00` para $50).

9. **Estado**
   Establezca en **Activo** para aceptar nuevos afiliados y seguir el seguimiento de referidos.

10. **Guarde** el programa.

## Explicación de la vigencia de la cookie

La vigencia de la cookie determina durante cuánto tiempo Spwig recuerda que un cliente hizo clic en un enlace de referencia de un afiliado.

### Cómo funciona

1.

Un cliente hace clic en el enlace de un afiliado
2.

Spwig establece una cookie de seguimiento en el navegador del cliente
3.

Si el cliente completa una compra **dentro de la vigencia de la cookie**, el pedido se atribuye al afiliado
4.

Si la cookie expira antes de la compra, el afiliado no gana una comisión

### Elegir una duración

| Duración | Caso de uso | Escenario típico |
|----------|----------|------------------|
| **1–7 días** | Compras impulsivas, ventas flash | Productos de consumo de alta rotación, ofertas con plazo limitado |
| **30 días** | E-commerce estándar | Venta al por menor en línea general, recomendación predeterminada |
| **60–90 días** | Compras consideradas | Productos de mayor valor, B2B, servicios |
| **180+ días** | Ciclos de ventas largos | Software empresarial, suscripciones, productos de lujo |

**El estándar de la industria es de 30 días.** Esto equilibra la atribución justa para los afiliados con los límites prácticos de seguimiento. Las duraciones más cortas favorecen a los clientes que se convierten rápidamente; las duraciones más largas dan tiempo a los clientes para investigar y regresar para completar su compra.

### Nota técnica

La duración de la cookie solo afecta a la **atribución**. Las comisiones aprobadas permanecen válidas indefinidamente: la duración de la cookie solo determina si un pedido se atribuye al afiliado desde el principio.

## Configuración de aprobación automática

La configuración de aprobación automática controla si las nuevas solicitudes de afiliación requieren revisión manual.

### Cuándo activar la aprobación automática

- **Programas públicos** — Quieres crecer tu base de afiliados rápidamente sin cuellos de botella
- **Productos de bajo riesgo** — El fraude o el riesgo de marca es mínimo
- **Programas de alto volumen** — Esperas muchas solicitudes y no puedes revisarlas manualmente

### Cuándo requerir revisión manual

- **Programas con invitación** — Solo aceptas socios previamente revisados
- **Programas premium** — Altas tasas de comisión o beneficios exclusivos
- **Productos sensibles a la marca** — Necesitas asegurarte de que los afiliados se alineen con tus valores de marca
- **Prevención de fraude** — Quieres filtrar cuentas sospechosas

### Consideraciones de seguridad

La revisión manual de afiliados ayuda a prevenir:
- Esquemas de referidos propios (afiliados creando cuentas falsas para ganar comisiones)
- Violaciones de marcas registradas (afiliados que cotizan en términos de marca en búsquedas pagadas)
- Desalineación de marca (afiliados promocionando tus productos en contextos inapropiados)

Para la mayoría de las tiendas, es más seguro iniciar con la **aprobación manual**. Puedes habilitar la aprobación automática más tarde una vez que hayas establecido patrones de confianza.

## Límite de pago mínimo

El límite de pago mínimo evita la sobrecarga administrativa de procesar muchos pagos pequeños.

### Por qué establecer un límite mínimo

- **Reduce las tarifas de transacción** — Los procesadores de pagos cobran por transacción, por lo que agrupar los pagos ahorra dinero
- **Simplifica la contabilidad** — Menos eventos de pago significan menos trabajo de conciliación
- **Estándar de la industria** — La mayoría de los programas de afiliación tienen límites mínimos ($25–$100)

### Límites típicos

| Límite | Caso de uso |
|-----------|----------|
| **$25–$50** | Programas de alto volumen donde los afiliados alcanzan el límite rápidamente |
| **$50–$100** | Límite estándar para la mayoría de los programas |
| **$100–$200** | Programas premium o pagos internacionales con altas tarifas de procesamiento |

### Equilibrio entre la satisfacción del afiliado

Establecer el límite **demasiado alto** frustra a los afiliados que pueden esperar meses para recibir su primer pago. Establecerlo **demasiado bajo** crea una carga administrativa y come tus márgenes con tarifas.

**Recomendación:** Comienza en $50. Esto es lo suficientemente bajo como para que los afiliados activos lo alcancen dentro de sus primeras ventas, pero lo suficientemente alto como para agrupar los pagos de manera eficiente.

### Sin límite máximo

No hay límite máximo: los afiliados pueden acumular ganancias indefinidamente antes de solicitar un pago. Algunos afiliados prefieren agrupar sus solicitudes trimestral o anualmente para planificación fiscal.

## Gestión del estado del programa

Los programas pueden tener uno de tres estados:

| Estado | Descripción | Comportamiento |
|--------|-------------|----------|
| **Activo** | El programa está en ejecución | Acepta nuevos afiliados, rastrea referencias y calcula comisiones |
| **Pausado** | Desactivado temporalmente | Los afiliados existentes permanecen, pero no hay nuevas inscripciones; las cookies de referencia existentes siguen funcionando |
| **Archivado** | Cerrado permanentemente | No se aceptan nuevos afiliados ni se rastrean nuevas referencias; los datos históricos se conservan para informes |

### Cuándo pausar un programa

- Estás revisando las tasas de comisión o los términos
- Has superado el presupuesto para pagos a afiliados este trimestre
- Estás probando una nueva estructura de programa y deseas evitar que nuevos afiliados se unan al antiguo

Los programas pausados siguen respetando las cookies de seguimiento existentes y las comisiones pendientes; solo estás evitando que nuevos afiliados se unan.

### Cuándo archivar un programa

- Has reemplazado el programa con una nueva estructura
- El programa tenía una duración limitada (p. ej., campaña estacional)
- Estás consolidando varios programas en uno

Los programas archivados permanecen en la base de datos para informes históricos, pero se eliminan de las vistas de gestión activa.

## Programas de ejemplo

### Ejemplo 1: Programa de influencers (Porcentaje)

| Campo | Valor |
|-------|-------|
| Nombre | Programa de influencers |
| Tipo de comisión | Porcentaje |
| Valor de la comisión | 10 |
| Duración de la cookie (días) | 30 |
| Aprobación automática | Desmarcado (revisión manual) |
| Pago mínimo | 50.00 |
| Estado | Activo |

**Caso de uso:** Reclutar influencers de redes sociales y creadores de contenido. La comisión del 10 % escala con el valor del pedido, recompensando a los afiliados que atraen a clientes con alto gasto. La aprobación manual garantiza que evalúes la audiencia y la alineación de marca de cada influencer.

### Ejemplo 2: Programa de referencias masivas (Fijo)

| Campo | Valor |
|-------|-------|
| Nombre | Programa de socios de referencia |
| Tipo de comisión | Cantidad fija |
| Valor de la comisión | 25.00 |
| Duración de la cookie (días) | 7 |
| Aprobación automática | Marcado |
| Pago mínimo | 100.00 |
| Estado | Activo |

**Caso de uso:** Colaborar con sitios de ofertas, agregadores de cupones y redes de referencia que generan un alto volumen. La comisión fija de 25 USD mantiene los costos predecibles, y la corta duración de la cookie (7 días) se dirige a conversores rápidos. La aprobación automática está habilitada, ya que estos socios generalmente se sirven a sí mismos.

### Ejemplo 3: Socio premium (Alto porcentaje)

| Campo | Valor |
|-------|-------|
| Nombre | Nivel de socio premium |
| Tipo de comisión | Porcentaje |
| Valor de la comisión | 15 |
| Duración de la cookie (días) | 90 |
| Aprobación automática | Desmarcado |
| Pago mínimo | 200.00 |
| Estado | Activo |

**Caso de uso:** Programa exclusivo para afiliados de alto rendimiento o socios estratégicos. Una comisión más alta (15 %) recompensa su tráfico de calidad, y la duración de la cookie de 90 días se adapta a ciclos de consideración más largos. Solo aprobación manual: este es un nivel de solo invitación.

## Consejos

- Comienza con una **comisión por porcentaje** (5–15 %) para la mayoría de los programas; es más fácil de explicar a los afiliados y escala naturalmente con el valor del pedido.
- Usa una **duración de cookie de 30 días** como línea base; es el estándar de la industria y equilibra la atribución justa con los límites prácticos de seguimiento.
- Habilita la **aprobación manual** inicialmente para evaluar a los afiliados, y luego cambia a la aprobación automática una vez que hayas establecido patrones de confianza y controles de fraude.
- Establece tu **pago mínimo** entre 50 y 100 USD para equilibrar la satisfacción del afiliado (no demasiado alto para alcanzar) con la eficiencia administrativa (no demasiados pagos pequeños).
- Crea **programas separados** para diferentes segmentos de afiliados (influencers, sitios de contenido, agregadores de ofertas) para que puedas rastrear el rendimiento y ajustar las comisiones de forma independiente.
- Monitorea el **panel de analíticas** regularmente para identificar afiliados de alto rendimiento y ajustar las tasas de comisión para retener a los socios principales.