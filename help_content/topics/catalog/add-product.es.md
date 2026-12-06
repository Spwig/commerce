---
title: Agregar un producto
---

Esta guía le muestra cómo crear un nuevo producto en su tienda. El formulario de producto está organizado en secciones que cubren información básica, medios, precios, inventario, SEO y más, para que pueda completar todo de una vez o volver más tarde para finalizar las secciones.

## Comenzar

Desde la barra lateral, vaya a **Productos > Todos los productos** para ver su catálogo de productos. Haga clic en el botón **+ Agregar producto** en la esquina superior derecha para abrir el formulario de creación de producto.

![Página de lista de productos](/static/core/admin/img/help/add-product/product-list-page.webp)

## Información básica

La sección **Información básica** es donde define la identidad central de su producto.

![Formulario de agregar producto](/static/core/admin/img/help/add-product/add-product-form.webp)

### Campos obligatorios

- **Nombre** — El nombre del producto que se muestra a los clientes. Haga clic en el icono del globo para agregar traducciones a otros idiomas.
- **Slug** — Versión del nombre apta para URL (generada automáticamente). Personalícela si es necesario.
- **SKU** — Su código interno de unidad de mantenimiento de inventario.
- **Tipo de producto** — Elija entre: Simple, Variable, Digital, Paquete, Tarjeta de regalo, Personalizable, Configurable o Reserva.
- **Categoría** — Asigne el producto a una categoría para organizarlo y facilitar la navegación en la tienda.

### Estado y visibilidad

Se encuentra en la sección **Estado** en la parte inferior del formulario:

- **Estado** — Establezca en **Borrador** mientras trabaja, **Publicado** cuando esté listo para vender, o **Descontinuado** para productos que ya no ofrece.
- **Es destacado** — Marque para resaltar este producto en su tienda.
- **Es producto digital** — Marque si este producto incluye descargas digitales (archivos, licencias). Puede combinarse con cualquier tipo de producto.
- **Ocultar de la tienda** — Oculta el producto de las listas del catálogo, manteniéndolo disponible como opción de configurador o componente de paquete.

### Campos opcionales

- **Marca** — Asocie con una marca si aplica.
- **Etiquetas** — Asigne una o más etiquetas en la tarjeta **Etiquetas** más abajo en esta pestaña. Las etiquetas son diferentes de las Colecciones: son etiquetas rápidas y de formato libre para organizar y filtrar productos, en lugar de un agrupamiento de merchandising. Comience a escribir para buscar una etiqueta existente o escriba un nuevo nombre para crear una al vuelo. Consulte el tema de ayuda **Etiquetas de producto** para crear, renombrar y eliminar en lote etiquetas directamente.

![La tarjeta de Etiquetas en la pestaña de Información básica, con dos etiquetas aplicadas en el selector de etiquetas](/static/core/admin/img/help/add-product/tags-card.webp)

### Descripciones del producto

- **Descripción corta** — Aparece en las listas y tarjetas de productos. Manténgala breve y atractiva.
- **Descripción completa** — Descripción detallada del producto que se muestra en la página de detalles del producto. Use el editor de texto enriquecido para agregar formato, imágenes, videos y tablas.

Ambos campos de descripción admiten la función de traducción: haga clic en el icono del globo para proporcionar contenido en otros idiomas.

### Características y especificaciones

La sección **Detalles del producto** contiene dos campos de datos estructurados:

- **Características** — Pares de clave-valor para los puntos destacados del producto (p. ej., "Vida de la batería: 20 horas").
- **Especificaciones** — Detalles técnicos para la pestaña de especificaciones en la página del producto (p. ej., "Procesador: Intel i7").

## Medios

La sección **Medios** le permite gestionar las imágenes del producto usando la Biblioteca de Medios integrada.

![Pestaña de Medios](/static/core/admin/img/help/add-product/media-tab.webp)

1. Haga clic en **+ Agregar imágenes desde la Biblioteca de Medios** para abrir el selector de medios.
2. Seleccione imágenes existentes o cargue nuevas directamente.
3. Arrastre las imágenes para reordenarlas: la **primera imagen** se convierte en la imagen principal del producto que se muestra en las listas y tarjetas.

El campo **Tipo de galería**, en la tarjeta **Configuración de galería** debajo de la lista de imágenes, controla cómo se muestran las imágenes en la tienda: Galería estándar, Carrusel, Diseño de cuadrícula, Galería con zoom o Vista 360°.

## Precios

Establezca los precios de su producto y configure las ventas.

