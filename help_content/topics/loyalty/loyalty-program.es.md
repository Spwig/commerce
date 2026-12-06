---
title: Programa de Fidelización
---

El Programa de Fidelización le permite recompensar a los clientes por sus compras e interacciones mediante un sistema basado en puntos. Los clientes ganan puntos, avanzan de nivel y canjean recompensas. Navegue a **Marketing > Programa de Fidelización** en la barra lateral de administración.

![Panel de fidelización](/static/core/admin/img/help/loyalty-program/loyalty-dashboard.webp)

## Panel de Fidelización

El panel ofrece una visión general completa de su programa de fidelización:

### Métricas Clave

- **Total de Miembros** — Total de clientes inscritos
- **Miembros Activos (30d)** — Miembros que ganaron o canjearon puntos en los últimos 30 días
- **Puntos Pendientes** — Total de puntos no canjeados de todos los miembros
- **Tasa de Canje** — Porcentaje de puntos ganados que han sido canjeados
- **Puntos Ganados (30d)** — Puntos ganados en los últimos 30 días
- **Puntos Canjeados (30d)** — Puntos canjeados en los últimos 30 días
- **Promedio de Puntos/Miembro** — Saldo promedio de puntos por miembro
- **Reglas Activas** — Número de reglas de ganancia actualmente activas

### Acciones Rápidas

El panel tiene tarjetas de acceso directo para gestionar todos los aspectos del programa:
- **Miembros** — Ver y gestionar miembros del programa de fidelización
- **Niveles** — Configurar niveles de membresía
- **Recompensas** — Configurar el catálogo de recompensas
- **Canjes** — Ver el historial de canjes
- **Reglas** — Configurar cómo se ganan los puntos
- **Insignias** — Gestionar insignias de logros
- **Campañas** — Ejecutar campañas especiales de fidelización
- **Segmentos** — Crear segmentos de miembros para segmentación

### Gráficos y Analítica

- **Tendencia de Inscripción de Miembros** — Inscripciones de nuevos miembros a lo largo del tiempo
- **Puntos Ganados vs Canjeados** — Seguimiento del equilibrio del flujo de puntos
- **Distribución por Niveles** — Ver cómo se distribuyen los miembros entre los niveles

## Configuración del Programa

### Paso 1: Crear Niveles

Los niveles definen los niveles de membresía con beneficios crecientes:

1. Navegue a **Fidelización > Niveles**
2. Cree niveles como Bronce, Plata, Oro, Platino
3. Para cada nivel, configure:
   - **Nombre** — Nombre de visualización del nivel
   - **Rango** — Orden de clasificación (rango más bajo = nivel más bajo, p. ej., Bronce = 1, Plata = 2)
   - **Color** — Color de acento visual mostrado en las insignias de los miembros
   - **Puntos Ganados Mínimos** — Puntos ganados de por vida para calificar para este nivel
   - **Gasto Mínimo** — Monto total de gasto para calificar para este nivel
   - **Pedidos Mínimos** — Número de pedidos para calificar para este nivel
   - **Multiplicador de Puntos** — Tasa de ganancia adicional para los miembros de este nivel (p. ej., 2.0 = 2x puntos)

Un miembro califica para un nivel si se cumple **cualquiera** de los tres umbrales. Puede usar solo un umbral o combinar los tres.

### Paso 2: Configurar Reglas de Ganancia

Las reglas definen cómo los clientes ganan puntos:

1. Navegue a **Fidelización > Reglas**
2. Cree reglas utilizando uno de los cuatro tipos de regla:

| Tipo de Regla | Descripción | Ejemplo |
|-----------|-------------|---------|
| **Gasto** | Puntos por cantidad gastada | 1 punto por $1 |
| **Artículo** | Puntos por artículo comprado | 50 puntos por producto en una categoría específica |
| **Acción** | Puntos por una acción específica | 200 puntos por registrarse |
| **Evento** | Puntos por un evento del calendario | Puntos bono por cumpleaños |

3. Configure ajustes adicionales de la regla:
   - **Ámbito / Filtros de Ámbito** — Limitar la regla a productos, categorías o niveles de clientes específicos
   - **Monto Mínimo del Pedido** — Valor mínimo del carrito para que la regla se aplique
   - **Niveles Permitidos** — Restringir la regla a niveles de membresía específicos
   - **Es Exclusiva** — Cuando está habilitada, esta regla no se puede acumular con otras reglas
   - **Días de Puntos Pendientes** — Número de días antes de que los puntos ganados estén disponibles (útil para tener en cuenta los plazos de devolución)
   - **Días de Expiración de Puntos** — Número de días después de la ganancia antes de que los puntos expiren (dejar en blanco para que no expiren)
   - **Fecha de Inicio / Fin** — Restringir la regla a un rango de fechas

