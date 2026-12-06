---
title: Roles y permisos del personal
---

Los roles del personal le permiten controlar exactamente qué puede ver y hacer cada miembro del equipo, tanto en el panel de administración como en el terminal de punto de venta. Defina roles con permisos específicos y asígnelos a los miembros del personal. Un usuario puede tener varios roles y sus permisos efectivos son la combinación de todos los roles asignados.

![Roles del personal](/static/core/admin/img/help/staff-roles/role-list.webp)

## Cómo funciona

1. Usted crea **roles** que definen un conjunto de permisos (por ejemplo, "Administrador de pedidos", "Cajero")
2. Cada rol controla dos tipos de acceso: **permisos del panel de administración** y **permisos del PUNTO DE VENTA**
3. Usted **asigna roles** a los miembros del personal desde su página de perfil
4. Los permisos efectivos de un miembro del personal son la **unión** de todos sus roles: si algún rol otorga acceso, el usuario lo tiene
5. Los permisos se **cachean** para mejorar el rendimiento y se actualizan automáticamente cuando cambian los roles

## Roles predefinidos

Spwig incluye 7 roles integrados que cubren las estructuras más comunes del equipo. Estos no se pueden eliminar, pero puede crear roles personalizados para necesidades más específicas.

| Rol | Acceso | Descripción |
|------|--------|-------------|
| **Dueño de la tienda** | Panel de administración + PUNTO DE VENTA | Acceso completo a todo. Para el administrador principal de la tienda.
| **Gerente de la tienda** | Panel de administración + PUNTO DE VENTA | Operaciones diarias: acceso completo a productos, pedidos, clientes, marketing y búsqueda. Solo visualización para diseño, correo electrónico, pagos y configuración.
| **Editor de contenido** | Panel de administración | Gestiona páginas, artículos de blog, diseño y medios. Solo visualización para productos.
| **Administrador de pedidos** | Panel de administración | Maneja pedidos, envíos, devoluciones y atención al cliente. Solo visualización para productos.
| **Gerente de marketing** | Panel de administración | Gestiona promociones, cupones, afiliados, programas de lealtad y referidos. Solo visualización para productos, clientes y medios.
| **Cajero** | Solo PUNTO DE VENTA | Personal de primera línea del PUNTO DE VENTA. Puede procesar ventas y verificar el saldo de tarjetas de regalo. Sin descuentos, devoluciones o gestión de efectivo.
| **Cajero senior** | Solo PUNTO DE VENTA | Personal experimentado en el PUNTO DE VENTA. Puede procesar devoluciones, aplicar descuentos (hasta 25 %), gestionar efectivo y cerrar turnos.

## Crear un rol personalizado

Navegue hasta **Configuración > Roles del personal** y haga clic en **Añadir rol**.

### Configuración general

| Configuración | Descripción |
|---------|-------------|
| **Nombre para mostrar** | El nombre del rol que se muestra en el panel de administración (por ejemplo, "Personal del almacén") |
| **Descripción** | Una explicación breve de para qué sirve este rol |
| **Orden de clasificación** | Controla el orden de visualización en la lista de roles |
| **Icono** | Elija entre 20 iconos para identificar visualmente el rol |
| **Color de la insignia** | Color utilizado para las insignias del rol (Azul, Verde, Naranja, Rojo, Turquesa, Gris) |
| **Panel de administración** | Activa o desactiva si este rol otorga acceso al panel de administración |
| **Terminales de PUNTO DE VENTA** | Activa o desactiva si este rol otorga acceso a las terminales de PUNTO DE VENTA |

### Categorías de permisos del panel de administración

La pestaña de permisos del panel de administración organiza todas las funciones de la plataforma en 13 categorías. Para cada categoría, establezca uno de los tres niveles de acceso:

- **Ninguno** — Sin acceso a esta área (los elementos del menú se ocultan)
- **Ver** — Acceso de solo lectura (puede ver los datos, pero no modificarlos)
- **Completo** — Acceso completo (puede ver, crear, editar y eliminar)