![Pestaña de Precios](/static/core/admin/img/help/add-product/pricing-tab.webp)

### Precio regular

- **Precio regular** — El precio de venta al por menor estándar que verán los clientes.

La moneda se establece junto con el importe del precio.
- **Coste** — Su coste de los bienes, utilizado para los cálculos de beneficio.

Esto nunca se muestra a los clientes.

### Configuración de ofertas

Configure descuentos temporales:

- **Tipo de oferta** — Elija entre: Sin oferta, Precio de oferta fijo, Descuento en cantidad o Descuento en porcentaje.
- **Valor de la oferta** — El importe o porcentaje del descuento.
- **Fecha de inicio de la oferta / Fecha de fin de la oferta** — Programe cuándo se activa y expira la oferta. Déjelo vacío para un inicio inmediato o sin fecha de fin.

### Precios en varias divisas

Si la multi-divisa está habilitada en su tienda, aparece un campo **Estrategia de precios**:

- **Precios dinámicos** — Los precios en otras divisas se calculan automáticamente utilizando sus tasas de cambio configuradas.
- **Precios fijos** — Establezca un precio específico para cada divisa de forma independiente utilizando la sección **Precios en varias divisas** que aparece a continuación.

## Inventario

Gestione los niveles de existencias, el comportamiento del envío y los atributos físicos del producto.

![Pestaña de inventario](/static/core/admin/img/help/add-product/inventory-tab.webp)

### Gestión de existencias

- **Seguir inventario** — Habilite para seguir las cantidades de existencias (habilitado por defecto).
- **Umbral de existencias bajas** — Reciba alertas cuando las existencias bajen por debajo de este número (predeterminado: 5).
- **Permitir pedidos anticipados** — Habilite para aceptar pedidos incluso cuando no hay existencias. Los nuevos productos comienzan con el valor **Permitir pedidos anticipados por defecto** de **Configuración > Configuración de la tienda > Comercio**, pero puede sobrescribirlo por producto aquí en cualquier momento.
- **Acción cuando no hay existencias** — Sobrescriba el comportamiento de todo el sitio o de la categoría cuando este producto se agote: ocultarlo, mostrarlo como no disponible, mostrar un botón "Avíseme" o permitir pedidos anticipados.

Las cantidades de existencias se gestionan por almacén. Después de guardar el producto, use la sección **Artículos de existencias** en la parte inferior del formulario (o navegue a **Productos > Artículos de existencias**) para establecer las cantidades en cada ubicación del almacén.

### Atributos físicos

Introduzca el peso (kg) y las dimensiones (largo, ancho, alto en cm) del producto para cálculos de envío precisos.

### Envío

- **Requiere envío** — Si este producto necesita ser enviado al cliente. Activado por defecto para productos físicos; su tienda y el proceso de pago lo utilizan para decidir si recopilar una dirección de envío y cotizar el porte para el pedido. Spwig lo desactiva automáticamente para productos digitales, de reserva y tarjetas regalo, ya que estos nunca se envían por correo — no necesita (y no puede) volver a activarlo para esos tipos de productos. Déjelo marcado para un producto físico que resulte ser adyacente a lo digital, como una tarjeta regalo impresa que se envía en una caja.
- **Paquete de envío preferido** — Opcionalmente, elija uno de sus paquetes de envío configurados. Cuando se establece, se utilizan las propias dimensiones del paquete para los cálculos de tarifas de envío en lugar del peso y las dimensiones de este producto anteriores — útil cuando un producto siempre se envía en la misma caja o sobre estándar. Déjelo vacío para utilizar los propios atributos físicos del producto. Gestione los paquetes disponibles en **Envío > Paquetes**.

### Pedido anticipado

Use la tarjeta **Pedido anticipado** para vender un producto antes de que tenga existencias — útil para lanzamientos inminentes para los que desea comenzar a aceptar pedidos antes del lanzamiento:

- **Es pedido anticipado** — Habilite para permitir a los clientes comprar este producto incluso mientras no hay existencias.
- **Fecha de disponibilidad del pedido anticipado** — La fecha de disponibilidad prevista, mostrada a los clientes.
- **Mensaje de pedido anticipado** — Un mensaje personalizado breve mostrado a los clientes, de hasta 200 caracteres (p. ej., "Se envía en marzo de 2026").

### Identificadores de producto

Códigos de producto estándar para listados en mercados y sistemas de inventario:

