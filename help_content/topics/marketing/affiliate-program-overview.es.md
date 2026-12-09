---
title: Visión general del programa de afiliados
---

La función del programa de afiliados de Spwig le permite reclutar socios que promocionen sus productos a cambio de comisiones. Este canal de marketing extiende su alcance a través de influencers, blogueros, creadores de contenido y embajadores de marca que comparten enlaces de seguimiento únicos con su audiencia. Cuando alguien hace clic en un enlace de afiliado y realiza una compra, el afiliado gana una comisión y usted obtiene un cliente.

Esta visión general explica qué es el programa de afiliados, a quién va dirigido y cómo los comerciantes lo utilizan para construir una red de socios que impulsen las ventas.

![Panel de control del comerciante](/static/core/admin/img/help/affiliate-program-overview/merchant-dashboard.webp)

## Conceptos clave

Comprender estos términos fundamentales le ayudará a configurar y gestionar su programa de afiliados:

| Término | Definición |
|------|------------|
| **Afiliado** | Un socio que promociona sus productos y gana comisiones sobre las ventas remitidas |
| **Programa** | Una estructura de comisiones con tasas, reglas y configuraciones (puede crear varios programas) |
| **Enlace de seguimiento** | Una URL única que contiene el código del afiliado (por ejemplo, `yourstore.com/?ref=CODE`) |
| **Comisión** | El pago que gana un afiliado por una venta remitida, calculado según las reglas del programa |
| **Vigencia de la cookie** | Durante cuántos días persiste la cookie de seguimiento después de que un cliente haga clic en un enlace de afiliado |
| **Pago** | Un pago por volumen que resuelve múltiples comisiones aprobadas de una vez |
| **Panel de control del comerciante** | Su interfaz de administración para gestionar programas, afiliados, comisiones y pagos |
| **Portal de afiliados** | El panel de control accesible al público donde los afiliados ven sus ganancias, obtienen enlaces de seguimiento y solicitan pagos |

## Cómo funciona

El flujo de trabajo del afiliado sigue cuatro etapas principales:

### 1. Postularse

Los afiliados descubren su programa y presentan solicitudes a través del portal público de afiliados en `/affiliate/` en su tienda. Puede habilitar la **aprobación automática** para programas abiertos o la **revisión manual** para socios invitados.

### 2. Aprobar

Usted revisa las solicitudes pendientes en **Marketing > Afiliados**. Verifique el sitio web, la presencia en redes sociales y el ajuste de audiencia de cada solicitante antes de aprobarlo. Una vez aprobado, el afiliado recibe credenciales de inicio de sesión y puede acceder a su panel de control.

### 3. Promocionar

Los afiliados aprobados obtienen enlaces de referencia únicos desde su portal. Los comparten en artículos de blog, redes sociales, boletines por correo electrónico o en cualquier lugar donde se conecten con su audiencia. Spwig establece una cookie de seguimiento cuando alguien hace clic en el enlace.

### 4. Ganar

Cuando un cliente realiza un pedido dentro del período de vigencia de la cookie, en el navegador en el que hizo clic en el enlace, Spwig recuerda al afiliado con el pedido. Si hicieron clic en enlaces de varios afiliados, el último cuenta. Spwig crea la comisión cuando el pedido se entrega. Las ventas en el mostrador, las renovaciones de suscripción y los pedidos que usted mismo cree no generan comisión. Usted revisa y aprueba las comisiones en **Marketing > Comisiones**, luego procesa los pagos cuando los afiliados alcancen el límite mínimo de pago.

## Vista general del flujo de trabajo del comerciante

Como comerciante, gestiona todo el ciclo de vida del programa desde su panel de administración:

### Crear programas

Comience creando uno o más programas de afiliados en **Marketing > Programas de afiliados**. Cada programa tiene su propia estructura de comisiones, período de vigencia de la cookie y configuraciones de aprobación. Podría crear programas separados para influencers (comisión más alta) frente a socios generales (comisión más baja).

### Revisar solicitudes

Las solicitudes nuevas de afiliados aparecen en **Marketing > Afiliados** con un estado de **Pendiente**. Revise cada solicitud para verificar que el socio sea adecuado para su marca. Aprobar para activar su cuenta o rechazar con un motivo.

### Aprobar comisiones

Cuando los afiliados generan ventas, las comisiones aparecen en **Marketing > Comisiones** con un estado de **Pendiente**. Revise el pedido vinculado para verificar que sea legítimo (no sea una autorreferral, no sea un pedido devuelto), luego apruebe o rechace en consecuencia.

### Procesamiento de pagos
Una vez que los afiliados acumulen comisiones aprobadas por encima de su umbral mínimo de pago, procese pagos masivos en **Marketing > Payouts**. Spwig se integra con PayPal y Airwallex para pagos automatizados, o puede registrar transferencias bancarias manuales.

