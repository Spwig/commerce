---
title: Copias de seguridad de la base de datos
---

Las copias de seguridad periódicas protegen los datos de su tienda: pedidos, clientes, productos y configuración, frente a fallos de hardware, eliminaciones accidentales y otros eventos inesperados. El sistema de copias de seguridad de Spwig le permite crear copias de seguridad a petición, configurar horarios automáticos, descargar copias de seguridad localmente, restaurar desde cualquier copia de seguridad guardada y copiar copias de seguridad a destinos de almacenamiento remoto como Amazon S3 o Google Drive.

Navegue hasta **Gestión > Métricas del sistema** y use los enlaces de la barra de herramientas para acceder a las herramientas de copia de seguridad.

![Panel de sistema con herramientas de copia de seguridad](/static/core/admin/img/help/database-backups/system-dashboard.webp)

## Crear una copia de seguridad manual

Ejecute una copia de seguridad en cualquier momento antes de realizar cambios importantes, como una importación de productos, una actualización de tema o una actualización de la plataforma.

1. Navegue hasta **Gestión > Métricas del sistema**
2. Haga clic en **Crear copia de seguridad completa** desde la barra de herramientas
3. Ingrese un **Nombre** descriptivo para la copia de seguridad (por ejemplo, `antes-de-la-importación-de-julio`)
4. Elija un **Tipo de copia de seguridad**:
   - **Sistema completo** — la base de datos, todos los archivos multimedia y los archivos de productos descargables (recomendado). Si está encriptada, también los ajustes y las claves del servidor
   - **Solo base de datos** — datos de la tienda solo, sin imágenes y archivos subidos. úselo si su tienda almacena sus archivos multimedia en S3: otras copias de seguridad no incluyen esos archivos
