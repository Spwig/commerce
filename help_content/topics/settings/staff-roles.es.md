---
title: Roles y permisos del personal
---

Los roles del personal le permiten controlar exactamente qué puede ver y hacer cada miembro del equipo, tanto en el panel de administración como en el terminal POS. Defina roles con permisos específicos y luego asígnelos a los miembros del personal. Un usuario puede tener múltiples roles, y sus permisos efectivos son la combinación de todos los roles asignados.

![Roles del personal](/static/core/admin/img/help/staff-roles/role-list.webp)

## Cómo funciona

1. Crea **roles** que definen un conjunto de permisos (p. ej., "Gestor de pedidos", "Cajero")
2. Cada role controla dos tipos de acceso: **permisos del panel de administración** y **permisos POS**
3. **Asigna roles** a los miembros del personal desde su página de perfil
4. Los permisos efectivos de un miembro del personal son la **unión** de todos sus roles: si algún role otorga acceso, el usuario lo tiene
5. Los permisos se **almacenan en caché** por rendimiento y se actualizan automáticamente cuando cambian los roles

## Roles predefinidos

Spwig incluye 7 roles integrados que cubren las estructuras de equipo más comunes. Estos no se pueden eliminar, pero puede crear roles personalizados para necesidades más específicas.

| Role | Acceso | Descripción |
|------|--------|-------------|
| **Propietario de la tienda** | Admin + POS | Acceso completo a todo. Para el administrador principal de la tienda. |
| **Gerente de la tienda** | Admin + POS | Operaciones diarias: acceso completo a productos, pedidos, clientes, marketing y búsqueda. Solo visualización para diseño, correo electrónico, pagos y configuración. |
| **Editor de contenido** | Admin | Gestiona páginas, publicaciones del blog, diseño y medios. Solo visualización para productos. |
| **Gestor de pedidos** | Admin | Maneja pedidos, envíos, devoluciones y atención al cliente. Solo visualización para productos. |
| **Gestor de marketing** | Admin | Gestiona promociones, vales, afiliados, lealtad y programas de referidos. Solo visualización para productos, clientes y medios. |
| **Cajero** | Solo POS | Personal de primera línea del POS. Puede procesar ventas y verificar saldos de tarjetas de regalo. Sin descuentos, reembolsos ni gestión de efectivo. |
| **Cajero senior** | Solo POS | Personal experimentado del POS. Puede procesar reembolsos, aplicar descuentos (hasta 25%), gestionar efectivo y cerrar turnos. |

## Crear un role personalizado

Vaya a **Configuración > Roles del personal** y haga clic en **Agregar role**.

### Configuración general

| Ajuste | Descripción |
|---------|-------------|
| **Nombre para mostrar** | El nombre del role que se muestra en el panel de administración (p. ej., "Personal de almacén") |
| **Descripción** | Una breve explicación de para qué sirve este role |
| **Orden de clasificación** | Controla el orden de visualización en la lista de roles |
| **Icono** | Elija entre 20 iconos para identificar visualmente el role |
| **Color de insignia** | Color utilizado para las insignias del role (Azul, Verde, Naranja, Rojo, Turquesa, Gris) |
| **Panel de administración** | Alterna si este role otorga acceso al backend de administración |
| **Terminales POS** | Alterna si este role otorga acceso a terminales POS |

### Categorías de permisos de administración

La pestaña de permisos de administración organiza todas las funciones de la plataforma en 13 categorías. Para cada categoría, establece uno de tres niveles de acceso:

- **Ninguno** — Sin acceso a esta área (los elementos del menú se ocultan)
- **Visualización** — Acceso de solo lectura (puede ver datos pero no cambiarlos)
- **Completo** — Acceso completo (puede ver, crear, editar y eliminar)

