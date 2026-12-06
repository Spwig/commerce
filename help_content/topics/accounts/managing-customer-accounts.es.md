---
title: Gestión de cuentas de clientes
---

Las cuentas de clientes permiten a los comerciantes seguir la información del cliente, el historial de pedidos y las preferencias. Navegue hasta **Clientes > Todos los clientes** en la barra lateral de administración para gestionar las cuentas de los clientes.

![Añadir cliente](/static/core/admin/img/help/managing-customer-accounts/add-customer.webp)

## Comprendiendo cuentas de clientes vs perfiles de clientes

**Cuentas de clientes** son las credenciales de inicio de sesión (correo electrónico/contraseña) almacenadas en el modelo User. **Perfiles de clientes** almacenan información adicional del cliente como número de teléfono, fecha de nacimiento, preferencias y análisis. Cada cuenta de cliente tiene un perfil correspondiente que almacena estos datos extendidos.

Al gestionar clientes en el administrador, está trabajando con perfiles de clientes que se vinculan a cuentas de usuario en segundo plano.

## Ver a todos los clientes

La lista de clientes muestra a todos los clientes registrados con métricas clave:

| Columna | Descripción |
|--------|-------------|
| **Usuario** | Nombre y correo electrónico del cliente |
| **Estado de afiliado** | Si el cliente también es un socio de afiliación |
| **Valor del cliente** | Monto total que el cliente ha gastado (codificado por colores) |
| **Segmento de cliente** | Segmento RFM (Campeón, Leal, En riesgo, etc.) |
| **Pedidos totales** | Número de pedidos completados |
| **Días desde el último pedido** | Recencia de la última compra |
| **Cliente VIP** | Distintivo si el cliente está marcado como VIP |

### Filtros para clientes

Use la barra lateral de filtro para reducir la lista:

- **Tipo de cuenta** — Invitado o Registrado
- **Estado de afiliado** — Es Afiliado, No es Afiliado, Afiliado Pendiente, Activo, Suspensión, Rechazado
- **Diseño del panel de control** — Diseño preferido del panel de control del cliente
- **Creado en** — Filtrar por fecha de registro

### Búsqueda de clientes

Use la barra de búsqueda para encontrar clientes por:

- Nombre de usuario
- Dirección de correo electrónico
- Nombre
- Apellido
- Número de teléfono

### Acciones en masa

Seleccione uno o más clientes y use el menú desplegable **Acción** para aplicar operaciones en masa:

- **Recalcular métricas del cliente** — Recalcula el análisis, LTV y puntuaciones RFM para los clientes seleccionados
- **Exportar datos del cliente** — Descarga un archivo CSV con datos de perfil, pedidos y análisis
- **Convertir a Afiliado** — Crea un perfil de afiliado para los clientes seleccionados (pendiente de revisión)
- **Enviar correo de invitación de activación** — Envía un correo electrónico de conversión de invitado a registrado a las cuentas de invitado seleccionadas

## Ver detalles del cliente

Haga clic en el nombre del cliente para ver su perfil completo. La página de detalles del cliente muestra:

![Detalles del cliente](/static/core/admin/img/help/managing-customer-accounts/customer-detail.webp)

### Sección de información del cliente

Detalles básicos de contacto y estado de la cuenta:
- **Usuario** — Enlace a la cuenta de usuario subyacente
- **Teléfono** — Número de teléfono del cliente
- **Fecha de nacimiento** — Para verificación de edad y promociones de cumpleaños

### Información B2B / Empresa

Para clientes empresariales, puede registrar:
- **Nombre de la empresa** — Nombre de negocio o empresa
- **ID fiscal / Número de IVA** — Número de registro fiscal o IVA de la empresa
- **Cliente empresarial** — Marque esta opción para clasificar la cuenta como B2B

Estos campos le ayudan a gestionar clientes mayoristas y comerciales por separado de los clientes minoristas.

### Preferencias del panel de control

Cómo ha personalizado el cliente su panel de control:
- **Diseño del panel de control** — Vista de cuadrícula, lista o compacta
- **Mostrar historial de pedidos** — Si el historial de pedidos aparece en el panel de control
- **Mostrar lista de deseos** — Si la lista de deseos aparece en el panel de control
- **Mostrar productos recientes** — Si los productos vistos recientemente aparecen
- **Mostrar recomendaciones** — Si las recomendaciones de productos aparecen

### Preferencias de comunicación

Estado de opt-in del cliente para diversos tipos de comunicaciones:
- **Suscrito al boletín** — Optó por boletines generales
- **Correos electrónicos de marketing** — Optó por correos electrónicos promocionales
- **Notificaciones de pedidos** — Optó por actualizaciones de estado de pedidos

### Análisis del cliente

Preserve all markdown formatting, image paths, code blocks, and technical terms.