- **GTIN** — Número de artículo de comercio global
- **EAN** — Número de artículo europeo
- **UPC** — Código de producto universal (EE. UU.)
- **ISBN** — Para libros
- **ASIN** — Identificador de Amazon
- **MPN** — Número de pieza del fabricante

### Envío internacional / aduanas

Requerido para envíos internacionales (expanda la sección **Envío internacional / Aduanas**):

- **Código HS** — Código de clasificación del Sistema Armonizado
- **País de Origen** — Lugar donde se fabrica el producto
- **Precio Unitario Aduanero** — Valor declarado por unidad para aduanas
- **Número de Licencia de Exportación** — Requerido solo para artículos controlados o restringidos
- **Vencimiento de la Licencia de Exportación** — Fecha de expiración de la licencia de exportación

## SEO

Optimice la visibilidad de su producto en los motores de búsqueda.

![Pestaña SEO](/static/core/admin/img/help/add-product/seo-tab.webp)

- **Meta Title** — El título que se muestra en los resultados del motor de búsqueda. Haga clic en el icono del globo para traducir.
- **Meta Description** — Una breve descripción para los resultados de búsqueda (máx. 160 caracteres). Haga clic en el icono del globo para traducir.
- **Generar SEO automáticamente** — Marque para generar automáticamente el contenido de SEO cuando se guarde el producto.

Una vista previa en vivo de **Resultado de Búsqueda** muestra exactamente cómo aparecerá su producto en los resultados de búsqueda de Google.

## Configuración de la página del producto

En la pestaña **Avanzado**, la tarjeta **Configuración de la Página del Producto** le permite controlar cómo se ve la página de la tienda de este producto:

- **Plantilla de Página** — Anule el diseño predeterminado de la página de producto del sitio para este único producto: Clásico, Ancho Completo, Enfoque en Galería o Digital. Déjelo configurado en **Usar Predeterminado del Sitio** para heredar el diseño que especifique su configuración de Diseño; la mayoría de los productos deben permanecer en el predeterminado para que los cambios de plantilla allí se apliquen automáticamente.
- **Mostrar Productos Relacionados** — Muestra productos relacionados en la parte inferior de la página.
- **Mostrar Reseñas** — Muestra las reseñas de los clientes.
- **Mostrar Especificaciones** — Muestra la pestaña de especificaciones.

El campo **Tipo de Galería** — que controla cómo se muestran las imágenes del producto (Galería Estándar, Carrusel, Diseño de Cuadrícula, Galería con Zoom o Vista 360°) — se configura por separado, en la pestaña **Medios**.

![Pestaña Avanzado que muestra la tarjeta Configuración de la Página del Producto con un menú desplegable de Plantilla de Página, y la tarjeta Detalles Técnicos debajo](/static/core/admin/img/help/add-product/advanced-tab.webp)

## Canal de ventas

El campo **Canal de Ventas** (en la sección Estado) controla dónde se puede vender el producto:

- **Todos los Canales** — Disponible en línea y en la tienda (POS).
- **Solo en Línea** — No disponible a través de terminales POS.
- **Solo en Tienda** — No listado en línea; solo disponible en su tienda física.

También está disponible un campo **Código de Barras** para el escaneo de códigos de barras POS.

## Guardar su producto

Cuando esté listo, use los botones de guardar en la esquina superior derecha. Su producto será visible en la tienda una vez que su estado se establezca en **Publicado**.

## Consejos

- Comience con el estado **Borrador** para que pueda perfeccionar el producto antes de que los clientes lo vean.
- Suba varias imágenes; los productos con varias fotos tienen una mejor tasa de conversión.
- Complete los campos de **SEO** para mejorar la detectabilidad en los motores de búsqueda.
- Use **Categorías**, **Marcas** y **Etiquetas** para ayudar a los clientes a navegar por su catálogo.
- Para productos variables (por ejemplo, diferentes tamaños o colores), elija el tipo **Producto Variable** y agregue variantes después de guardar.
- Use **Características** y **Especificaciones** para agregar datos estructurados del producto que se muestran en pestañas dedicadas en la página del producto.
- Si **Requiere Envío** no se mantiene marcado, revise el **Tipo de Producto**: Spwig desactiva el envío automáticamente para productos Digitales, de Reservas y Tarjetas de Regalo, ya que ninguno de ellos se envía físicamente.
- Establezca un **Paquete de Envío Preferido** para productos que siempre se envían en la misma caja; esto le ahorra tener que mantener el peso y las dimensiones de ese producto en sincronía con la caja que realmente usa.