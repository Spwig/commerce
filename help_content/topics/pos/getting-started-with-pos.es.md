---
title: Inicio con el POS
---

Spwig POS convierte cualquier tableta o navegador en un registro completo para tiendas físicas, conectado a su catálogo de productos, inventario e historial de pedidos. Esta lista de verificación lo lleva desde una instalación recién hecha hasta realizar su primer venta. Cada paso tiene un tema dedicado si quiere los detalles completos.

![Panel de control del POS](/static/core/admin/img/help/pos/getting-started-dashboard.webp)

## Paso 1: Habilitar el POS para una ubicación de tienda

Los terminales del POS están vinculadas a una ubicación física de tienda. En Spwig, las ubicaciones de tienda son almacenes marcados como ubicaciones de venta al por menor.

1. Navegue a **Catálogo > Almacenes** en la barra lateral de administración.
2. Abra el almacén que desea usar como tienda, o cree uno nuevo.
3. Active la casilla **Ubicación de venta al por menor** y ingrese un **nombre para mostrar en el POS** (por ejemplo, "Tienda de la Calle Principal"). Este nombre aparece en las facturas y en el selector de terminal.
4. Guarde el almacén.

Si tiene múltiples tiendas o quiere agruparlas para informes regionales, primero cree un **Grupo de Tiendas** en **POS > Grupos de Tiendas**, y luego asigne cada almacén a ese grupo. Los grupos de tiendas le permiten configurar una moneda, zona horaria y plantilla de factura compartida que todas las ubicaciones del grupo heredan.

## Paso 2: Crear o verificar al menos una cuenta de personal con acceso al POS

Su personal inicia sesión en el POS con las mismas credenciales que usan para el administrador de Spwig. Cualquier cuenta de personal con estado **Activo** y al menos el permiso `pos_admin` puede acceder al POS.

Para verificar o otorgar acceso, vaya a **Configuración > Gestión de Personal**, abra la cuenta del personal y confirme que tenga asignado el rol de POS correspondiente. No se necesita una cuenta separada para el POS.

> **Inicio de sesión con dos factores en el mostrador:** si una cuenta usa inicio de sesión con dos factores, el mostrador solicita el código de la aplicación de autenticador después de la contraseña. También funciona un código de recuperación.

## Paso 3: Registrar su primer terminal del POS

Un terminal representa un registro o dispositivo único. Lo registra en el administrador, luego empareja un dispositivo físico con él usando un código de emparejamiento único.

1. Navegue a **POS > Terminales del POS** y haga clic en **+ Añadir terminal del POS**.
2. Dénle un nombre al terminal (por ejemplo, "Registro Frontal") y ájelo a la ubicación de tienda que habilitó en el Paso 1.
3. Guarde el terminal. Spwig genera un **código de emparejamiento de 8 caracteres** - lo verá en la página de detalles del terminal.
4. En el dispositivo que desee usar como registro, abra un navegador y vaya a `/pos/`.
5. Ingrese el código de emparejamiento cuando se lo solicite. El dispositivo ahora está vinculado a este terminal.

El código de emparejamiento es de uso único. Si necesita volver a emparejar un dispositivo, abra el terminal en el administrador y haga clic en **Regenerar código de emparejamiento**.

Para opciones de configuración de hardware (impresora de recibos, escáner de código de barras, cajón de efectivo), consulte [Configuración del terminal del POS](pos-terminal-setup).

## Paso 4: Configurar un proveedor de pago

El proveedor de pago conecta sus lectores de tarjetas a una red de pago, como Stripe Terminal o Square. Use el asistente de configuración de 5 pasos para ingresar sus credenciales.

1. Navegue a **POS > Proveedores de Pago** y haga clic en **Configurar proveedor**.
2. El asistente se abre en `/admin/pos/terminal-provider/wizard/step1/`.

![Asistente del proveedor de pago](/static/core/admin/img/help/pos/getting-started-provider-wizard-step1.webp)

3.

Seleccione su proveedor (por ejemplo, **Stripe Terminal**) y siga las instrucciones en pantalla a través de los cinco pasos: seleccionar proveedor → instrucciones de configuración → ingresar credenciales → probar conexión → configurar ubicación.
4.

Un distintivo **Conectado** en verde confirma que la integración está activa.

Si solo necesita efectivo y entrada manual de tarjetas, seleccione **Manual** como proveedor: no se requieren credenciales.

Para ver los campos de credenciales detallados para cada proveedor compatible, consulte [Configuración del proveedor de pagos de POS](pos-payment-provider-setup).

