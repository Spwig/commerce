---
title: Convertir a los clientes en miembros
---

Un cliente se convierte en miembro de una de cinco maneras: tú se lo otorgas desde la lista de clientes, se unen a un nivel gratuito por su cuenta, se suscriben a un plan de nivel pagado, aceptan una invitación, o solicitan acceso y tú lo apruebas. Este manual cubre en detalle las tres primeras y resume las otras, así como cómo leer el estado de un miembro.

## Otorgar una membresía desde el administrador

Navega a **Clientes > Todos los clientes**, selecciona uno o más clientes usando las casillas de verificación, elige **Convertir a miembro** del menú desplegable **Acción** y haz clic en **Ir**.

![Convertir clientes en miembros](/static/core/admin/img/help/managing-members/convert-to-member.webp)

En la pantalla de confirmación, elige el **Nivel de membresía** que otorgar y haz clic en **Otorgar membresía**. Algunas cosas a tener en cuenta:

- **Los niveles pagados pueden otorgarse como comp.** Elegir un nivel pagado lo otorga directamente, sin que el cliente pase por el proceso de pago o suscripción: se marca en el selector de niveles como "otórgalo como comp". Úsalo para membresías promocionales, muestras de prensa o gestos de buena voluntad.
- **Los miembros ya activos del nivel seleccionado se omiten.** Si seleccionas un cliente que ya tiene una membresía activa en el nivel que elijas, Spwig deja su registro sin modificar, en lugar de duplicarlo o restablecerlo: verás un resumen de cuántos se otorgaron y cuántos se omitieron.
- **Otorgar un nivel diferente mueve al cliente a éste.** Si un cliente seleccionado ya pertenece a un nivel diferente, esta acción lo mueve al nuevo nivel seleccionado.

Cada otorgamiento hecho de este modo se registra en el registro de auditoría del administrador, incluyendo quién lo otorgó y cuándo.

## Gestión de membresías autogestionada

Los clientes gestionan su propia membresía en **Cuenta > Mi membresía** (`/account/membership/`), accesible desde su panel de cuenta una vez que se han conectado.

- **Los niveles gratuitos** muestran un botón de **Únete gratis**. Al hacer clic en él, se activa la membresía inmediatamente: sin paso de aprobación, sin pago.
- **Los niveles gratuitos que requieren aprobación** muestran en su lugar un botón de **Solicitar acceso**. Después de hacer clic en él, el cliente ve **Solicitud pendiente** hasta que decidas. Consulta [Aprobar solicitudes de membresía](membership-requests).
- **Los niveles pagados** muestran un botón de **Suscríbete**, que lleva al cliente al producto vinculado al plan de suscripción de ese nivel. Ellos completan un proceso de suscripción normal; una vez que Spwig marque esa suscripción como **Activa** (o **Prueba**), la membresía se otorga automáticamente: no necesitas hacer nada desde tu parte.
- Si el cliente ya tiene una membresía, la página muestra su nivel actual y una etiqueta **Plan actual** en lugar de un botón de unirse/suscribirse para ese nivel.
- Los miembros cuyo nivel tiene un cupo de invitaciones y tienen invitaciones disponibles también ven una caja de **Invita a un amigo**. Consulta [Invitar a personas a un nivel de membresía](membership-invitations).

## Invitaciones

También puedes invitar a alguien por correo electrónico desde **Membresías > Invitaciones**. Reciben un enlace único (válido durante 14 días) a la página de aceptación de **Cuenta > Mi membresía**, y se convierten en miembros cuando acepten. Consulta [Invitar a personas a un nivel de membresía](membership-invitations).

## Cómo las membresías pagadas se mantienen sincronizadas con las suscripciones

Una membresía de nivel pagado es un espejo del estado de su suscripción vinculada:

- La suscripción se convierte en **Activa** o entra en un **Período de prueba** → la membresía se otorga (o se reactiva) automáticamente.
- La suscripción se **Cancela** o **Expira** → la membresía expira automáticamente.

Esta reconciliación se ejecuta cada vez que se guarda el registro de la suscripción, por lo que no hay un paso separado para "sincronizar" las membresías: una suscripción cancelada deja de desbloquear precios para miembros y acceso restringido tan pronto como la cancelación surta efecto.

## Comprender el estado de la membresía

Cada membresía (**Membresías > Miembros**, o el enlace **Miembros** en el panel de control) muestra uno de cinco estados:


| Estado | Significado |
|---|---|
| **Gratis** | Sin nivel otorgado — estado predeterminado del cliente |
| **Pendiente** | Reservado; actualmente nada genera este estado. Un cliente que espera aprobación tiene una *solicitud* (ver **Membresías > Solicitudes**), no una membresía pendiente. Se convierte en **Activa** una vez que la apruebe |
| **Activa** | La membresía está vigente — el cliente obtiene precios de miembro y supera cualquier restricción para su nivel |
| **Vencida** | La fecha de vencimiento de la membresía ha pasado, o la suscripción vinculada terminó |
| **Cancelada** | La membresía fue cancelada explícitamente |

Solo las membresías **Activas** (que no hayan superado su fecha de vencimiento) cuentan para los precios de miembro y las restricciones — un cliente con cualquier otro estado se trata exactamente como un no miembro.

## Consejos

- Use **Convertir en miembro** para la incorporación masiva — por ejemplo, otorgar a sus clientes existentes con mayor gasto una membresía VIP de cortesía de una sola vez, filtrando primero la lista de Clientes y luego seleccionando todos los resultados.
- Una membresía de pago de cortesía se comporta de manera idéntica a una suscrita para fines de precios y restricciones — la única diferencia es que no hay una suscripción que impulse su vencimiento, por lo que permanece activa hasta que la cambie.
- Dirija a los clientes a **Cuenta > Mi Membresía** en sus propios correos de incorporación o banners del sitio — es el único lugar donde pueden ver su estado y unirse o suscribirse sin contactarle.
- Si un cliente dice que su precio de miembro no se muestra, verifique primero su estado en **Membresías > Miembros** — un registro **Vencido** o **Cancelado** es la causa más común.
- Delegue toda esta área al personal de soporte sin convertirlos en administradores completos — otorgue la categoría de permisos **Membresías** bajo **Roles de Personal**.