5. Opcionalmente, active **Encriptar copia de seguridad** (consulte [Encriptar copias de seguridad](#encriptar-copias-de-seguridad))
6. Haga clic en **Iniciar copia de seguridad**

Spwig crea la copia de seguridad en segundo plano. Un indicador de progreso muestra la etapa actual. Cuando termine, la copia de seguridad aparece en la página **Restaurar** con su tamaño de archivo. Si no hay suficiente espacio en disco libre, la copia de seguridad se detiene antes de comenzar y le indica cuánto necesita.

## Descargar una copia de seguridad

Puede descargar cualquier copia de seguridad completada para mantener una copia local en su computadora.

1. Navegue hasta **Gestión > Métricas del sistema**
2. Haga clic en **Restaurar** desde la barra de herramientas
3. Haga clic en el botón de descarga junto a la copia de seguridad

El archivo de copia de seguridad se descarga como un archivo comprimido. Guárdelo en un lugar seguro: en un dispositivo separado o en almacenamiento en la nube, para tener una copia independiente de su servidor. Contiene los datos de sus clientes, así que manténgalo privado.

## Programar copias de seguridad automáticas

Las copias de seguridad automáticas se ejecutan en segundo plano sin ninguna acción por su parte, por lo que sus datos están protegidos incluso si olvida crear copias de seguridad manuales.

1. Navegue hasta **Gestión > Métricas del sistema**
2. Haga clic en **Programar copia de seguridad**
3. Marque **Habilitar copias de seguridad automáticas**
4. Establezca la **Frecuencia**:
   - **Diario** — se ejecuta una vez al día a la hora que especifique
   - **Semanal** — se ejecuta una vez por semana el día que elija
   - **Mensual** — se ejecuta el día específico del mes
5. Establezca la **Hora** en la que debe ejecutarse la copia de seguridad (hora del servidor, normalmente UTC - 03:00 AM es un buen momento de baja carga de tráfico)
6. Elija el **Tipo de copia de seguridad** (Sistema completo o Solo base de datos)
7. Establezca los **Días de retención** — las copias de seguridad más antiguas de este número de días se eliminan automáticamente (por defecto: 30 días). La copia de seguridad más reciente exitosa siempre se mantiene. Una copia de seguridad completa es tan grande como sus archivos multimedia, por lo que 30 de ellas pueden llenar un servidor pequeño
8. Opcionalmente, marque **Encriptar copia de seguridad** para encriptar el archivo de copia de seguridad en reposo
9. Si tiene destinos de almacenamiento remoto configurados, selecciónelos bajo **Destinos remotos** para cargar automáticamente las copias de seguridad programadas
10. Haga clic en **Guardar programa**

La marca **Próxima ejecución** se actualiza inmediatamente y muestra cuándo ocurrirá la próxima copia de seguridad automática.

## Encriptar copias de seguridad

Una copia de seguridad encriptada solo se puede abrir con su frase de contraseña de copia de seguridad. Recomendamos que lo haga, y más aún si descarga copias de seguridad o las envía a almacenamiento remoto. Solo las copias de seguridad encriptadas contienen los ajustes y claves del servidor, que un nuevo servidor necesita para leer sus contraseñas de pago y correo electrónico guardadas.

1.

Añada una línea al archivo `.env` en su servidor: `BACKUP_PASSPHRASE=` seguido de una frase de contraseña larga
2.

Aplicar el cambio.

En la carpeta que tiene el archivo `.env`, normalmente `/opt/spwig`, ejecute `docker compose up -d && docker compose restart nginx`.

Preserve all markdown formatting, image paths, code blocks, and technical terms.

Solo reiniciar la tienda no es suficiente, porque no vuelve a leer el archivo ".env".

La tienda está inactiva durante un minuto o dos
3. **Mantén una copia de la frase de contraseña en algún lugar distinto del servidor.** Sin ella, nadie puede abrir tus copias de seguridad cifradas, incluido el soporte de Spwig

Puedes abrir una copia de seguridad cifrada sin Spwig: `gpg --decrypt backup.tar.gz.gpg > backup.tar.gz`

## Restaurar desde una copia de seguridad

Restaurar reemplaza los datos actuales de la tienda con el contenido de una copia de seguridad. Úsalo para recuperarte de la pérdida de datos o para deshacer cambios no deseados.

> **Importante:** La restauración reemplazará todos los datos actuales con los de la copia de seguridad. Tu tienda se colocará en modo de mantenimiento durante la restauración. Informa a tu equipo antes de ejecutar una restauración.

1. Navega a **Gestión > Métricas del sistema**
2. Haz clic en **Restaurar** desde la barra de herramientas
3. La lista de restauración muestra todas las copias de seguridad disponibles con sus fechas y tamaños
4. Haz clic en **Restaurar** junto a la copia de seguridad que desees usar
5. Elige si omitir la base de datos o los archivos multimedia
6. Escribe `RESTORE`, luego haz clic en **Iniciar restauración**

Spwig cierra la tienda, incluyendo su API y trabajos en segundo plano, para que no entren nuevos pedidos o pagos. Hace una copia de seguridad de la tienda actual, para que puedas deshacer la restauración. Luego carga tu copia de seguridad en una segunda base de datos y solo la cambia cuando esta haya funcionado. Si algo falla antes del cambio, los datos de la tienda permanecerán sin cambios, y la tienda se reanudará.

Cosas importantes de saber:

- Los pedidos realizados después de la creación de la copia de seguridad no están en la tienda restaurada. Están en la copia de seguridad de seguridad
- Los pagos realizados desde la copia de seguridad no están en la tienda restaurada tampoco, y tu proveedor de pagos no los informará de nuevo. Compara los pagos en el panel de control de tu proveedor con tus pedidos, comenzando desde la fecha de la copia de seguridad
- Las imágenes añadidas después de la copia de seguridad se conservan
- Todos deben volver a iniciar sesión
- **Los trabajos automáticos permanecen detenidos** hasta que los reanudes: pagos de suscripción, pagos, campañas programadas, recorridos de clientes, correos electrónicos de tarjetas de regalo y recordatorios. La tienda restaurada no sabe lo que hizo después de la creación de la copia de seguridad, y lo haría de nuevo. Cada página de administración muestra una notificación con un enlace que te dice qué comprobar primero. Las suscripciones permanecen como están hoy, no como estaban en la copia de seguridad: una que haya sido pagada, pausada o cancelada desde entonces no se cobrará de nuevo. La notificación enumera aquellas que hayan sido canceladas o pausadas, para que puedas reactivar cualquier que hayas detenido por error. Si un cliente haya cambiado su tarjeta o complementos después de la copia de seguridad, revisa su suscripción antes de reanudar los trabajos automáticos
- Algunos correos electrónicos pueden salir por segunda vez: los que estaban esperando para ser enviados cuando se hizo la copia de seguridad, y mensajes de reposición de stock
- Los ajustes del servidor en la copia de seguridad no se aplican. Están allí para configurar un nuevo servidor
- La base de datos reemplazada permanece en el servidor durante hasta 7 días, en caso de que falte algo. El soporte de Spwig puede ayudarte a revisarla
- La página de Restauración muestra cómo terminó la última restauración. Si dice que reinicies la tienda, ejecuta `docker compose restart` en la carpeta de la tienda

### Restaurar en un nuevo servidor

1. Instala la misma versión de Spwig, o una más reciente
2. Si la copia de seguridad está cifrada, ábrela y encuentra `config/keys.env`. Usa sus líneas para reemplazar las mismas en el nuevo servidor's `.env`, luego ejecuta `docker compose up -d && docker compose restart nginx`. Sin ellas, los contraseñas guardados de pagos y correos electrónicos no podrán leerse
3. Copia el archivo de copia de seguridad en el contenedor `celery`, por ejemplo `docker cp backup.tar.gz spwig_celery:/tmp/`
4. Ejecuta `docker exec -it spwig_celery python manage.py restore_backup /tmp/backup.tar.gz`. Las suscripciones que hayan sido eliminadas después de la creación de la copia de seguridad se activarán de nuevo: cancelarlas antes de reanudar los trabajos automáticos
5. Reinicia la tienda con `docker compose restart`
6. Compara los pagos, reembolsos y pagos desde la copia de seguridad con tu proveedor de pagos, luego reanuda los trabajos automáticos en el panel de administración
7. Activa tu licencia de nuevo, e instala de nuevo tus complementos de pago, envío y tema desde el mercado

Solo restaure un archivo de copia de seguridad del que esté seguro.

Un archivo creado por otra persona podría cambiar cualquier cosa en su tienda.

## Configuración de almacenamiento remoto

El almacenamiento remoto copia automáticamente sus copias de seguridad en un destino externo: Amazon S3, Google Drive, Dropbox o un servidor SFTP. Esto lo protege contra fallos a nivel de servidor.

1. Navegue hasta **Gestión > Métricas del sistema**
2. Haga clic en **Almacenamiento remoto**
3. Haga clic en **Añadir destino**
4. El asistente de configuración le guía a través de tres pasos:
   - **Paso 1**: Elija su tipo de almacenamiento (S3, Google Drive, Dropbox o SFTP)
   - **Paso 2**: Ingrese las credenciales para su proveedor elegido (consulte los detalles a continuación)
   - **Paso 3**: Nombre del destino y prueba de conexión
5. Después de que la prueba de conexión sea exitosa, haga clic en **Guardar**

### Amazon S3 (y servicios compatibles con S3)

Necesitarás:
- **ID de clave de acceso** y **Clave de acceso secreta** de tu usuario de IAM de AWS
- **Nombre del cubo** - el cubo de S3 al que subirás las copias de seguridad
- **Región** - la región de AWS donde se encuentra el cubo (por ejemplo, `us-east-1`)
- Opcionalmente, un **Prefijo** (ruta de carpeta dentro del cubo, por ejemplo, `spwig-backups/`)

Servicios compatibles con S3 (Backblaze B2, Wasabi, MinIO, etc.) funcionan de la misma manera: ingrese la URL del punto final personalizado cuando se le pida.

### Google Drive

Haga clic en **Conéctese con Google** en el paso de credenciales. Spwig abre una ventana de OAuth de Google: inicie sesión y otorgue permiso para cargar archivos. No se necesitan credenciales para copiar manualmente.

### Dropbox

Haga clic en **Conéctese con Dropbox** en el paso de credenciales. Inicie sesión en Dropbox y apruebe el acceso. Las copias de seguridad se cargan en una carpeta `Apps/Spwig` en su Dropbox.

### SFTP

Necesitarás:
- **Nombre de host** de tu servidor SFTP
- **Puerto** (predeterminado: 22)
- **Nombre de usuario** y **Contraseña** (o clave privada SSH)
- **Ruta remota** - el directorio en el servidor al que subirás las copias de seguridad

### Establecer un destino como predeterminado

En la página **Almacenamiento remoto**, haga clic en el interruptor junto a cualquier destino para hacerlo **predeterminado**. El destino predeterminado recibe automáticamente cada copia de seguridad: manual y programada, sin necesidad de seleccionarlo cada vez.

## Consejos

- Realice una copia de seguridad manual antes de cada cambio importante: importaciones de productos, ediciones de temas, actualizaciones de la plataforma o campañas de descuentos
- Programa copias de seguridad diarias en un momento de baja afluencia (por ejemplo, 03:00 AM) para minimizar cualquier impacto en el rendimiento
- Configure al menos un destino de almacenamiento remoto para que las copias de seguridad sobrevivan incluso si el servidor mismo tiene un problema
- La configuración de **Días de retención** controla durante cuánto tiempo se mantienen las copias de seguridad locales: 30 días es un valor predeterminado razonable para la mayoría de las tiendas, pero aumente este valor si el espacio de almacenamiento lo permite
- Después de una restauración, verifique unos pocos pedidos y productos para confirmar que los datos se vean correctamente