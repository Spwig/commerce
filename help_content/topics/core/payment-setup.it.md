---
title: Configurazione dei pagamenti
---

I provider di pagamento collegano il tuo negozio ai gateway di pagamento, consentendoti di accettare carte di credito, portafogli digitali e altri metodi di pagamento al momento del checkout. Spwig supporta più provider simultaneamente, offrendo ai tuoi clienti opzioni di pagamento flessibili.

![Provider di pagamento](/static/core/admin/img/help/payment-setup/payment-dashboard.webp)

## Provider disponibili

| Provider | Descrizione |
|----------|-------------|
| **Stripe** | Carte di credito, Apple Pay, Google Pay e oltre 135 valute |
| **PayPal** | Saldo PayPal, carte di credito/debito e opzioni Pay Later |
| **Airwallex** | Pagamenti multi-valuta ottimizzati per il commercio transfrontaliero |
| **Square** | Pagamenti in presenza e online con supporto POS integrato |
| **Revolut** | Pagamenti europei rapidi con tassi di cambio competitivi |

## Collegamento di un provider

Vai a **Impostazioni > Provider di pagamento** e fai clic su **Collega provider** per avviare la procedura guidata di configurazione.

### Passaggio 1: Seleziona il provider

Scegli tra i provider di pagamento disponibili. Ogni scheda mostra le funzionalità e le regioni supportate dal provider.

### Passaggio 2: Istruzioni di configurazione

Consulta la guida di configurazione specifica del provider. Questa include:
- Come creare un account con il provider (se non ne hai già uno)
- Dove trovare le tue credenziali API nella dashboard del provider
- Eventuali prerequisiti (ad es., verifica aziendale)

### Passaggio 3: Inserisci le credenziali

Inserisci le tue credenziali API:
- **Chiave API / Chiave segreta** — Le tue credenziali di autenticazione dalla dashboard del provider
- **Modalità di checkout** — Scegli come i clienti interagiscono con il modulo di pagamento:

| Modalità | Descrizione |
|------|-------------|
| **Gestita (Hosted)** | I clienti vengono reindirizzati alla pagina di pagamento del provider (ad es., Stripe Checkout). Configurazione più semplice, la conformità PCI è gestita dal provider. |
| **Integrata** | Il modulo di pagamento è incorporato direttamente nella pagina di checkout. Esperienza fluida, ma richiede il SDK JavaScript del provider. |

