---
title: Configuración de la tienda
---

La Configuración de la tienda es el lugar central para configurar la identidad, la localización, la marca y las preferencias operativas de su tienda. Vaya a **Configuración > Configuración de la tienda** para comenzar.

![Pestaña general de configuración de la tienda](/static/core/admin/img/help/store-settings/store-settings-general.webp)

## Pestaña General

La pestaña **General** contiene los ajustes de identidad principales de su tienda.

### Identidad de la tienda

- **Nombre de la tienda** — El nombre de visualización mostrado en los títulos de las páginas, los correos electrónicos y la cabecera del panel de administración.
- **Eslogan** — Una breve descripción de su tienda, utilizada en SEO y en el intercambio en redes sociales.
- **URL del sitio** — La dirección web pública de su tienda. Se utiliza en correos electrónicos, generación de mapas del sitio y creación de enlaces.
- **URL de la tienda sin servidor (headless)** — Solo para tiendas cuyos clientes compran en un sitio separado conectado a través de la API de Spwig. Introduzca la dirección de ese sitio, por ejemplo `https://shop.example.com`. Cuando los clientes soliciten un restablecimiento de contraseña allí, el enlace en el correo electrónico abrirá ese sitio. Déjelo vacío si los clientes compran en la tienda de Spwig.

### Información de contacto

- **Correo electrónico de contacto** — Recibe notificaciones de pedidos y se muestra en las comunicaciones con los clientes.
- **Número de teléfono** — Número de teléfono de soporte opcional que se muestra en el pie de página y en los correos electrónicos.

### Dirección comercial

Introduzca su dirección completa (calle, ciudad, estado, código postal, país). Se utiliza para:
- Cálculos del origen del envío
- Cálculos de impuestos
- Requisitos legales y facturas

## Marca

### Logotipo

Suba el logotipo de su tienda (se recomienda PNG o SVG, ~200x50px con fondo transparente). El logotipo aparece en:
- La cabecera de la tienda
- Plantillas de correo electrónico
- El panel de administración

### Favicon

Suba un favicon cuadrado (ICO o PNG, 32x32px). Aparece como:
- Icono de la pestaña del navegador
- Icono de marcador
- Icono de la pantalla de inicio móvil

## Localización

### Idioma predeterminado

Elija el idioma principal de su tienda entre 10 opciones admitidas:

| Idioma | Código |
|----------|------|
| Inglés | en |
| Español | es |
| Francés | fr |
| Alemán | de |
| Portugués | pt |
| Japonés | ja |
| Chino simplificado | zh-hans |
| Chino tradicional | zh-hant |
| Ruso | ru |
| Árabe | ar |

El idioma predeterminado controla el idioma de la interfaz de administración y el valor predeterminado para el contenido de la tienda.

### Zona horaria

Seleccione la zona horaria de su tienda para obtener marcas de tiempo de pedidos precisas, promociones programadas e informes.

### Moneda

- **Moneda predeterminada** — La moneda principal para precios y contabilidad.
- **Multimoneda** — Habilítela para permitir que los clientes vean los precios en su moneda preferida con conversión automática utilizando tasas de cambio en tiempo real.

Configure monedas adicionales en **Configuración > Configuración de la tienda > Moneda**.

## Configuración de comercio electrónico

### Finalización de compra como invitado

Permita compras sin crear una cuenta:
- Flujo de finalización de compra más rápido
- Menos fricción para compradores por primera vez
- Captura menos datos del cliente

### Momento de creación de cuenta

Controle cuándo se solicita a los clientes que creen una cuenta:

| Opción | Descripción |
|--------|-------------|
| **Después de la compra (Recomendado)** | Solicitar la creación de cuenta después de un pedido exitoso — aprovecha la buena voluntad posterior a la compra para la mejor conversión |
| **Durante la finalización de compra** | Crear una cuenta antes de que se procese el pago |
| **Antes de la finalización de compra** | Requerir una cuenta antes de comprar (no recomendado — reduce la conversión) |

También puede establecer un **Mensaje de creación de cuenta** personalizado para explicar los beneficios del registro.

### Valores predeterminados de inventario

- **Seguimiento de inventario** — Habilitar el seguimiento de existencias globalmente
- **Umbral de stock bajo** — Nivel de stock en el que se envían alertas de stock bajo al correo electrónico del administrador (predeterminado: 10 unidades)