![Categorías de permisos](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Categoría | Qué controla |
|----------|-----------------|
| **Catálogo de productos** | Productos, categorías, marcas, atributos, inventario, almacenes, activos digitales |
| **Pedidos y cumplimiento** | Pedidos, reembolsos, devoluciones, envíos, configuración de envío |
| **Clientes** | Perfiles de cliente, segmentos, analítica |
| **Contenido y páginas** | Páginas, publicaciones de blog, anuncios, formularios |
| **Diseño y tema** | Temas, plantillas de encabezado/pie de página, menús, tokens de diseño, CSS personalizado |
| **Marketing y promociones** | Promociones, vales, afiliados, lealtad, referidos, feeds de productos |
| **Biblioteca multimedia** | Imágenes, videos, carpetas, etiquetas |
| **Sistema de correo electrónico** | Cuentas de correo, plantillas, cola de entrega |
| **Pagos y facturación** | Proveedores de pago, transacciones, webhooks, suscripciones, tipos de cambio |
| **Búsqueda** | Configuración de búsqueda, sinónimos, redirecciones, analítica |
| **Configuración de la tienda** | Configuración del sitio, geolocalización, mapeo de países, reglas de negocio |
| **Gestión de POS** | Terminales POS, turnos, movimientos de efectivo, plantillas de recibos |
| **Usuarios y roles** | Cuentas de usuario del personal, roles, tokens de API |

Cuando un usuario tiene múltiples roles, el nivel de acceso **más alto** prevalece. Por ejemplo, si el Rol A otorga "Ver" a Productos y el Rol B otorga "Completo", el usuario obtiene acceso "Completo".

### Banderas de permisos de POS

Si el rol otorga acceso a POS, la pestaña de Permisos de POS le permite ajustar con precisión lo que un operador de POS puede hacer. Estos son independientes de los permisos de administrador y se verifican en el terminal POS.

![Permisos de POS](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Grupo | Permiso | Descripción |
|-------|-----------|-------------|
| **General** | Acceso a POS | Puede usar el sistema POS en absoluto |
| **Ventas y descuentos** | Descuentos manuales | Puede aplicar descuentos manuales a nivel de línea o de carrito |
| | Porcentaje máximo de descuento | El porcentaje de descuento más alto permitido (0–100) |
| | Anulación de precio | Puede anular los precios de los productos en la caja |
| **Reembolsos y anulaciones** | Procesar reembolsos | Puede procesar reembolsos en pedidos de POS |
| | Anular pedidos | Puede anular pedidos de POS del turno actual |
| **Tarjetas de regalo** | Emitir tarjetas de regalo | Puede emitir nuevas tarjetas de regalo en la caja |
| | Verificar saldo de tarjeta de regalo | Puede consultar los saldos de las tarjetas de regalo |
| **Gestión de efectivo** | Gestión de efectivo | Puede realizar operaciones de entrada y salida de efectivo |
| | Abrir cajón de efectivo | Puede abrir el cajón de efectivo sin una venta |
| | Cerrar turnos | Puede cerrar turnos y realizar la conciliación de efectivo |
| **Informes** | Ver informes de POS | Puede ver informes de turnos y resúmenes de ventas |
| **Inventario** | Ajustes de inventario | Puede ajustar los niveles de inventario (recepción, daño, recuento, devolución) |

Para los permisos booleanos, si **cualquiera** de los roles del usuario lo habilita, el usuario lo tiene. Para el Porcentaje máximo de descuento, se aplica el valor **más alto** entre todos los roles.

## Gestión de miembros del personal

Vaya a **Configuración > Gestión del personal** para ver y gestionar a su equipo.

### Lista de personal

La lista de personal muestra a todos los usuarios con acceso de personal. Para cada miembro, puede ver:
- **Nombre y correo electrónico**
- **Roles asignados** (mostrados como insignias de colores)
- **Tipo de acceso** — Solo administrador, solo POS o Ambos
- **Estado de 2FA** — Si la autenticación de dos factores está habilitada
- Estado **Activo/Inactivo**

Use los filtros para filtrar por rol, tipo de acceso o estado de 2FA.

### Asignación de roles al personal

1. Haga clic en un miembro del personal para abrir su perfil
2. En la sección **Roles**, verá tarjetas para cada rol disponible
3. Haga clic en el interruptor de cualquier tarjeta de rol para asignarlo o quitarlo
4. Los cambios tienen efecto inmediato — no se necesita botón de guardar
5. El resumen de **Permisos efectivos** a continuación muestra el resultado combinado de todos los roles asignados

### Agregar un nuevo miembro del personal

1. Vaya a **Configuración > Gestión del personal** y haga clic en **Agregar miembro del personal**
2. Ingrese el correo electrónico, el nombre y los apellidos del usuario
3. Establezca una contraseña temporal
4. Asigne uno o más roles
5. El usuario ahora puede iniciar sesión con el acceso que sus roles proporcionan

## Clonación de roles

Para crear un nuevo rol basado en uno existente:

1.

Abra el rol que desea copiar
2.

Haga clic en **Clonar rol** en la parte inferior de la página
3.

Se crea un nuevo rol con todos los mismos permisos
4.

Cámbiele el nombre y ajuste los permisos según sea necesario
5.

Guarde el nuevo rol

Esto es útil cuando necesita un rol similar a uno existente con pequeñas diferencias; por ejemplo, un "Jefe Junior" basado en "Jefe de Tienda" pero con menos permisos.

## Cómo se aplican los permisos

### Panel de administración

- **Visibilidad del menú** — Las secciones de la barra lateral se ocultan para las categorías donde el usuario tiene acceso "Ninguno"
- **Acceso a páginas** — Al intentar visitar una página restringida, se muestra un error de permisos
- **Restricciones de acciones** — Con acceso "Ver", los botones de edición y eliminación se ocultan y las acciones de guardado se bloquean
- **Exención de superusuario** — Las cuentas de superusuario siempre tienen acceso completo, independientemente de las asignaciones de rol
- **Configuraciones exclusivas del propietario** — Solo las cuentas de superusuario pueden usar estas, sin importar lo que permita un rol:
  - Dominio y SSL (la dirección web de su tienda y el certificado de seguridad)
  - Explorador de base de datos, ejecutor de consultas, copias de seguridad y destinos de copia de seguridad
  - Administrador de archivos y registros del sistema
  - Migración de datos y sincronización de la tienda
  - La dirección del servidor de actualización
- **Las cuentas de propietario están protegidas** — El personal con acceso "Completo" a Usuarios y roles puede gestionar a otros empleados y asignar roles, pero no puede editar una cuenta de superusuario ni convertir a nadie en superusuario
- **Biblioteca multimedia** — Cualquier miembro del personal puede ver las imágenes. Para subir imágenes se necesita acceso "Completo" a un área que utilice imágenes, como Catálogo o Contenido. Para editar o eliminar imágenes se necesita acceso "Completo" a Multimedia.
- **Asistente de configuración** — Requiere acceso "Completo" a Configuración. El personal sin este acceso no ve el banner del asistente ni el enlace del menú.

### Roles que deben otorgarse solo a personas en las que confíe por completo

Algunas categorías son muy poderosas con acceso "Completo", debido a lo que permiten hacer a una persona:

- **Usuarios y roles** — Puede crear roles y asignarlos a cualquiera, incluido a sí mismo, por lo que puede alcanzar todas las demás categorías
- **Contenido** y **Diseño** — Puede agregar HTML y JavaScript personalizados a su tienda en línea, lo cual se ejecuta para todos los que la visitan, incluido usted
- **Sistema y actualizaciones** — Puede instalar componentes y actualizaciones de la plataforma

Para todos los demás, otorgue el nivel más bajo que les permita realizar su trabajo.

### Terminal POS

- **Control de inicio de sesión** — Solo los usuarios con al menos un rol que tenga habilitados los "Terminales POS" pueden iniciar sesión en el POS
- **Interruptores de funciones** — Los botones y acciones del POS (reembolso, descuento, anulación, etc.) se muestran u ocultan según los permisos POS combinados del usuario
- **Límite de descuento** — El % de Descuento Máximo impone un límite estricto sobre el tamaño del descuento que un operador de POS puede aplicar
- **Aplicación de la API** — Todos los permisos del POS se verifican en el lado del servidor en la capa de la API, no solo en la interfaz de usuario

## Consejos

- **Comience con roles predefinidos** — Los 7 roles integrados cubren la mayoría de las estructuras de equipo. Cree roles personalizados solo cuando necesite controles de acceso más específicos.
- **Use la función de clonación** — Cuando necesite un rol similar a uno existente, clónelo y ajústelo en lugar de crearlo desde cero.
- **Asigne múltiples roles cuando sea necesario** — Un miembro del personal que gestiona tanto pedidos como marketing puede tener asignados los roles de "Jefe de Pedidos" y "Jefe de Marketing". Los permisos se combinan automáticamente.
- **Separe el acceso de administración y POS** — Los cajeros normalmente no necesitan acceso de administración, y el personal de oficina no necesita acceso al POS. Use los interruptores de acceso para mantener las cosas ordenadas.
- **Establezca límites de descuento para el personal de POS** — El % de Descuento Máximo impide que los cajeros apliquen descuentos excesivos. Establézcalo en 0 para no permitir descuentos, o en un límite razonable como 10–25% para el personal senior.
- **Revise los roles periódicamente** — A medida que su equipo crezca, audite las asignaciones de roles para asegurarse de que el personal tenga el acceso mínimo necesario para su trabajo. Elimine los roles cuando las personas cambien de puesto.
- **Habilite la 2FA para roles sensibles** — El personal con acceso a pagos, configuraciones o gestión de usuarios debe tener habilitada la autenticación de dos factores por seguridad.