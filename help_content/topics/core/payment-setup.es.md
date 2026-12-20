---
title: Configuración de Pago
---

Los proveedores de pago conectan tu tienda a pasarelas de pago para que puedas aceptar tarjetas de crédito, billeteras digitales y otros métodos de pago en el proceso de compra. Spwig admite múltiples proveedores simultáneamente, brindando a tus clientes opciones de pago flexibles.

![Proveedores de pago](/static/core/admin/img/help/payment-setup/payment-dashboard.webp)

## Proveedores Disponibles

| Proveedor | Descripción |
|----------|-------------|
| **Stripe** | Tarjetas de crédito, Apple Pay, Google Pay y 135+ monedas |
| **PayPal** | Saldo de PayPal, tarjetas de crédito/debito, opciones de Pague más tarde |
| **Airwallex** | Pagos en múltiples monedas optimizados para comercio transfronterizo |
| **Square** | Pagos presenciales y en línea con soporte integrado de PUN |
| **Revolut** | Pagos rápidos europeos con tasas de cambio competitivas |

## Conectar un Proveedor

Navega a **Configuración > Proveedores de Pago** y haz clic en **Conectar Proveedor** para iniciar el asistente de configuración.

### Paso 1: Seleccionar Proveedor

Elige entre los proveedores de pago disponibles. Cada tarjeta muestra las características y regiones soportadas por el proveedor.

### Paso 2: Instrucciones de Configuración

Revisa la guía de configuración específica del proveedor. Esto incluye:
- Cómo crear una cuenta con el proveedor (si no tienes una)
- Dónde encontrar tus credenciales de API en el panel de control del proveedor
- Cualquier requisito previo (por ejemplo, verificación de negocio)

### Paso 3: Ingresar Credenciales

Ingresa tus credenciales de API:
- **Clave de API / Clave Secreta** — Tus credenciales de autenticación del panel de control del proveedor
- **Modo de Pago** — Elige cómo interactúan los clientes con el formulario de pago:

| Modo | Descripción |
|------|-------------|
| **Hospedado** | Los clientes son redirigidos a la página de pago del proveedor (por ejemplo, Stripe Checkout). Configuración más sencilla, la cumplimiento PCI es manejado por el proveedor. |
| **Integrado** | El formulario de pago se integra directamente en tu página de compra. Experiencia fluida, pero requiere el SDK de JavaScript del proveedor. |

