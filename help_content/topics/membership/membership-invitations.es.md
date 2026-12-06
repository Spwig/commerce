---
title: Invitar personas a un nivel de membresía
---

Una invitación permite que tú (o tus miembros) incorpores a una persona específica a un nivel de membresía por correo electrónico. Es la mejor manera de crear un círculo exclusivo, como un club VIP al que las personas solo pueden unirse si son invitadas. La persona recibe un correo electrónico con un enlace personal, inicia sesión en su cuenta y acepta.

## Cómo funcionan las invitaciones

![Lista de invitaciones](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- Cada invitación está vinculada a una **dirección de correo electrónico** y a un **nivel**.
- El correo electrónico contiene un **enlace de un solo uso** que **expira después de 14 días**.
- El enlace solo funciona para la cuenta que utiliza la **misma dirección de correo electrónico** a la que se envió la invitación. Si alguien reenvía el correo electrónico, la persona que lo recibe no puede reclamar la invitación a menos que inicie sesión con la dirección invitada.
- Una vez aceptada, una invitación no puede volver a usarse.

## Enviar una invitación desde el panel de administración

![Formulario de nueva invitación](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. Ve a **Membresía > Invitaciones** y haz clic en **Agregar invitación de membresía**.
2. Ingresa el **Correo electrónico** de la persona. El **Nombre** y el **Apellido** son opcionales, pero un nombre hace que el correo electrónico se sienta más personal.
3. Elige el **Nivel** al que están invitados.
4. Haz clic en **Guardar**.

Spwig crea la invitación y envía el enlace de inmediato, y verás una confirmación, "Invitación enviada a ...". Si el correo electrónico no se puede encolar, verás una advertencia en su lugar. En ese caso, revisa tu configuración de correo electrónico antes de intentarlo de nuevo.

La lista de **Invitaciones** muestra el correo electrónico, el nivel, la fuente (**Administrador** o **Miembro**), si ha sido aceptada y cuándo expira cada invitación. Usa los filtros para encontrar invitaciones aceptadas, o para ver solo las enviadas por miembros. Abre una invitación para ver quién la envió, cuándo fue aceptada y su fecha de expiración. Estos detalles son de solo lectura.

> **Nota:** Una invitación enviada por un administrador cuenta como aprobación. Incluso si el nivel está configurado como **Requiere aprobación para unirse**, el invitado se convierte en miembro en cuanto acepta. Invitar a alguien a un nivel de pago lo otorga directamente sin una suscripción, de la misma manera que un comp (ver [Convertir clientes en miembros](managing-members)).

## Permitir que los miembros inviten a otros

Puedes permitir que tus miembros inviten a sus amigos. Abre el nivel (**Membresía > Niveles**) y, en la sección **Unión e invitaciones**, establece la **Cuota de invitaciones de miembros** en el número de invitaciones que cada miembro de ese nivel puede tener pendientes a la vez. El valor predeterminado de `0` desactiva las invitaciones de miembros para ese nivel.

- Una invitación cuenta contra la cuota de un miembro hasta que es **aceptada** o **expira**. Después de eso, el miembro recupera esa invitación y puede enviar otra.
- Un miembro solo puede invitar a personas a **su propio nivel**.
- Solo los miembros con una membresía activa pueden enviar invitaciones.

Los miembros envían invitaciones desde **Cuenta > Mi membresía**. Si les quedan invitaciones, aparece un cuadro **Invitar a un amigo**, indicándoles cuántas les quedan. Escriben el correo electrónico de su amigo y hacen clic en **Enviar invitación**.

### ¿Las invitaciones de miembros deben requerir tu aprobación?

En la misma sección **Unión e invitaciones**, marca **Las invitaciones de miembros requieren aprobación** si deseas revisar a los amigos antes de que entren. Cuando el amigo invitado acepta, no se convierte en miembro de inmediato. En cambio, su aceptación aparece en tu [cola de aprobación](membership-requests) para que la apruebes o rechaces. Sin esta configuración, la invitación de un miembro otorga la membresía en cuanto se acepta. La única excepción es un nivel configurado como **Requiere aprobación para unirse**, donde las invitaciones de origen de miembros también van a la cola.

## Lo que ve el invitado

1.

Abren el enlace en el correo electrónico.

Si no están iniciados en sesión, primero inician sesión en su cuenta (o crean una con la dirección de correo electrónico invitada).
2.

Una página dice "Estás invitado" y nombra el nivel.

Hacen clic en **Aceptar invitación**, o en **Ahora no** para dejarlo para más tarde.
3.

Ven un mensaje de bienvenida, o «Tu membresía está pendiente de aprobación» si la invitación requiere tu aprobación.

Si el enlace ha caducado o ya fue utilizado, el invitado verá «Esta invitación ya no es válida». Si inicia sesión con una dirección de correo electrónico diferente, la página le pedirá que inicie sesión con la dirección a la que se envió la invitación.

Un invitado que ya sea un miembro activo del mismo nivel (o de uno superior) no será degradado. La invitación simplemente se marcará como utilizada.

## Consejos

- Las invitaciones caducan a los 14 días. Si alguien se la perdió, envía una nueva desde **Membresía > Invitaciones**.
- Pide a los invitados que inicien sesión con la misma dirección de correo electrónico con la que los invitaste. La mayoría de los informes de «esta invitación no funciona» se deben a una coincidencia incorrecta con la dirección de su cuenta.
- Verifica que tu tienda pueda enviar correos electrónicos antes de invitar a personas (consulta la configuración de tu cuenta de correo). Sin ello, las invitaciones de administrador no se pueden entregar.
- Una cuota de miembros pequeña (como 3 invitaciones) hace que tu membresía se sienta exclusiva y mantiene la comunidad manejable.
- Cada invitación enviada o aceptada se registra en el registro de auditoría de administrador.