### Paso 3: Configurar Recompensas

Las recompensas son lo que los clientes pueden canjear con sus puntos:

1. Navegue a **Fidelización > Recompensas**
2. Cree recompensas como:
   - **Cupón de $5 de Descuento** — 500 puntos
   - **Envío Gratis** — 300 puntos
   - **10% de Descuento** — 1000 puntos

> **Las recompensas de Código de Descuento no se pueden canjear en este momento.** Una recompensa con **Tipo de Recompensa** configurado como **Código de Descuento** — como los ejemplos de Cupón de $5 de Descuento o Descuento del 10% anteriores — actualmente falla al canjearse.

El miembro ve un error claro y sus puntos se devuelven automáticamente a su saldo, por lo que no se pierde nada, pero la recompensa aún no es utilizable.

Esta es una corrección deliberada: el canje solía informar éxito mientras restaba puntos en silencio y no emitía nada.

Si los miembros mencionan que un canje "no funciona", es esto — no un problema nuevo.

Las recompensas de descuento volverán a funcionar en una próxima versión.

Esto no afecta a los premios de Envío Gratis, Producto Gratis o Experiencia/Beneficio.

### Paso 4: Crear Insignias (Opcional)

Las insignias reconocen los logros de los clientes:

1. Vaya a **Loyalty > Badges**
2. Cree insignias para hitos:
   - **Primera Compra** — Otorgada después del primer pedido
   - **Gran Gastador** — Otorgada después de gastar $500 o más
   - **Cliente Leal** — Otorgada después de 10 pedidos

Las insignias pueden incluir otorgamientos de puntos bonus al ser obtenidas.

## Gestión de Miembros

### Lista de Miembros

Vea todos los miembros del programa de lealtad con su:
- Nivel y estado actual
- Saldo de puntos
- Fecha de inscripción
- Actividad reciente

### Mayores Ganadores de Puntos

El panel destaca a sus miembros más activos con una clasificación que muestra el rango, nombre, nivel y puntos ganados en el período.

### Transacciones Recientes

Un registro de transacciones muestra toda la actividad reciente de puntos. Los tipos de transacción incluyen:

| Tipo | Significado |
|------|---------|
| **Ganar** | Puntos acreditados por una compra calificada o regla |
| **Canjear** | Puntos gastados en una recompensa |
| **Bonus** | Puntos adicionales de una insignia, campaña u otorgamiento manual |
| **Ajuste** | Corrección manual de puntos realizada por un miembro del personal |
| **Revocar** | Puntos eliminados (p. ej., después de la cancelación de un pedido) |
| **Vencer** | Puntos que han superado su fecha de vencimiento |

### Ajustes Manuales de Puntos

Puede agregar o restar puntos manualmente para cualquier miembro:

1. Abra la página de detalles del miembro
2. Haga clic en **Ajustar Puntos**
3. Ingrese la cantidad de puntos (positivo para agregar, negativo para restar)
4. Ingrese un motivo para el ajuste
5. Haga clic en **Guardar**

El ajuste se registra como una transacción y es visible en el historial de transacciones del miembro.

## Campañas

Las campañas de lealtad le permiten ejecutar promociones especiales:
- **Fines de semana de puntos dobles** — Aumente temporalmente las tasas de ganancia
- **Eventos de puntos bonus** — Otorgue puntos adicionales por acciones específicas
- **Promociones de ascenso de nivel** — Baje el umbral para el avance de nivel

## Consejos

- Comience con reglas de ganancia simples (1 punto por cada $1 gastado) y expándalas con el tiempo.
- Establezca umbrales de recompensa alcanzables para mantener a los miembros comprometidos — si las recompensas parecen inalcanzables, los miembros pierden el interés.
- Use insignias para gamificar la experiencia y fomentar comportamientos específicos.
- Monitoree la Tasa de Canje — un programa saludable tiene una tasa de canje del 10-30%.
- Ejecute campañas durante períodos de baja actividad para aumentar el compromiso.
- Use el gráfico de Puntos Ganados vs. Canjeados para asegurarse de que su programa sea sostenible.