### Inteligencia de inventario

![Tarjeta de Inteligencia de inventario que muestra los campos Tiempo de anticipación de pedido predeterminado, Multiplicador de stock de seguridad, Ventana de cálculo de velocidad, Permitir pedidos pendientes por defecto y Frecuencia de alertas de stock bajo](/static/core/admin/img/help/store-settings/ecommerce-inventory-intelligence.webp)

Estos ajustes calibran los cálculos automáticos de reposición, stock de seguridad y velocidad de ventas, y controlan cómo se manejan las situaciones de agotamiento de stock y stock bajo.

- **Tiempo de reabastecimiento por defecto (días)** — Cuántos días suele tardar en recibir el reabastecimiento de su proveedor una vez que realiza un pedido (predeterminado: 14).

La previsión utiliza esto para marcar los productos que necesitan reabastecimiento *ahora* para evitar un agotamiento de stock antes de que llegue el nuevo inventario.
- **Multiplicador de stock de seguridad** — Un margen aplicado sobre la demanda esperada para absorber picos de ventas o retrasos del proveedor.

Por ejemplo, un multiplicador de `1.5` incorpora un margen del 50% sobre su stock de seguridad calculado; `2.0` lo duplica.

Aumente este valor para productos donde el agotamiento es costoso (los más vendidos, artículos estacionales); bájelo para el inventario de rotación lenta que no desea sobrepedir.
- **Ventana de cálculo de velocidad (días)** — La ventana de retrospectiva que Spwig utiliza para calcular la velocidad de ventas de cada producto, lo cual a su vez impulsa las sugerencias de reabastecimiento y las cifras de días de suministro (predeterminado: 30).

Una ventana más corta reacciona más rápido a los cambios recientes en la demanda; una ventana más larga suaviza los picos estacionales para que una sola semana ocupada no sesgue la previsión.
- **Permitir pedidos pendientes por defecto** — La configuración inicial de pedidos pendientes aplicada a los productos recién creados (desactivado por defecto).

Cada producto aún puede sobrescribirlo individualmente en su propia página de producto, y los productos existentes conservan la configuración que ya tengan; cambiar esto solo modifica el valor predeterminado con el que comienzan los nuevos productos, no actualiza retroactivamente su catálogo.
- **Frecuencia de alertas de stock bajo** — Con qué frecuencia su aplicación móvil de Spwig se notifica sobre el stock bajo: **Tiempo real** envía una notificación push en el momento en que un producto cruza su umbral de stock bajo; **Resumen diario** y **Resumen semanal** en cambio envían una única notificación push que resume todos los productos actualmente con stock bajo según esa programación.

Esta configuración solo surte efecto mientras **Alertas de stock bajo** (Configuración de correo electrónico, a continuación) esté habilitada; con las alertas desactivadas, no se envían notificaciones con ninguna frecuencia.

### Documentos y facturación

![Tarjeta de Documentos y facturación que muestra los campos de ID Fiscal / Número de IVA, Texto de pie de factura, Texto de pie de nota de envío y Ancho del logotipo del documento, rellenados con valores de ejemplo](/static/core/admin/img/help/store-settings/ecommerce-documents-invoicing.webp)

Estos campos rellenan las facturas y notas de envío que Spwig genera para los pedidos; por ejemplo, cuando un comerciante descarga o envía por correo electrónico una factura en PDF, o imprime una nota de envío para un envío.

- **ID Fiscal / Número de IVA** — Su número de identificación fiscal de la empresa. Se imprime en las facturas generadas para que cumplan con los requisitos de documentación fiscal local.
- **Texto de pie de factura** — Texto libre mostrado en la parte inferior de cada factura generada. Usos comunes: condiciones de pago ("Pago debido dentro de los 30 días"), un mensaje de agradecimiento o detalles de transferencia bancaria.
- **Texto de pie de nota de envío** — Texto libre mostrado en la parte inferior de cada nota de envío generada. Usos comunes: instrucciones de devolución o una nota para el equipo de almacén/cumplimiento.
- **Ancho del logotipo del documento (px)** — El ancho de su logotipo de tienda tal como aparece en las facturas y notas de envío en PDF generadas (predeterminado: 200px). La altura se escala automáticamente para coincidir, por lo que se preservan las proporciones de su logotipo. La imagen del logotipo en sí proviene de su **Logotipo** (Marca, arriba); los logotipos SVG no se dibujan en documentos PDF, por lo que cargue una versión PNG o JPG de su logotipo si usa arte vectorial en la tienda.

