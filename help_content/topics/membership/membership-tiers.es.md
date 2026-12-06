---
title: Configuración de niveles de membresía
---

Un nivel es la base de su programa de membresía. Define cuánto pagan los miembros de ese nivel, si la inscripción tiene algún costo, si los clientes se unen de inmediato o necesitan su aprobación, y cuántas invitaciones puede emitir un miembro. Esta guía recorre todos los campos del formulario de nivel.

Vaya a **Membresía > Niveles** y haga clic en **Agregar nivel de membresía** (o **Nuevo nivel** desde el panel de control).

![Formulario de nivel de membresía](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

## Detalles básicos

| Campo | Descripción |
|---|---|
| **Nombre** | Nombre del nivel, visible para los clientes (p. ej. `VIP`, `Trade`, `Friends & Family`) |
| **Slug** | Identificador apto para URL, autocompletado a partir del nombre |
| **Descripción** | Notas opcionales mostradas a los clientes en la página Mi membresía |
| **Rango** | Los números más altos tienen prioridad — consulte [Resumen de membresía](membership-overview) para saber por qué es importante |
| **Icono** | Una clase de icono de Font Awesome (p. ej. `fa-crown`) utilizada en la insignia del nivel |
| **Color** | Un color hexadecimal (p. ej. `#C9A227`) utilizado para la insignia del nivel |
| **Habilitado** | Desmarque para pausar el nivel — los miembros conservan su estado, pero nadie puede unirse y su descuento deja de ofrecerse |

## Precios

El campo **Modo de precios** determina cómo (y si) este nivel obtiene un precio mejor que el resto:

| Modo | Qué hace |
|---|---|
| **Sin precios de miembro** | El nivel existe solo para acceso restringido — sin cambio de precio |
| **Porcentaje de descuento sobre el precio regular** | Cada producto elegible se descuenta según el **Porcentaje de descuento** que establezca (0–100) |
| **Lista de precios por producto** | Establece un precio explícito para cada producto individualmente, bajo **Membresía > Precios de miembros** |

Si elige **Porcentaje de descuento sobre el precio regular**, complete **Porcentaje de descuento** — por ejemplo, `15` para un 15% de descuento. Si elige **Lista de precios por producto**, el campo de porcentaje de descuento se ignora; en su lugar, vaya a [Precios exclusivos para miembros](member-pricing) para establecer precios producto por producto.

Un nivel controla los **precios** y quién califica — no lleva sus propias configuraciones de visibilidad. Si un no miembro puede ver o comprar un producto se configura por separado, por producto (o en toda la tienda) bajo **Membresía > Restricciones de productos**, y opcionalmente puede requerir un nivel específico — consulte [Restricciones exclusivas para miembros](membership-gates).

## Membresía de pago

Marque **Membresía de pago** para vender este nivel como una suscripción recurrente en lugar de otorgarlo gratis. Una vez marcado, elija un **Plan de suscripción** desde el menú desplegable — este es el mismo motor de planes de suscripción utilizado en otras partes de Spwig (consulte [Planes de suscripción](subscription-plans)). Un cliente se une a un nivel de pago suscribiéndose a ese plan; Spwig luego otorga y revoca la membresía automáticamente a medida que cambia el estado de la suscripción — no necesita hacer nada más para mantenerlos sincronizados. Consulte [Convertir clientes en miembros](managing-members) para ver exactamente cómo funciona y cómo otorgar manualmente un nivel de pago a un cliente.

Deje **Membresía de pago** desmarcado para un nivel gratuito — los clientes pueden unirse ellos mismos con un clic.

## Inscripción e invitaciones

Esta sección controla cómo los clientes acceden al nivel.

| Campo | Descripción |
|---|---|
| **Requiere aprobación para unirse** | Los clientes no pueden unirse directamente a un nivel gratuito. Hacen clic en **Solicitar acceso** y usted los aprueba o rechaza bajo **Membresía > Solicitudes**. Déjelo desmarcado para permitir que los clientes se unan a niveles gratuitos de inmediato. No tiene efecto en niveles de pago, que se unen mediante suscripción. |
| **Cuota de invitaciones de miembro** | Cuántas invitaciones puede tener pendientes a la vez cada miembro de este nivel. `0` (el valor predeterminado) significa que los miembros no pueden invitar a nadie. |
| **Las invitaciones de miembros requieren aprobación** | Cuando está marcado, un amigo que acepta la invitación de un miembro pasa a su cola de aprobación en lugar de convertirse en miembro de inmediato. |

Consulte [Aprobación de solicitudes de membresía](membership-requests) e [Invitar personas a un nivel de membresía](membership-invitations) para los flujos de trabajo completos.

## Enlaces y metadatos

La sección colapsada **Enlaces** contiene un **nivel de lealtad vinculado** opcional: un referente cruzado a un nivel en su programa de puntos de lealtad, solo para su contabilidad interna; no se sincroniza automáticamente.

La sección colapsada **Meta** muestra la referencia interna UUID del nivel y las marcas de tiempo, que normalmente no necesitará tocar.

## Consejos

- Asigne a un plan de suscripción de pago un intervalo de facturación que coincida con la forma en que realmente desearía retener a los miembros: el mensual es el más fácil de empezar y el más fácil de cancelar si es necesario ajustar los precios.
- Un nivel con el **modo de precios** establecido en **Sin precios para miembros** sigue siendo útil por sí solo: úselo para un nivel de acceso puro, como "Acceso anticipado", restringido a través de las **Puertas de producto** en lugar de a través del precio.
- Elija números de rango con espacios (10, 20, 30) en lugar de números consecutivos, para que pueda insertar un nuevo nivel entre dos existentes sin tener que renumerar todo.
- Cambiar el modo de precios de un nivel o el porcentaje de descuento surte efecto de inmediato para cada miembro existente de dicho nivel: no es necesario guardar nuevamente las membresías individuales.
- Los miembros existentes de un nivel inhabilitado mantienen su estado de membresía, pero ambos [Precios para miembros](member-pricing) y [Puertas para miembros](membership-gates) dejan de considerarlos como elegibles: inhabilite un nivel solo cuando esté listo para eso.