![Categorías de permisos](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Categoría | Qué Controla |
|----------|-----------------|
| **Catálogo de productos** | Productos, categorías, marcas, atributos, inventario, almacenes, activos digitales |
| **Pedidos y Cumplimiento** | Pedidos, reembolsos, devoluciones, envíos, configuración de envío |
| **Clientes** | Perfiles de cliente, segmentos, analítica |
| **Contenido y Páginas** | Páginas, publicaciones de blog, anuncios, formularios |
| **Diseño y Tema** | Temas, plantillas de encabezado/pie de página, menús, tokens de diseño, CSS personalizado |
| **Marketing y Promociones** | Promociones, vales, afiliados, lealtad, referidos, feeds de productos |
| **Biblioteca de Medios** | Imágenes, videos, carpetas, etiquetas |
| **Sistema de Correo** | Cuentas de correo, plantillas, cola de entrega |
| **Pagos y Facturación** | Proveedores de pago, transacciones, webhooks, suscripciones, tasas de cambio |
| **Búsqueda** | Configuración de búsqueda, sinónimos, redirecciones, analítica |
| **Configuración de la Tienda** | Configuración del sitio, geolocalización, mapeo de países, reglas de negocio |
| **Gestión de POS** | Terminales POS, turnos, movimientos de efectivo, plantillas de recibos |
| **Usuarios y Roles** | Cuentas de usuario del personal, roles, tokens de API |

Cuando un usuario tiene múltiples roles, el nivel de acceso **más alto** prevalece. Por ejemplo, si el Rol A otorga "Ver" a Productos y el Rol B otorga "Completo", el usuario obtiene acceso "Completo".

### Banderas de Permiso de POS

Si el rol otorga acceso a POS, la pestaña de Permisos de POS le permite ajustar con precisión lo que un operador de POS puede hacer. Estos son independientes de los permisos de administrador y se verifican en el terminal POS.

![Permisos de POS](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Grupo | Permiso | Descripción |
|-------|-----------|-------------|
| **General** | Acceso a POS | Puede usar el sistema POS en absoluto |
| **Ventas y Descuentos** | Descuentos Manuales | Puede aplicar descuentos manuales por línea o a nivel de carrito |
| | % Máximo de Descuento | El porcentaje de descuento más alto permitido (0–100) |
| | Sobrescritura de Precio | Puede sobrescribir los precios de los productos en la caja |
| **Reembolsos y Anulaciones** | Procesar Reembolsos | Puede procesar reembolsos en pedidos POS |
| | Anular Pedidos | Puede anular pedidos POS del turno actual |
| **Tarjetas de Regalo** | Emitir Tarjetas de Regalo | Puede emitir nuevas tarjetas de regalo en la caja |
| | Verificar Saldo de Tarjeta de Regalo | Puede consultar saldos de tarjetas de regalo |
| **Gestión de Efectivo** | Gestión de Efectivo | Puede realizar operaciones de entrada y salida de efectivo |
| | Abrir Cajón de Efectivo | Puede abrir el cajón de efectivo sin una venta |
| | Cerrar Turnos | Puede cerrar turnos y realizar la conciliación de efectivo |
| **Informes** | Ver Informes de POS | Puede ver informes de turnos y resúmenes de ventas |
| **Inventario** | Ajustes de Inventario | Puede ajustar los niveles de inventario (recepción, daño, recuento, devolución) |

Para los permisos booleanos, si **cualquiera** de los roles del usuario lo habilita, el usuario lo tiene. Para el % Máximo de Descuento, se aplica el valor **más alto** entre todos los roles.

## Gestión de Miembros del Personal

Navegue a **Configuración > Gestión de Personal** para ver y gestionar a su equipo.

### Lista de Personal

La lista de personal muestra a todos los usuarios con acceso de personal. Para cada miembro, puede ver:
- **Nombre y correo electrónico**
- **Roles asignados** (mostrados como insignias de colores)
- **Tipo de acceso** — Solo administrador, solo POS o Ambos
- **Estado de 2FA** — Si la autenticación de dos factores está habilitada
- Estado **Activo/Inactivo**

Use los filtros para filtrar por rol, tipo de acceso o estado de 2FA.

### Asignación de Roles al Personal

1. Haga clic en un miembro del personal para abrir su perfil
2. En la sección **Roles**, verá tarjetas para cada rol disponible
3. Haga clic en el interruptor de cualquier tarjeta de rol para asignarlo o quitarlo
4. Los cambios tienen efecto inmediato — no se necesita botón de guardar
5. El resumen de **Permisos Efectivos** a continuación muestra el resultado combinado de todos los roles asignados

### Agregar un Nuevo Miembro del Personal

1. Navegue a **Configuración > Gestión de Personal** y haga clic en **Agregar Miembro del Personal**
2. Ingrese el correo electrónico, nombre y apellido del usuario
3. Establezca una contraseña temporal
4. Asigne uno o más roles
5. El usuario ahora puede iniciar sesión con el acceso que sus roles proporcionan

## Clonación de Roles

Para crear un nuevo rol basado en uno existente:

1.

Abra el rol que desee copiar
2.

Haga clic en **Clonar rol** en la parte inferior de la página
3.

Se crea un nuevo rol con todos los mismos permisos
4.

Vuelva a nombrarlo y ajuste los permisos según sea necesario
5.

Guarde el nuevo rol

Esto es útil cuando necesita un rol que sea similar a uno existente con diferencias menores: por ejemplo, un "Gerente Junior" basado en "Gerente de Tienda", pero con menos permisos.

## Cómo se aplican los permisos

### Panel de administración

- **Visibilidad del menú** - Las secciones del menú lateral se ocultan para las categorías donde al usuario se le otorga acceso "Ninguno"
- **Acceso a la página** - Intentar visitar una página restringida muestra un error de permiso
- **Restricciones de acción** - Con acceso "Ver", los botones de edición y eliminación se ocultan y las acciones de guardado se bloquean
- **Bypass de superusuario** - Las cuentas de superusuario siempre tienen acceso completo sin importar las asignaciones de roles
- **Configuración de propietario** - Dominio y SSL (la dirección web de su tienda y el certificado de seguridad) solo pueden ser gestionados por cuentas de superusuario. Ningún rol lo otorga, independientemente de sus niveles de permiso.
- **Asistente de configuración** - Necesita acceso "Completo" a Configuración. El personal sin él no ve el banner del asistente ni el enlace del menú.

### Terminal de punto de venta (POS)

- **Puerta de inicio de sesión** - Solo los usuarios con al menos un rol que tenga "Terminal de punto de venta" habilitado pueden iniciar sesión en la POS
- **Interruptores de características** - Los botones y acciones de la POS (reembolso, descuento, anulación, etc.) se muestran o se ocultan según los permisos combinados de la POS del usuario
- **Límite de descuento** - El % de descuento máximo impone un límite estricto de cuán grande puede ser el descuento que un operador de POS puede aplicar
- **Aplicación de API** - Todos los permisos de la POS se verifican en la capa de API del lado del servidor, no solo en la interfaz de usuario

## Consejos

- **Comience con roles predeterminados** - Los 7 roles integrados cubren la mayoría de las estructuras de equipo. Cree roles personalizados solo cuando necesite controles de acceso más específicos.
- **Use la función de clonación** - Cuando necesite un rol similar a uno existente, cópielo y ajuste los permisos en lugar de construirlo desde cero.
- **Asigne múltiples roles cuando sea necesario** - Un miembro del personal que maneje pedidos y marketing puede tener asignados los roles "Gerente de pedidos" y "Gerente de marketing". Los permisos se combinan automáticamente.
- **Separe el acceso de administración y POS** - Los cajeros generalmente no necesitan acceso de administración, y el personal de oficina no necesita acceso a la POS. Use los interruptores de acceso para mantener las cosas limpias.
- **Establezca límites de descuento para el personal de la POS** - El % de descuento máximo evita que los cajeros apliquen descuentos excesivos. Establézcalo en 0 para no tener descuentos, o en un límite razonable como 10-25% para personal de mayor nivel.
- **Revise los roles periódicamente** - A medida que crece su equipo, audite las asignaciones de roles para asegurarse de que el personal tenga el acceso mínimo necesario para su trabajo. Elimine los roles cuando las personas cambien de posición.
- **Habilite 2FA para roles sensibles** - El personal con acceso a pagos, configuración o gestión de usuarios debe tener la autenticación de dos factores (2FA) habilitada para seguridad.