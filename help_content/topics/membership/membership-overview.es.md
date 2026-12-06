---
title: Resumen de membresías
---

Membresías te permite operar un club de miembros sobre tu tienda. Crea uno o más **niveles** — como un nivel gratuito "Amigos y Familia" o un nivel de pago "VIP" — y otorga a los clientes de cada nivel precios más bajos, acceso exclusivo a ciertos productos, o ambos. A diferencia del programa de lealtad (que los clientes ganan al gastar), una membresía se **otorga**: por ti, mediante un registro autoservicio, o al suscribirse a un plan de pago.

![Panel de control de membresías](/static/core/admin/img/help/membership-overview/membership-dashboard.webp)

## Dónde encontrar Membresías

Membresías tiene su propio grupo en la barra lateral de administración, con seis áreas debajo:

| Elemento de la barra lateral | Para qué sirve |
|---|---|
| **Membresías** (el grupo en sí) | Abre el panel de control — una vista general de tu programa de membresías |
| **Miembros** | La lista de todos los clientes que alguna vez tuvieron una membresía y su estado actual |
| **Niveles** | Crea y configura los niveles a los que los clientes pueden pertenecer |
| **Precios de miembros** | Precios explícitos por producto para niveles que usan una lista de precios en lugar de un descuento porcentual |
| **Restricciones de productos** | Reglas por producto sobre lo que los no miembros pueden ver o comprar |
| **Invitaciones** | Invita a personas a un nivel por correo electrónico y ve las invitaciones que tus miembros han enviado |
| **Solicitudes** | La cola de aprobación para clientes que pidieron unirse a un nivel que requiere aprobación |

Haz clic en **Membresías** en la barra lateral para llegar al panel de control mostrado arriba. Las cuatro tarjetas de estadísticas muestran tu número total de miembros, cuántos están actualmente **Activos**, cuántos están **Pendientes** y cuántos niveles tienes habilitados. Debajo de eso, la sección **Niveles** lista cada nivel con su modo de precios y número de miembros, y **Miembros recientes** muestra las últimas concesiones con su estado. Los botones **Nuevo nivel** y **Todos los miembros** en la parte superior son accesos directos a las dos listas de administración que más usarás.

## Cómo se elige un nivel

Un cliente solo puede pertenecer a una membresía a la vez, pero tus niveles son independientes entre sí — podrías tener un nivel gratuito y varios de pago. Cada nivel tiene un **Rango**: si alguna vez diseñas un escenario en el que un cliente podría calificar para más de un nivel, el nivel con el rango más alto es el que Spwig trata como autoritativo. En la práctica, ya que un cliente mantiene un único registro de membresía, el rango importa principalmente para tu propia planificación — asigna el número de rango más alto a tu mejor nivel, el más exclusivo.

El efecto de una membresía en los precios y la visibilidad nunca se basa en una bandera almacenada de "es miembro" — Spwig siempre vuelve a verificar el registro en vivo (su estado y fecha de vencimiento, y la suscripción vinculada para niveles de pago) en el momento en que se muestra un precio o se intenta una compra. Eso significa que una suscripción vencida o una membresía cancelada deja de desbloquear los precios de miembros inmediatamente, sin nada que limpiar después.

## Las cuatro cosas que controla un programa de membresías

1. **Precios** — los miembros pueden pagar menos que el precio público. Consulta [Configuración de niveles de membresía](membership-tiers) para saber cómo configurarlo por nivel, y [Precios exclusivos para miembros](member-pricing) para saber cómo se calcula y cobra el descuento.
2. **Visibilidad y acceso a la compra** — puedes ocultar un precio, bloquear una compra u ocultar un producto por completo para los no miembros. Consulta [Restricciones exclusivas para miembros](membership-gates).
3. **Quién se convierte en miembro** — lo otorgas desde la lista de Clientes, el cliente se une por sí mismo, tú o tus miembros envían una invitación, o el cliente pide unirse y tú lo apruebas. Consulta [Conversión de clientes a miembros](managing-members), [Invitación de personas a un nivel de membresía](membership-invitations) y [Aprobación de solicitudes de membresía](membership-requests).
4. **Membresía de pago mediante suscripción** — un nivel puede venderse como un plan de suscripción recurrente, con la membresía otorgada y revocada automáticamente a medida que cambia el estado de la suscripción.

## Consejos

- Comience con un nivel gratuito antes de crear los de pago: es la forma más rápida de confirmar que sus opciones de precios y restricciones se ven correctas para un cliente real antes de que se mueva dinero.
- ¿Desea un club selectivo?

Marque **Requiere aprobación para unirse** en un nivel y revise a los solicitantes en **Membresía > Solicitudes**, o invite a personas directamente en **Membresía > Invitaciones**.
- Deshabilitar un nivel (desmarcando **Habilitado**) es reversible e impide de inmediato que otorgue su descuento o restricciones: úselo para pausar un nivel sin eliminar su historial.
- Si también ejecuta el programa de puntos de lealtad, el campo opcional **Nivel de lealtad vinculado** en un nivel de membresía es solo una referencia cruzada para sus propios registros; no sincroniza puntos ni estado automáticamente.
- Otorgue acceso a esta área completa a miembros del personal específicos a través de **Roles de personal**, bajo la categoría de permisos **Membresía**, sin convertirlos en administradores completos.