Resúmenes de comportamiento y valor del cliente en modo de solo lectura:
- **Resumen del análisis del cliente** — Puntuaciones RFM, segmento, valor de por vida
- **Resumen del comportamiento de compra** — Frecuencia de pedidos, valor promedio de pedido, categorías preferidas
- **Resumen de participación** — Último inicio de sesión, tasas de apertura de correos electrónicos, actividad en el sitio

Estos campos de análisis se calculan automáticamente y no se pueden editar manualmente. Vea [Entendiendo el análisis del cliente](customer-analytics.md) para más detalles.

## Crear una cuenta de cliente

Los comerciantes pueden crear cuentas de clientes manualmente para pedidos por teléfono, recogida en tienda o para registrar previamente a clientes mayoristas.

1. Haga clic en **+ Añadir perfil de cliente** en la esquina superior derecha
2. Complete los campos requeridos y opcionales:

| Campo | Requerido | Descripción |
|-------|----------|-------------|
| **Usuario** | Sí | Seleccione una cuenta de usuario existente o cree una nueva |
| **Teléfono** | No | Número de teléfono del cliente |
| **Fecha de nacimiento** | No | Para verificación de edad y campañas de cumpleaños |
| **Nombre de la empresa** | No | Nombre de la empresa para clientes B2B |
| **Identificación fiscal / Número de IVA** | No | Número de identificación fiscal de la empresa |
| **Cliente empresarial** | No | Marque para marcar como cuenta B2B |

### Crear un nuevo usuario al agregar un perfil

Si al cliente aún no le corresponde una cuenta de usuario:
1. Haga clic en el icono **+** junto al campo de usuario
2. Ingrese la **dirección de correo electrónico** del cliente (esta será su nombre de usuario)
3. Opcionalmente, ingrese el **nombre** y **apellido**
4. Opcionalmente, establezca una **contraseña**
5. Marque **Enviar correo de restablecimiento de contraseña** si no estableció una contraseña
6. Guarde la cuenta de usuario
7. Complete los campos del perfil del cliente
8. Haga clic en **Guardar"

### Correos de bienvenida

Después de crear una cuenta de cliente:
- Si estableció una contraseña, el cliente puede iniciar sesión inmediatamente con esa contraseña
- Si no estableció una contraseña, el sistema envía un correo electrónico de restablecimiento de contraseña para que el cliente establezca su propia contraseña
- Puede disparar manualmente un correo de bienvenida a través del sistema de correos en **Marketing > Campañas por correo"

## Editar la información del cliente

Para actualizar los detalles del cliente:
1. Navegue a **Clientes > Todos los clientes"
2. Haga clic en el nombre del cliente
3. Modifique los campos que desee actualizar
4. Haga clic en **Guardar"

### Lo que puede editar

**Detalles de contacto:**
- Nombre (a través de la cuenta de usuario)
- Dirección de correo electrónico (a través de la cuenta de usuario)
- Número de teléfono
- Fecha de nacimiento

**Información B2B:**
- Nombre de la empresa
- Identificación fiscal / Número de IVA
- Bandera de cliente empresarial

**Preferencias:**
- Configuración de disposición y visibilidad del panel de control

### Lo que no puede editar

Estos campos se calculan automáticamente en función del comportamiento del cliente:
- Dinero total gastado / valor del cliente
- Cantidad de pedidos
- Segmento del cliente (Campeón, Leal, En riesgo, etc.)
- Puntuaciones RFM
- Predicciones del valor de por vida
- Fecha del último pedido
- Resúmenes de análisis

Si estos campos parecen incorrectos, verifique los datos de pedido subyacentes o active una recalcificación manual en **Clientes > Análisis** → **Recalcular métricas".

## Notas de cliente

Añada notas internas sobre los clientes para registrar problemas de soporte, solicitudes VIP o tareas de seguimiento.

### Añadir una nota

1. Abra el perfil de un cliente
2. Desplácese hasta la sección **Notas de cliente** (puede ser una pestaña separada)
3. Haga clic en **+ Añadir nota"
4. Complete los detalles de la nota:

| Campo | Descripción |
|-------|-------------|
| **Tipo de nota** | General, Problema de soporte, Reclamación, Elogio, Servicio VIP, Seguimiento requerido, Problema de pago, Problema de envío |
| **Título** | Resumen breve de la nota |
| **Contenido** | Contenido detallado de la nota |
| **Requiere seguimiento** | Marque si se necesita acción |
| **Fecha de seguimiento** | Fecha para seguir el tema |
| **Completado** | Marque cuando se haya completado el seguimiento |

### Tipos de nota

Preserve all markdown formatting, image paths, code blocks, and technical terms.

| Tipo | Caso de uso |
|------|----------|
| **Nota general** | Cualquier observación general sobre el cliente |
| **Problema de soporte** | Registro de un ticket o problema de soporte |
| **Reclamo** | Reclamo del cliente para seguimiento y resolución |
| **Elogio** | Comentarios positivos sobre el cliente o sus comentarios sobre usted |
| **Servicio VIP** | Solicitudes de atención especial para clientes VIP |
| **Requiere seguimiento** | Tareas que requieren acción para una fecha específica |
| **Problema de pago** | Notas sobre problemas de pago o disputas |
| **Problema de envío** | Notas sobre problemas de envío o solicitudes especiales de entrega |