- **Modo de Prueba** — Comienza con claves de prueba, o apaga el modo de prueba y ingresa tus claves en vivo. Solo necesitas las claves para el modo que esté activo.
- **Secreto de Webhook** — Opcional aquí. Puedes agregarlo más tarde, ve [Webhooks](#webhooks).

### Paso 4: Probar la Conexión

Haz clic en **Probar Conexión** para verificar que tus credenciales sean válidas. El asistente verifica:
- Autenticación de la clave de API
- Permisos de cuenta

### Paso 5: Configurar y Guardar

Finaliza la configuración del proveedor:
- **Activo** — Habilitar o deshabilitar el proveedor
- **Proveedor Predeterminado** — Establecer como método de pago principal en el proceso de compra
- **Nombre para Mostrar** — El nombre que se muestra a los clientes durante el proceso de compra
- **Orden de Prioridad** — Controla el orden en que los proveedores aparecen en el proceso de compra (números más bajos aparecen primero)

## Cambiar las Claves de una Cuenta

Puedes cambiar un proveedor conectado en cualquier momento, por ejemplo, para renovar una clave, agregar un secreto de webhook o cambiar de pagos de prueba a en vivo:

1. Navega a **Configuración > Proveedores de Pago** y abre la cuenta
2. Haz clic en **Reconfigurar Credenciales"
3. Ingresa lo que ha cambiado. Las claves guardadas no se muestran. Deja en blanco un campo para mantener la clave guardada.
4. Haz clic en **Continuar**, prueba la conexión y guarda tus cambios

Los pedidos, reembolsos y los métodos de pago que hayas elegido permanecen con la cuenta.

> **Nota:** Solo uses claves de la misma cuenta del proveedor. Para moverte a otra, conéctala como un nuevo proveedor y apaga el antiguo. Puedes seguir reembolsando pedidos antiguos.

## Panel de Control de Pago

Navega a **Configuración > Panel de Control de Pago** para obtener una vista general de tu actividad de pago:

### Acciones Necesarias

Tarjetas de alerta en la parte superior destacan problemas que requieren atención:
- **Transacciones Fallidas** — Pagos que no pudieron procesarse
- **Capturas Pendientes** — Pagos autorizados que esperan captura
- **Errores de Conexión** — Proveedores con problemas de conectividad

### Análisis de Ingresos

- **Gráfico de ingresos** — Desglose visual del volumen de pagos con el tiempo, agrupado por día, semana o mes
- **Métricas de rendimiento** — Ingreso total, tasa de éxito, valor promedio de transacción y tasa de reembolso
- **Comparación de proveedores** — Tarjetas de rendimiento lado a lado para cada proveedor conectado

### Desglose de transacciones

- **Distribución de estado** — Cantidad de transacciones completadas, pendientes, fallidas y reembolsadas
- **Mezcla de métodos de pago** — Qué métodos de pago utilizan con más frecuencia los clientes (tarjeta de crédito, PayPal, billeteras digitales)

## Administrar métodos de pago

Cada proveedor admite diferentes métodos de pago. Puede habilitar o deshabilitar métodos específicos por país:

1. Navegue hasta la página de configuración de un proveedor
2. Desplácese hasta la sección **Métodos de pago**
3. Active o desactive métodos individuales
4. Use controles a nivel de país para restringir los métodos a mercados específicos

Esto es útil cuando un método de pago es popular en una región pero no en otra (por ejemplo, iDEAL en los Países Bajos, Bancontact en Bélgica).

## Webhooks

Los webhooks mantienen su tienda sincronizada con el proveedor de pagos en tiempo real. Manejan eventos como:
- Pago completado o fallido
- Reembolsos procesados
- Disputas y cargos de devolución abiertos
- Renovaciones de suscripción

### Configuración del webhook

Usted configura el webhook en el panel de su proveedor:

1. Copie la **URL del webhook** que muestra la última etapa del asistente de configuración
2. Cree un webhook en el panel de su proveedor y pegue la URL
3. Si el proveedor le otorga un secreto de firma, cópielo
4. Abra la cuenta bajo **Configuración > Proveedores de pago**, haga clic en **Reconfigurar credenciales** e ingréselo como **secreto del webhook**

El modo de prueba y los pagos en vivo necesitan su propio webhook.

### Monitoreo de webhooks

Cada webhook entrante se registra con:
- **Tipo de evento** (por ejemplo, payment_intent.succeeded)
- **Fecha y hora** y estado de procesamiento
- **Carga útil** para depuración

Si un webhook no se puede procesar, se registra como un error para que pueda investigarlo.

## Uso de múltiples proveedores

Puede conectar múltiples proveedores de pago simultáneamente:

- **Proveedor predeterminado** — El proveedor seleccionado por defecto en el momento del pago. Marque un proveedor como predeterminado en su configuración.
- **Orden de clasificación** — Controla el orden de visualización en el momento del pago. Los clientes ven todos los proveedores activos y pueden elegir su preferido.
- **Cambio de proveedor** — Si un proveedor sufre caídas, los clientes aún pueden pagar usando un proveedor alternativo.

## Consejos

- Comience con **Stripe** o **PayPal** — cubren la gama más amplia de métodos de pago y regiones.
- Use **modo de prueba/test** para procesar transacciones de prueba antes de ir a producción. Cada proveedor tiene números de tarjetas de prueba en su documentación.
- Habilite **múltiples proveedores** para que los clientes tengan una opción de pago de respaldo si un proveedor tiene problemas.
- Establezca un **orden baja** para su proveedor preferido para que aparezca primero en el momento del pago.
- Monitoree el dashboard de pagos semanalmente para detectar transacciones fallidas y problemas de conexión temprano.
- Mantenga seguras sus credenciales de API — se almacenan encriptadas en la base de datos, pero nunca deben compartirse.