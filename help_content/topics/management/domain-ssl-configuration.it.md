---
title: Configurazione di dominio e SSL
---

Questa guida spiega come collegare un dominio personalizzato al tuo negozio Spwig e configurare i certificati SSL per un accesso HTTPS sicuro. È possibile configurare un dominio durante l'installazione o aggiungerne uno in seguito.

> **Chi può modificare questo:** Dominio e SSL controlla l'indirizzo web del tuo negozio e il relativo certificato di sicurezza, quindi solo gli account superuser (proprietari del negozio) possono gestirlo. Nessun ruolo del personale concede l'accesso e i membri del personale non vedono la scheda **Dominio e SSL** nelle Impostazioni del sito.

## Aggiunta di un dominio dopo l'installazione

Se hai installato Spwig senza un dominio (utilizzando l'indirizzo IP del server), puoi aggiungerne uno in qualsiasi momento.

### Passaggio 1: Configurazione DNS

Con il tuo registrar di dominio o provider DNS:

1. Crea un **record A** che punti il tuo dominio (o sottodominio) all'indirizzo IP del tuo server
2. Se stai utilizzando un sottodominio come `shop.example.com`, crea il record A per `shop`
3. Attendi la propagazione DNS — questo richiede tipicamente da 5 a 60 minuti

Verifica che il record DNS funzioni:

```bash
dig +short shop.example.com
```

Questo dovrebbe restituire l'indirizzo IP del tuo server.

### Passaggio 2: Esecuzione dello script di configurazione del dominio

Accedi via SSH al tuo server e naviga nella directory di installazione di Spwig:

```bash
./configure-domain.sh
```

Lo script eseguirà le seguenti operazioni:

1. Chiederà il nome del tuo dominio
2. Verificherà che i DNS puntino al tuo server
3. Aggiornerà la configurazione del negozio
4. Otterrà un certificato SSL gratuito da Let's Encrypt
5. Configurerà il server web per utilizzare HTTPS
6. Riavvierà i servizi pertinenti

Il tuo negozio è ora accessibile all'indirizzo `https://yourdomain.com`.

### Passaggio 3: Aggiornamento delle impostazioni del negozio

Dopo aver aggiunto un dominio, accedi al pannello di amministrazione e vai su **Impostazioni negozio**. Verifica che l'**URL del negozio** corrisponda al tuo nuovo dominio. Questo garantisce che e-mail, fatture e link utilizzino l'indirizzo corretto.

## Certificati SSL

### SSL automatico (Let's Encrypt)

In **modalità standalone**, l'installatore ottiene automaticamente un certificato SSL gratuito da Let's Encrypt. Questi certificati:

- Sono fidati da tutti i principali browser
- Sono validi per 90 giorni
- Si rinnovano automaticamente — una verifica di rinnovo viene eseguita quotidianamente e i certificati vengono rinnovati quando ne restano meno di 30 giorni
- Coprono il tuo dominio esatto (es. `shop.example.com`)

Non è necessario gestire il rinnovo manualmente.

### Certificati autofirmati

In alcune situazioni, Spwig utilizza un certificato autofirmato al posto di uno standard:

- Installazioni in **modalità locale** (sviluppo/test)
- Quando Let's Encrypt non può raggiungere il tuo server (firewall che blocca la porta 80, DNS non ancora propagati)
- Quando non è configurato alcun dominio (accesso solo tramite IP)

I certificati autofirmati crittografano il traffico ma non sono fidati dai browser — i visitatori vedranno un avviso di sicurezza. Questo è accettabile per i test ma non dovrebbe essere utilizzato in produzione.

### SSL in modalità sidecar

In **modalità sidecar**, il tuo server web esistente (Apache, Nginx, Caddy, ecc.) gestisce la terminazione SSL. Spwig viene eseguito su una porta HTTP dietro il tuo proxy. Configura SSL sul tuo server web principale come faresti normalmente.

L'installatore genera un blocco di configurazione del proxy che puoi aggiungere al tuo server web. Per Nginx, è simile a:

```nginx
location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Modifica del tuo dominio

Per passare a un dominio diverso:

1. Configura i DNS per il nuovo dominio (record A che punta al tuo server)
2. Esegui di nuovo `./configure-domain.sh` con il nuovo dominio
3. Lo script aggiorna tutta la configurazione, ottiene un nuovo certificato e riavvia i servizi
4. Aggiorna le **Impostazioni negozio** nel pannello di amministrazione con il nuovo URL

Il tuo vecchio dominio smetterà di funzionare una volta aggiornata la configurazione.

## Risoluzione dei problemi

### "Errore di validazione DNS"

Lo script configure-domain verifica che il tuo dominio punti al tuo server prima di richiedere un certificato. Se questa verifica fallisce:

- Verifica che il record A sia corretto con `dig +short yourdomain.com`
- Aspetta alcuni minuti in più per la propagazione DNS
- Controlla che stai configurando esattamente il dominio o il sottodominio (non un carattere jolly)

### "Limite di richieste di Let's Encrypt raggiunto"

Let's Encrypt limita le richieste di certificato a 5 per dominio a settimana. Se hai raggiunto questo limite:

- Aspetta 7 giorni prima di provare nuovamente
- Usa un sottodominio diverso nel frattempo
- Il negozio rimane accessibile tramite HTTP o con un certificato autofirmato mentre aspetti

### "La porta 80 non è raggiungibile"

Let's Encrypt deve connettersi al tuo server sulla porta 80 per verificare la proprietà del dominio. Assicurati:

- Che il tuo firewall consenta l'accesso in entrata TCP sulla porta 80
- Nessun'altra applicazione blocchi la porta 80
- Che il gruppo di sicurezza o il firewall della rete del tuo provider cloud consenta la porta 80

### Fallimenti del rinnovo del certificato

Se il rinnovo automatico fallisce, il certificato scadrà dopo 90 giorni. Per rinnovarlo manualmente:

```bash
docker exec spwig_nginx certbot renew
docker exec spwig_nginx nginx -s reload
```

Controlla il file di log del rinnovo per i dettagli. Il motivo più comune è che la porta 80 venga bloccata da un cambiamento del firewall dopo l'installazione iniziale.