## Configuración de correo electrónico

Configure los ajustes de entrega de correo electrónico en **Configuración > Cuentas de correo electrónico** y **Configuración > Plantillas de correo electrónico**. Consulte [Configuración de correo electrónico](/help/email-configuration) para obtener todos los detalles.

Ajustes clave de correo electrónico disponibles en Configuración de la tienda:

- **Correos de confirmación de pedido** — Activar o desactivar los correos de confirmación automáticos
- **Correos de notificación de envío** — Activar o desactivar las notificaciones de actualización de envío
- **Alertas de stock bajo** — Enviar alertas al correo electrónico del administrador cuando el stock cae por debajo del umbral
- **Modo de entrega de correo electrónico** — En vivo (entrega normal), Pausado (retener todos los correos) o Solo registro (registrar pero nunca enviar)
- **Correo de redirección de prueba** — Redirigir todos los correos salientes a una única dirección para pruebas

## Configuración de seguridad

### Autenticación de dos factores (2FA)

Controlar si el personal está obligado a usar la autenticación de dos factores:

| Ajuste | Descripción |
|---------|-------------|
| **Opcional** | El personal puede elegir habilitar la 2FA, pero no es obligatorio |
| **Recomendado** | El personal ve un aviso que les anima a configurar la 2FA |
| **Obligatorio** | El personal no puede acceder al panel de administración hasta que la 2FA esté habilitada |

- **Período de gracia (días)** — Cuántos días tiene el personal para configurar la 2FA después de que se active la obligación
- **Permitir dispositivos de confianza** — Permite al personal omitir la verificación de 2FA en dispositivos reconocidos durante un número determinado de días

Una vez que alguien tiene la 2FA en su cuenta, su contraseña por sí sola ya no le permite iniciar sesión. Hasta que introduzca un código o use un dispositivo de confianza, permanecerá sin sesión en todas partes, incluida la tienda en línea y la aplicación móvil. Cuando alguien activa la 2FA, mantiene la sesión iniciada en el navegador que utilizó, pero debe iniciar sesión de nuevo con un código en otros navegadores y en la aplicación móvil.

El punto de venta es la excepción: el personal inicia sesión en un terminal de POS solo con su contraseña, y ese inicio de sesión solo abre el POS, no el panel de administración.

## Consentimiento de cookies

Configurar el banner de consentimiento de cookies mostrado a los visitantes de la tienda:

- **Consentimiento de cookies habilitado** — Mostrar u ocultar el banner de cookies
- **Posición del banner** — Dónde aparece el banner en la pantalla (barra inferior, ventana emergente en la esquina, etc.)
- **Modo de consentimiento** — Aviso simple, opt-in o opt-out
- **Título y texto del banner** — Encabezado y descripción personalizables mostrados a los visitantes
- **Descripciones de categorías** — Descripciones separadas para cookies de analítica, marketing y funcionales

Todos los campos de texto del banner admiten traducciones para tiendas multilingües.

## Comunicaciones

La pestaña **Comunicaciones** controla cómo su tienda obtiene, confirma y permite a los clientes gestionar el consentimiento para correos electrónicos y SMS de marketing. Estos ajustes determinan su postura de cumplimiento legal (GDPR para correos electrónicos, TCPA para SMS), por lo que revíselos con su propio asesor legal antes del lanzamiento: Spwig proporciona los controles, no los consejos.

![Pestaña de comunicaciones que muestra las tarjetas de Consentimiento de marketing por correo electrónico, Preferencias y baja, y Consentimiento de SMS](/static/core/admin/img/help/store-settings/communications-tab.webp)

### Consentimiento de marketing por correo electrónico

- **Habilitar doble opt-in para correos electrónicos de marketing** — Cuando está activado, a un cliente que se suscribe al marketing por correo electrónico se le envía un correo de confirmación y debe hacer clic en el enlace incluido antes de que Spwig le envíe cualquier mensaje de marketing. Cuando está desactivado, marcar la casilla de opt-in de marketing es suficiente por sí solo. Habilitado por defecto, en línea con las mejores prácticas de GDPR.
- **Estado inicial de opt-in de marketing** — El estado inicial de opt-in de marketing aplicado a las cuentas de cliente recién creadas. Desactivado por defecto (opt-out de GDPR), por lo que los nuevos clientes comienzan sin suscripción al marketing por correo electrónico hasta que se suscriban activamente.