## Resumen del flujo de trabajo de afiliados

Comprender cómo los afiliados experimentan su programa le ayuda a diseñar una incorporación y un soporte mejores:

### Solicitar
Los afiliados visitan su portal de afiliados, leen los detalles del programa (tasa de comisión, duración de la cookie, términos de pago) y envían una solicitud con su información de contacto y canales promocionales.

### Crear enlaces
Después de la aprobación, los afiliados inician sesión en su panel para generar enlaces de seguimiento. Pueden crear enlaces genéricos de la tienda o enlaces a productos/categorías específicas que deseen promocionar.

### Promocionar
Los afiliados comparten sus enlaces de seguimiento en cualquier lugar donde se conecten con clientes potenciales: publicaciones de blogs, videos de YouTube, historias de Instagram, boletines por correo electrónico o sitios de comparación.

### Solicitar pagos
Los afiliados siguen sus ingresos en tiempo real a través del panel del portal de afiliados. Cuando su saldo aprobado alcanza el umbral mínimo de pago, pueden solicitar un pago.

## Dónde encontrar cada función

| Función | Ubicación en el panel de administración | Descripción |
|---------|---------------|-------------|
| **Programs** | Marketing > Affiliate Programs | Crear y configurar estructuras de comisiones |
| **Affiliates** | Marketing > Affiliates | Revisar solicitudes, gestionar cuentas de afiliados |
| **Commissions** | Marketing > Commissions | Revisar y aprobar comisiones pendientes |
| **Payouts** | Marketing > Payouts | Procesar pagos masivos a afiliados |
| **Settings** | Marketing > Affiliate Settings | Configuración global, proveedores de pago, personalización del portal |
| **Dashboard** | Marketing > Affiliate Dashboard | Resumen analítico con clics, pedidos y totales de comisiones |

El portal orientado al afiliado está disponible automáticamente en `/affiliate/` en la URL pública de su tienda.

## Casos de uso comunes

A continuación se presentan cuatro formas probadas en las que los comerciantes utilizan el programa de afiliados de Spwig para hacer crecer su negocio:

### Asociaciones con influencers
Asóciese con influencers de redes sociales que tengan audiencias comprometidas en su nicho. Ofrezca tasas de comisión más altas (15–20%) para atraer a influencers de calidad que puedan generar tráfico significativo. Utilice enlaces de seguimiento para medir el ROI de cada asociación.

### Embajadores de marca
Construya una red de clientes leales que se conviertan en defensores de la marca. Ofrezca a estos clientes recurrentes cuentas de afiliados para que puedan ganar comisiones cuando refieran a amigos y familiares. Esto funciona especialmente bien para productos de nicho con comunidades apasionadas.

### Creadores de contenido
Reclute a bloggers, YouTubers y podcasters que creen guías de compra, reseñas o contenido comparativo. Los afiliados con contenido atemporal pueden generar referencias constantes mes tras mes.

### Redes de referidos
Permita que los clientes existentes se unan a su programa y ganen comisiones compartiendo productos que les encantan. Esto crea un ciclo viral donde los clientes satisfechos se convierten en promotores, trayendo nuevos clientes que también pueden convertirse en afiliados.

## Consejos

- **Comience con un programa** — Cree un programa general de socios con una tasa de comisión del 10% y una duración de cookie de 30 días.

Puede agregar programas especializados más adelante una vez que comprenda qué socios rinden mejor.
- **Establezca expectativas claras** — Documente su proceso de aprobación, plazos de comisiones y calendario de pagos en el portal de afiliados.

La transparencia genera confianza y reduce las solicitudes de soporte.
- **Monitoree el fraude** — Revise cuidadosamente las comisiones en busca de señales de alerta, como referidos propios (afiliados que compran desde sus propios enlaces), tasas de devolución inusualmente altas o patrones de clics sospechosos.

Rechace las comisiones fraudulentas de inmediato.
- **Comuníquese regularmente** — Envíe actualizaciones mensuales a sus afiliados con noticias del programa, destacados del calendario promocional y reconocimiento a los mejores desempeños.


La comunicación activa mantiene a los afiliados comprometidos y promoviendo.
- **Optimizar para móviles** — La mayoría de los afiliados comparten enlaces en redes sociales, donde la mayor parte de los clics provienen de dispositivos móviles.

Pruebe su proceso de pago en teléfonos para garantizar una experiencia fluida para los clientes referidos.
- **Proporcionar recursos creativos** — Facilite a los afiliados la promoción de sus productos proporcionando imágenes de banners, fotos de productos y textos preescritos que puedan utilizar en su contenido.