### Ver historial de notas

Todas las notas aparecen en orden cronológico en el perfil del cliente. Cada nota muestra:
- Fecha y hora de creación
- Creado por (nombre del miembro del personal)
- Insignia del tipo de nota
- Título y contenido
- Estado de seguimiento, si aplica

### Notas internas vs. visibles para el cliente

Todas las notas de los clientes son **solo internas** de forma predeterminada; los clientes nunca ven estas notas. Son exclusivamente para la comunicación del equipo del comercio.

Si necesita comunicarse con el cliente, use el sistema de correo electrónico en **Marketing > Campañas de correo electrónico** o agregue un comentario de pedido en el pedido específico.

## Convertir un invitado en cliente registrado

Los clientes invitados se crean automáticamente cuando alguien completa el proceso de pago sin crear una cuenta. Su nombre de usuario sigue el patrón `guest_10374`, donde el número es un ID único.

Para convertir a un invitado en un cliente registrado:

1. Vaya a **Clientes > Todos los clientes**
2. Busque al invitado por la dirección de correo electrónico de su pedido
3. Haga clic en el perfil del cliente invitado
4. Haga clic en el enlace **Usuario** para editar la cuenta de Usuario subyacente
5. Cambie el **nombre de usuario** de `guest_10374` a la dirección de correo electrónico real del cliente
6. Cambie el **correo electrónico** para que coincida
7. Opcionalmente, agregue el **nombre** y el **apellido**
8. Marque **Enviar correo electrónico de restablecimiento de contraseña** para que el cliente pueda establecer una contraseña
9. Haga clic en **Guardar**

Ahora el cliente puede iniciar sesión con su dirección de correo electrónico y verá sus pedidos anteriores como invitado en su historial de pedidos.

### ¿Por qué convertir a los clientes invitados?

- Los pedidos de invitados no cuentan para la analítica de clientes ni para los segmentos
- Los invitados no pueden hacer seguimiento de pedidos ni acceder al historial de pedidos
- Convertir a los invitados aumenta la cantidad de clientes registrados y mejora la precisión de la analítica
- Los clientes registrados tienen más probabilidades de realizar compras repetidas

## Desactivar vs. eliminar cuentas

### Desactivar una cuenta de cliente

La desactivación impide el inicio de sesión mientras preserva todos los datos:

1. Abra el perfil del cliente
2. Haga clic en el enlace **Usuario** para editar la cuenta de Usuario
3. **Desmarque "Activo"**
4. Haga clic en **Guardar**

**Qué sucede:**
- El cliente no puede iniciar sesión
- El historial de pedidos se preserva
- El cliente puede ser reactivado más tarde marcando "Activo" nuevamente
- La analítica y las métricas permanecen intactas

**Use la desactivación para:**
- Suspender temporalmente cuentas debido a disputas de pago
- Bloquear clientes abusivos
- Clientes que solicitaron dejar de recibir acceso pero no eliminar sus datos

### Eliminar una cuenta de cliente

La eliminación elimina la cuenta y puede dejar el historial de pedidos huérfano:

1. Abra el perfil del cliente
2. Desplácese hasta la parte inferior y haga clic en **Eliminar**
3. Confirme la eliminación

**Qué sucede:**
- La cuenta del cliente se elimina permanentemente
- El Perfil del cliente se elimina
- El historial de pedidos puede quedar huérfano (los pedidos existen pero no están vinculados a un cliente)
- No se puede deshacer

**Use la eliminación para:**
- Solicitudes de eliminación de datos GDPR/CCPA (exporte los datos primero)
- Cuentas de prueba que nunca debieron existir
- Cuentas duplicadas creadas por error

### Cumplimiento de GDPR

Antes de eliminar una cuenta de cliente en respuesta a una solicitud de GDPR:

1. Vaya a **Clientes > Todos los clientes**
2. Seleccione al cliente
3. Use la acción **Exportar datos** para generar una exportación completa de datos
4. Envíe la exportación al cliente si la solicitó
5. Luego, proceda con la eliminación

La exportación incluye: perfil del cliente, historial de pedidos, direcciones, notas y datos de analítica.

## Consejos


- **Use filters to identify high-value customers** — Filter by Customer Value to find your Champions and VIPs
- **Review customer notes regularly** — Check for open follow-up tasks at least weekly
- **Don't manually edit analytics** — Let the system calculate RFM scores and segments automatically
- **Convert guests proactively** — After a guest makes a second purchase, reach out and offer to create a proper account
- **Use deactivate instead of delete** — Deactivation preserves data and can be reversed if needed
- **Add notes during support calls** — Document support interactions so other team members have context
- **Set follow-up dates** — Use the follow-up task system in notes to ensure nothing falls through the cracks
- **Respect communication preferences** — Never send marketing emails to customers who've opted out