- **Modalità di test** — Inizia con le chiavi di test, oppure disattiva la modalità di test e inserisci le tue chiavi live. Hai bisogno solo delle chiavi per la modalità attivata.
- **Segreto Webhook** — Facoltativo in questa fase. Puoi aggiungerlo in seguito, consulta [Webhooks](#webhooks).

### Passaggio 4: Testa la connessione

Fai clic su **Testa connessione** per verificare che le tue credenziali siano valide. La procedura guidata controlla:
- Autenticazione della chiave API
- Autorizzazioni dell'account

### Passaggio 5: Configura e salva

Finalizza le impostazioni del provider:
- **Attivo** — Abilita o disabilita il provider
- **Provider predefinito** — Imposta come metodo di pagamento principale al checkout
- **Nome visualizzato** — Il nome mostrato ai clienti durante il checkout
- **Ordine di visualizzazione** — Controlla l'ordine in cui i provider vengono visualizzati al checkout (i numeri più bassi vengono visualizzati per primi)

## Modifica delle chiavi di un account

Puoi modificare un provider collegato in qualsiasi momento, ad esempio per rinnovare una chiave, aggiungere un segreto webhook o passare dai pagamenti di test a quelli live:

1. Vai a **Impostazioni > Provider di pagamento** e apri l'account
2. Fai clic su **Riconfigura credenziali**
3. Inserisci ciò che è cambiato. Le chiavi salvate non vengono mostrate. Lascia un campo vuoto per mantenere la chiave salvata.
4. Fai clic su **Continua**, testa la connessione e salva le tue modifiche

Gli ordini, i rimborsi e i metodi di pagamento scelti restano associati all'account.

> **Nota:** Utilizza solo le chiavi dello stesso account del provider. Per passare a un account diverso, collegalo come nuovo provider e disattiva quello vecchio. Potrai comunque rimborsare gli ordini precedenti.

## Dashboard dei pagamenti

Vai a **Impostazioni > Dashboard dei pagamenti** per una panoramica della tua attività di pagamento:

### Azioni richieste

Le schede di avviso in alto evidenziano i problemi che richiedono attenzione:
- **Transazioni non riuscite** — Pagamenti che non sono stati elaborati
- **Acquisizioni in sospeso** — Pagamenti autorizzati in attesa di acquisizione
- **Errori di connessione** — Provider con problemi di connettività

### Analisi dei ricavi

- **Grafico dei ricavi** — Riepilogo visivo del volume dei pagamenti nel tempo, raggruppato per giorno, settimana o mese
- **Metriche di prestazione** — Ricavi totali, tasso di successo, valore medio della transazione e tasso di rimborso
- **Confronto tra provider** — Schede di prestazione affiancate per ogni provider connesso

### Riepilogo delle transazioni

- **Distribuzione per stato** — Numero di transazioni completate, in sospeso, fallite e rimborsate
- **Composizione dei metodi di pagamento** — Quali metodi di pagamento vengono utilizzati di più dai clienti (carta di credito, PayPal, portafogli digitali)

## Gestione dei metodi di pagamento

Ogni provider supporta diversi metodi di pagamento. È possibile abilitare o disabilitare metodi specifici per paese:

1. Accedi alla pagina di configurazione del provider
2. Scorri fino alla sezione **Metodi di pagamento**
3. Attiva o disattiva i singoli metodi
4. Utilizza i controlli a livello di paese per limitare i metodi a mercati specifici

Questo è utile quando un metodo di pagamento è popolare in una regione ma non in un'altra (ad esempio, iDEAL nei Paesi Bassi, Bancontact in Belgio).

## Webhook

Gli webhook mantengono il tuo store sincronizzato con il provider di pagamento in tempo reale. Gestiscono eventi come:
- Pagamento completato o fallito
- Rimborso elaborato
- Apertura di contestazioni e chargeback
- Rinnovi degli abbonamenti

### Configurazione dell'webhook

Configuri l'webhook nel dashboard del provider:

1. Copia l'**URL dell'webhook** mostrato dall'ultimo passaggio della procedura guidata di configurazione
2. Crea un webhook nel dashboard del provider e incolla l'URL
3. Se il provider ti fornisce un segreto di firma, copialo
4. Apri l'account sotto **Impostazioni > Provider di pagamento**, fai clic su **Riconfigura credenziali** e inseriscilo come **segreto webhook**

La modalità di test e i pagamenti live richiedono ciascuno il proprio webhook.

### Monitoraggio degli webhook

Ogni webhook in ingresso viene registrato con:
- **Tipo di evento** (ad esempio, payment_intent.succeeded)
- **Timestamp** e stato di elaborazione
- **Payload** per il debug

Se un webhook non viene elaborato correttamente, viene registrato come errore in modo da poterlo indagare.

## Utilizzo di più provider

È possibile collegare più provider di pagamento simultaneamente:

- **Provider predefinito** — Il provider selezionato in modo predefinito al momento del checkout. Segna un provider come predefinito nella sua configurazione.
- **Ordine di ordinamento** — Controlla l'ordine di visualizzazione al checkout. I clienti vedono tutti i provider attivi e possono scegliere quello preferito.
- **Failover** — Se un provider subisce un'interruzione, i clienti possono comunque pagare utilizzando un provider alternativo.

## Suggerimenti

- Inizia con **Stripe** o **PayPal** — coprono la gamma più ampia di metodi di pagamento e regioni.
- Usa la **sandbox/modalità di test** per elaborare transazioni di test prima di andare in produzione. Ogni provider ha numeri di carta di test nella sua documentazione.
- Abilita **più provider** in modo che i clienti abbiano un'opzione di pagamento di riserva in caso di problemi con un provider.
- Imposta un **basso ordine di ordinamento** per il provider preferito in modo che venga visualizzato per primo al checkout.
- Monitora il dashboard dei pagamenti settimanalmente per individuare tempestivamente transazioni fallite e problemi di connessione.
- Mantieni le credenziali API sicure — sono memorizzate in modo crittografato nel database ma non devono mai essere condivise.