Cuando el doble opt-in está activado, suscribirse desencadena un correo de confirmación con un enlace de verificación. Hasta que el cliente haga clic en él, se le registra como suscrito pero no confirmado, y los envíos de marketing lo omiten: el correo transaccional (confirmaciones de pedido, actualizaciones de envío, restablecimientos de contraseña) nunca se ve afectado por este ajuste.

### Preferencias y baja

- **Habilitar centro de preferencias del cliente** — Cuando está activado, los clientes pueden gestionar sus preferencias de correo electrónico y SMS desde una página de autoservicio enlazada desde su panel de cuenta. Cuando está desactivado, esa página y su API de soporte devuelven no disponible y el enlace del panel se oculta. Los enlaces de baja con un clic en sus correos electrónicos siguen funcionando en cualquier caso: esa vía de escape es obligatoria para el cumplimiento y no se ve afectada por esta conmutación.
- **Recopilar motivos de baja** — Cuando está activado, la página de baja con un clic le pide al cliente un breve motivo antes de confirmar: *Recibo demasiados correos electrónicos*, *El contenido no me es relevante*, *Nunca me suscribí a esto*, *Ya no estoy interesado* u *Otro*. El motivo que selecciona el cliente se registra en la pista de auditoría de consentimiento para que pueda revisar los patrones de baja con el tiempo.

### Consentimiento de SMS

- **Requerir verificación por SMS** — Cuando está en **activado** (por defecto), el cliente debe verificar su número de teléfono con un código único antes de que Spwig le envíe cualquier SMS, incluidos mensajes de marketing.

Cuando está desactivado, marcar la casilla de aceptación de SMS es suficiente para comenzar a enviar.

Este valor predeterminado se cambió a **activado** por motivos de seguridad TCPA: deséctelo solo si tiene otro paso de verificación en su flujo de registro.

## Modo de mantenimiento

Habilite el modo de mantenimiento para mantener su tienda fuera de línea temporalmente:
- Muestra un mensaje de mantenimiento personalizado a los visitantes
- Puede vincular una **Página de mantenimiento** creada en el constructor de páginas para una experiencia de mantenimiento completamente con marca
- Restringe el acceso solo a los usuarios administradores
- Útil durante actualizaciones o migraciones importantes

## Redes sociales

Vincule los perfiles de redes sociales de su tienda. Aparecen en el pie de página y en las plantillas de correo electrónico:

- **URL de Facebook**
- **URL de Twitter**
- **URL de Instagram**
- **URL de LinkedIn**

## Configuración de SEO

Establezca las etiquetas meta predeterminadas que se usan cuando las páginas no tienen sus propias configuraciones de SEO:

- **Título meta** — Título de página predeterminado (máximo 60 caracteres)
- **Descripción meta** — Descripción predeterminada que se muestra en los resultados de búsqueda (máximo 160 caracteres)
- **Palabras clave meta** — Palabras clave predeterminadas separadas por comas

## Configuración de impuestos

Configure la recaudación de impuestos en **Configuración > Configuración de impuestos**:

1. **Método de cálculo** — Por dirección de envío, dirección de facturación o ubicación de la tienda
2. **Tasas de impuestos** — Defina tasas por región y clase de impuesto de producto
3. **Visualización de impuestos** — Muestre los precios con impuestos, sin impuestos o ambos

## Consejos