## Paso 5: Emparejar un lector de tarjetas

Con un proveedor de pago conectado, puede emparejar un lector de tarjetas físico a uno de sus terminales utilizando el asistente de tres pasos para lectores.

1. Navegue a **POS > Lectores de tarjetas** y haga clic en **Añadir lector**.
2. El asistente para lectores comienza en `/admin/pos/reader/wizard/step1/`.
3. Seleccione su proveedor y elija **Registrar un nuevo dispositivo** (ingrese el código que aparece en la pantalla del lector) o **Descubrir existente** (Spwig recupera los lectores ya registrados con el proveedor).
4. En el último paso, asigne el lector a la terminal que creó en el Paso 3.

Cada terminal admite un lector de tarjetas asignado. Puede reasignar lectores en cualquier momento desde la lista de lectores de tarjetas.

## Paso 6: Diseñe su comprobante (opcional para el primer día)

Spwig crea automáticamente una plantilla de comprobante predeterminada. Puede comenzar a vender inmediatamente sin tocarlo: el predeterminado imprime el nombre de su tienda, dirección, venta detallada, método de pago y un pie de página "¡Gracias por su compra!".

Cuando esté listo para personalizar, vaya a **POS > Plantillas de comprobante**. Las opciones incluyen su logotipo, número de identificación fiscal, código QR de promoción, política de devoluciones y ancho de papel (58mm o 80mm para impresoras térmicas). Puede crear plantillas separadas por tienda o por grupo de tiendas.

## Paso 7: Abra su primer turno

Los turnos rastrean quién procesó las ventas y cuánto efectivo debe haber en el cajón. Los cajeros abren y cierran turnos en el propio POS.

1. En el dispositivo emparejado, vaya a `/pos/` e inicie sesión con sus credenciales de personal.
2. Seleccione la terminal y la ubicación de la tienda.
3. Spwig le pide que **cuente el efectivo inicial** - ingrese la cantidad de efectivo ya en el cajón (ingrese `0` si el cajón está vacío).
4. Toque **Abrir turno**. El registro ahora está listo para vender.

Para una explicación completa sobre turnos, movimientos de efectivo y informes de reconciliación, consulte [Gestión de turnos de POS](pos-shifts).

## Paso 8: Realice su primera venta

Una vez que un turno esté abierto, vender es sencillo:

1. Busque productos por nombre, escanee un código de barras o navegue por categorías para agregar artículos al carrito.
2. Aplicar un descuento o código de cupón si es necesario.
3. Toque **Cobrar** para comenzar el pago. Elija el método de pago (efectivo, tarjeta a través del lector, o pago combinado).
4. Para pagos con tarjeta, el lector solicita al cliente que toque o inserte su tarjeta.
5. El comprobante se imprime automáticamente (o muestra una opción de comprobante digital). El pedido se guarda en su historial de pedidos en tiempo real.

## Paso 9: Cierre del turno al final del día

Cerrar un turno bloquea el registro y produce un resumen de reconciliación.

1. Desde el menú de POS, toque **Cerrar turno**.
2. Cuenta el efectivo en el cajón e ingrese el total cuando se le pida.
3. Spwig calcula el efectivo esperado basado en el efectivo inicial, ventas en efectivo y cualquier movimiento de efectivo durante el turno, y le muestra la diferencia.
4. Confirme para cerrar. El informe del turno se guarda y es visible en **POS > Turnos** en su administración.

Registre cualquier efectivo retirado del cajón o agregado durante el día como **movimientos de efectivo** (a través del menú de turno) en lugar de ajustar el recuento final - esto mantiene su reconciliación precisa.

## Consejos

- Complete los pasos 1 a 5 antes de su primer día de operación.


Los pasos 6 a 9 pueden realizarse el mismo día.
- Utilice una contraseña de personal fuerte pero memorable: el personal de la caja registra sus credenciales en el terminal, por lo que las contraseñas excesivamente complejas los ralentizan.
- Si el lector de tarjetas no aparece en línea, haga clic en **Sincronizar lectores** en la página de Lectores de tarjetas para obtener el estado más reciente de su proveedor.
- Pruebe el flujo completo (abrir turno → venta → recibo → cerrar turno) con una transacción de prueba de $0.01 antes de su período de comercio intenso.
- El POS funciona sin conexión para ventas básicas en efectivo.

Los pagos con terminal de tarjeta requieren una conexión a internet para autorizarlos.
- Puede tener múltiples terminales en una misma ubicación de tienda: agregue un nuevo registro de terminal en el administrador y asígnelo a un dispositivo diferente.