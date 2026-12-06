---
title: Aprobar Solicitud de Afiliación
---

Algunos niveles funcionan mejor cuando elige quién entra: un programa de comercio para empresas verificadas, un club de fundadores o un área de miembros que desea mantener selectiva. Marque un nivel como **Requiere aprobación para unirse**, y los clientes solicitan acceso en lugar de unirse en el acto. Luego revisa cada solicitud.

## Activar la aprobación para un nivel

![Sección de unión e invitaciones del formulario de nivel](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

1. Vaya a **Membership > Tiers** y abra el nivel (o agregue uno nuevo).
2. En la sección **Joining & invites**, marque **Requires approval to join**.
3. Haga clic en **Save**.

Cómo se une un cliente a cada tipo de nivel:

| Configuración del nivel | Lo que ve el cliente en Mi membresía |
|---|---|
| Gratis, sin aprobación | **Únase gratis**, lo que los hace miembros de inmediato |
| Gratis, **Requires approval to join** | **Solicitar acceso**, lo que va a su cola |
| Pagado | **Suscríbase**, lo que los lleva a la compra de suscripción |

> **Nota:** Los niveles pagados se unen mediante suscripción, por lo tanto, **Requires approval to join** solo afecta a los niveles gratuitos. Los niveles que no están habilitados no se muestran a los clientes.

## Qué hacen los clientes

En **Account > My Membership**, el cliente hace clic en **Request access** en el nivel. El botón cambia a un **Request pending** y no pueden presentar una segunda solicitud para el mismo nivel mientras la primera esté pendiente. No son miembros y no obtienen precios de miembro o acceso hasta que los apruebe.

## Revisando las solicitudes

![Cola de solicitudes](/static/core/admin/img/help/membership-requests/requests-queue.webp)

Abra **Membership > Requests**. Cada fila muestra al cliente, el nivel, el estado (**Pendiente**, **Aprobado** o **Rechazado**), cuándo se presentó, y quién lo revisó. Filtrar por **Estado** para ver solo **Pendiente** de solicitudes, o por nivel si tiene varios. Puede buscar por nombre de usuario o correo electrónico del cliente.

1. Marque las solicitudes que desee decidir.
2. Elija una acción del menú desplegable **Action**:
   - **Approve selected requests (grants membership)** hace que cada cliente sea miembro del nivel y le envía un correo electrónico para informarle.
   - **Reject selected requests** rechaza las solicitudes y envía al cliente una notificación de rechazo.
3. Haga clic en **Go**. Un mensaje le indica cuántas solicitudes se aprobaron o rechazaron.

Solo se procesan las solicitudes **Pendientes**. Si selecciona una solicitud que ya fue decidida, se deja sin cambios, por lo tanto, dos miembros del personal revisando al mismo tiempo no procesarán nada dos veces. Las columnas **Reviewed by** y **Reviewed at** registran quién decidió y cuándo.

> **Nota:** Necesita permiso para cambiar membresías para aprobar o rechazar. Si no ve las acciones, pídale al dueño de la tienda que le otorgue acceso a su rol bajo **Staff Roles > Membership** (consulte [Staff Roles](staff-roles)).

## Solicitudes que provienen de invitaciones

Cuando un miembro invita a un amigo a un nivel que requiere aprobación (o cuando se marca **Member invites require approval**), la aceptación del amigo también llega a esta cola como una solicitud pendiente. La nota en ella dice "Accepted a member invitation." Apruebe de la misma manera. Vea [Inviting People to a Membership Tier](membership-invitations).

## Consejos

- Revise la cola con regularidad. Los clientes solo ven un **Request pending** hasta que decida, por lo tanto, un rápido procesamiento crea una buena primera impresión. El elemento **Requests** en el grupo de navegación **Membership** le lleva directamente allí.
- Filtrar la lista para **Pending** primero, luego seleccione todo y revise el resto a simple vista.
- Rechazar no bloquea al cliente permanentemente. Pueden ver **Request access** nuevamente después y volver a solicitar, por lo tanto, hágale saber por separado si hay alguna razón por la que no deba.
- Si quiere dejar entrar a una persona en particular sin ninguna solicitud, use **Convert to member** en la lista de clientes (consulte [Converting Customers to Members](managing-members)), o envíe una [invitación](membership-invitations).
- Las aprobaciones y rechazos se registran en el registro de auditoría de administración.

Recuerde: Preservar todos los formatos de markdown, rutas de imágenes, bloques de código y términos técnicos exactamente como se muestra en las reglas de preservación.