- Establezca correctamente su zona horaria antes de procesar cualquier pedido — afecta a todos los registros de hora y informes.
- Habilite el pago sin registro para mejorar las tasas de conversión.
- Complete su dirección de negocio para cálculos precisos de envío y impuestos.
- Suba un logotipo y un favicon para una experiencia profesional y con marca.
- Use el momento de creación de cuenta **Después de la compra** para obtener mejores tasas de registro.
- Habilite el cumplimiento de la autenticación de dos factores para el personal para proteger su administración de la tienda.
- Pruebe los flujos de correo electrónico usando la configuración **Redirección de correo electrónico de prueba** antes de ir a producción.
- Establezca el **Tiempo de reorden predeterminado** para que coincida con su proveedor más lento regular — la predicción de reorden aplica este valor único en todo su catálogo, así que sea conservador con el valor más largo de sus productos.
- Acortar la **Ventana de cálculo de velocidad** si tiene promociones o reposiciones frecuentes y quiere que la predicción reaccione rápidamente a las ventas de los últimos días; alargue la ventana para una vista más estable y menos propensa a picos de demanda.
- Si activa **Permitir pedidos de devolución por defecto**, recuerde que solo establece el punto de partida para los productos creados *después* del cambio — vuelva a revisar los productos existentes individualmente si quiere que los pedidos de devolución estén habilitados en todo su catálogo actual también.
- Ajuste **Frecuencia de alerta de existencias bajas** según qué tan activamente gestione el stock: **En tiempo real** para catálogos de movimiento rápido donde cada riesgo de agotamiento de existencias requiera atención inmediata, **Resumen diario** o **Resumen semanal** para evitar el agotamiento de alertas en un catálogo más grande.
- Complete su **ID de impuesto / Número de IVA** y el texto del pie de página antes de que salga su primer comprobante real a un cliente — ambos campos están en blanco por defecto.
- Si su **Logotipo** es un SVG, suba una versión PNG o JPG también — **Ancho del logotipo del documento** no tiene efecto en los PDFs porque Spwig no puede dibujar arte de SVG en las facturas y hojas de envío generadas.
- Deje **Habilitar la confirmación doble para correos electrónicos de marketing** en **activado** a menos que tenga una razón específica para desactivarlo — es la opción predeterminada más segura para el RGPD y protege su reputación de remitente al mantener direcciones no verificadas fuera de sus envíos de marketing.
- Deje **Estado predeterminado de opt-in de marketing** en **desactivado**.

La verificación previa del consentimiento de marketing para nuevas cuentas socava el requisito de registro de GDPR, incluso si un cliente podría desmarcarlo técnicamente.
- No deshabilites **Habilitar el Centro de Preferencias del Cliente** solo para simplificar su panel de control de cuenta — sin él, los clientes aún pueden darse de baja de un solo tipo de mensaje, pero pierden la capacidad de ajustar sus preferencias (por ejemplo, mantener las actualizaciones de envío pero dejar de recibir el boletín informativo).
- Mantenga **Requerir verificación por SMS** activado, a menos que su flujo de registro ya confirme los números de teléfono de otra manera (por ejemplo, un inicio de sesión basado en SMS) — el ajuste existe específicamente para mantenerlo dentro de las reglas TCPA.

## Solución de problemas

**Los cambios no aparecen en la tienda en línea:**
- Limpie la caché de su navegador
- Ejecute una limpieza de caché desde el panel de administración
- Verifique si el modo de mantenimiento está activado accidentalmente

**Los correos electrónicos no se envían:**
- Verifique la configuración de su proveedor de correo electrónico en Configuración de Correo Electrónico
- Asegúrese de que **El modo de entrega de correo electrónico** esté configurado en **En vivo**
- Asegúrese de que **El correo electrónico de redirecciónamiento de prueba** esté en blanco si desea que los correos electrónicos se envíen a destinatarios reales

**La conversión de moneda no funciona:**
- Verifique que su proveedor de tasas de cambio esté conectado
- Revise las credenciales de la API en la configuración de tasas de cambio
- Intente actualizar las tasas manualmente

**Los correos electrónicos de marketing no llegan a los clientes que se registraron:**
- Verifique si **Habilitar el doble registro para correos electrónicos de marketing** está activo — si es así, el cliente debe hacer clic en el enlace de confirmación en el correo electrónico de verificación antes de que se reanude el envío de correos de marketing
- Pida al cliente que revise el correo electrónico no deseado/correo basura para el correo de confirmación
- Confirme que la opción de registro de marketing del cliente aún esté activa en sus preferencias — un clic de cancelación de registro lo desactiva

**Los clientes dicen que no pueden encontrar el centro de preferencias:**
- Verifique que **Habilitar el Centro de Preferencias del Cliente** esté activo — cuando está desactivado, el enlace del panel de control se oculta y la página no está disponible por diseño
- El enlace de cancelación de recepción en cualquier correo electrónico de marketing siempre funciona independientemente de este ajuste, así que indique a los clientes que lo usen como alternativa