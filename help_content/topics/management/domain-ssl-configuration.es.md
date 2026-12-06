---
title: Configuración de dominio y SSL
---

Esta guía explica cómo conectar un dominio personalizado a su tienda Spwig y configurar certificados SSL para un acceso seguro mediante HTTPS. Puede configurar un dominio durante la instalación o agregar uno más adelante.

> **Quién puede cambiar esto:** Dominio y SSL controla la dirección web de su tienda y su certificado de seguridad, por lo que solo las cuentas de superusuario (propietario de la tienda) pueden administrarlo. Ningún rol de personal otorga acceso, y los miembros del personal no ven la pestaña **Dominio y SSL** en la Configuración del sitio.

## Agregar un dominio después de la instalación

Si instaló Spwig sin un dominio (usando la dirección IP del servidor), puede agregar uno en cualquier momento.

### Paso 1: Configurar DNS

Con su registrador de dominios o proveedor de DNS:

1. Cree un **registro A** que apunte su dominio (o subdominio) a la dirección IP de su servidor
2. Si usa un subdominio como `shop.example.com`, cree el registro A para `shop`
3. Espere la propagación de DNS; esto suele tardar entre 5 y 60 minutos

Verifique que el registro DNS funcione:

```bash
dig +short shop.example.com
```

Esto debería devolver la dirección IP de su servidor.

### Paso 2: Ejecutar el script de configuración de dominio

Conéctese a su servidor mediante SSH y navegue al directorio de instalación de Spwig:

```bash
./configure-domain.sh
```

El script hará lo siguiente:

1. Le pedirá el nombre de su dominio
2. Verificará que DNS apunte a su servidor
3. Actualizará la configuración de la tienda
4. Obtendrá un certificado SSL gratuito de Let's Encrypt
5. Configurará el servidor web para usar HTTPS
6. Reiniciará los servicios relevantes

Su tienda ahora es accesible en `https://yourdomain.com`.

### Paso 3: Actualizar la configuración de la tienda

Después de agregar un dominio, inicie sesión en su panel de administración y vaya a **Configuración de la tienda**. Verifique que la **URL de la tienda** coincida con su nuevo dominio. Esto asegura que los correos electrónicos, facturas y enlaces usen la dirección correcta.

## Certificados SSL

### SSL automático (Let's Encrypt)

En **modo independiente**, el instalador obtiene automáticamente un certificado SSL gratuito de Let's Encrypt. Estos certificados:

- Son confiables para todos los navegadores principales
- Son válidos por 90 días
- Se renuevan automáticamente: se ejecuta una verificación de renovación a diario y los certificados se renuevan cuando les quedan menos de 30 días
- Cubren su dominio exacto (p. ej., `shop.example.com`)

No necesita gestionar la renovación manualmente.

### Certificados autofirmados

En algunas situaciones, Spwig usa un certificado autofirmado en su lugar:

- Instalaciones en **modo local** (desarrollo/pruebas)
- Cuando Let's Encrypt no puede alcanzar su servidor (el firewall bloquea el puerto 80, DNS aún no propagado)
- Cuando no se ha configurado un dominio (acceso solo por IP)

Los certificados autofirmados cifran el tráfico pero no son confiables para los navegadores; los visitantes verán una advertencia de seguridad. Esto es aceptable para pruebas, pero no debe usarse en producción.

### SSL en modo sidecar

En **modo sidecar**, su servidor web existente (Apache, Nginx, Caddy, etc.) maneja la terminación SSL. Spwig se ejecuta en un puerto HTTP detrás de su proxy. Configure SSL en su servidor web principal como lo haría normalmente.

El instalador genera un bloque de configuración de proxy que puede agregar a su servidor web. Para Nginx, se ve similar a:

```nginx
location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Cambiar su dominio

Para cambiar a un dominio diferente:

1. Configure DNS para el nuevo dominio (registro A que apunte a su servidor)
2. Ejecute `./configure-domain.sh` nuevamente con el nuevo dominio
3. El script actualiza toda la configuración, obtiene un nuevo certificado y reinicia los servicios
4. Actualice la **Configuración de la tienda** en el panel de administración con la nueva URL

Su dominio anterior dejará de funcionar una vez que se actualice la configuración.

## Solución de problemas

### "Error de validación de DNS"

El script configure-domain verifica que su dominio apunte a su servidor antes de solicitar un certificado. Si esta verificación falla:

- Verifique que la entrada A sea correcta con `dig +short yourdomain.com`
- Espere unos minutos adicionales para la propagación del DNS
- Asegúrese de que esté configurando el dominio o subdominio exacto (no un comodín)

### "Límite de solicitud de Let's Encrypt alcanzado"

Let's Encrypt limita las solicitudes de certificado a 5 por dominio por semana. Si alcanza este límite:

- Espere 7 días antes de intentarlo nuevamente
- Use un subdominio diferente durante el tiempo que reste
- La tienda permanecerá accesible mediante HTTP o con un certificado autofirmado mientras espera

### "El puerto 80 no es accesible"

Let's Encrypt debe conectarse al servidor en el puerto 80 para verificar la propiedad del dominio. Asegúrese de:

- Que el firewall permita el tráfico entrante TCP en el puerto 80
- Que ninguna otra aplicación esté bloqueando el puerto 80
- Que el grupo de seguridad o el firewall de la red de su proveedor de nube permita el puerto 80

### Fallos en la renovación del certificado

Si la renovación automática falla, el certificado expirará después de 90 días. Para renovarlo manualmente:

```bash
docker exec spwig_nginx certbot renew
docker exec spwig_nginx nginx -s reload
```

Verifique el registro de renovación para obtener más detalles si este proceso falla. La causa más común es que el puerto 80 esté bloqueado por un cambio en el firewall después de la instalación inicial.