---
title: Gestione degli account clienti
---

Gli account clienti consentono ai commercianti di tracciare le informazioni dei clienti, lo storico degli ordini e le preferenze. Per gestire gli account clienti, vai su **Clienti > Tutti i clienti** nella barra laterale di amministrazione.

![Aggiungi cliente](/static/core/admin/img/help/managing-customer-accounts/add-customer.webp)

## Differenza tra account clienti e profili clienti

Gli **account clienti** sono le credenziali di accesso (email/password) memorizzate nel modello User. I **profili clienti** memorizzano informazioni aggiuntive sul cliente, come numero di telefono, data di nascita, preferenze e dati analitici. Ogni account cliente ha un profilo corrispondente che memorizza questi dati estesi.

Quando gestisci i clienti nell'area di amministrazione, stai lavorando con i profili clienti che si collegano agli account User in background.

## Visualizzazione di tutti i clienti

L'elenco dei clienti mostra tutti i clienti registrati con le metriche principali:

| Colonna | Descrizione |
|--------|-------------|
| **Utente** | Nome e indirizzo email del cliente |
| **Stato affiliato** | Se il cliente è anche un partner affiliato |
| **Valore cliente** | Importo totale speso dal cliente (codificato a colori) |
| **Segmento cliente** | Segmento RFM (Champion, Loyal, At Risk, ecc.) |
| **Ordini totali** | Numero di ordini completati |
| **Giorni dall'ultimo ordine** | Recenza dell'ultimo acquisto |
| **Cliente VIP** | Badge se il cliente è contrassegnato come VIP |

### Filtraggio dei clienti

Usa la barra laterale dei filtri per restringere l'elenco:

- **Tipo di account** — Ospite o Registrato
- **Stato affiliato** — È affiliato, Non affiliato, Affiliato in attesa, Attivo, Sospeso, Rifiutato
- **Layout dashboard** — Layout dashboard preferito dal cliente
- **Creato il** — Filtra per data di registrazione

### Ricerca dei clienti

Usa la barra di ricerca per trovare i clienti per:
- Nome utente
- Indirizzo email
- Nome
- Cognome
- Numero di telefono

### Azioni di massa

Seleziona uno o più clienti e usa il menu a discesa **Azione** per applicare operazioni di massa:

- **Aggiorna metriche cliente** — Ricalcola le analisi, il LTV e i punteggi RFM per i clienti selezionati
- **Esporta dati cliente** — Scarica un file CSV con dati di profilo, ordini e analisi
- **Converti in affiliato** — Crea un profilo affiliato per i clienti selezionati (in attesa di revisione)
- **Invia email di invito all'attivazione** — Invia un'email di conversione da ospite a registrato agli account ospite selezionati

## Visualizzazione dei dettagli del cliente

Fai clic sul nome di un cliente per visualizzare il suo profilo completo. La pagina dei dettagli del cliente mostra:

![Dettaglio cliente](/static/core/admin/img/help/managing-customer-accounts/customer-detail.webp)

### Sezione informazioni cliente

Dettagli di contatto di base e stato dell'account:
- **Utente** — Link all'account User sottostante
- **Telefono** — Numero di telefono del cliente
- **Data di nascita** — Per la verifica dell'età e le promozioni di compleanno

### Informazioni B2B / Azienda

Per i clienti aziendali, puoi registrare:
- **Nome azienda** — Nome dell'attività o dell'azienda
- **Partita IVA / Numero di registrazione IVA** — Numero di registrazione fiscale o IVA aziendale
- **Cliente aziendale** — Spunta questa casella per classificare l'account come B2B

Questi campi ti aiutano a gestire i clienti all'ingrosso e commerciali separatamente dai clienti al dettaglio.

### Preferenze dashboard

Come il cliente ha personalizzato la dashboard del proprio account:
- **Layout dashboard** — Vista a griglia, a elenco o compatta
- **Mostra storico ordini** — Se lo storico degli ordini viene visualizzato nella dashboard
- **Mostra lista desideri** — Se la lista desideri viene visualizzata nella dashboard
- **Mostra prodotti recenti** — Se i prodotti visualizzati di recente vengono mostrati
- **Mostra raccomandazioni** — Se le raccomandazioni di prodotti vengono mostrate

### Preferenze di comunicazione

Stato di opt-in del cliente per varie comunicazioni:
- **Iscritto alla newsletter** — Ha aderito alle newsletter generali
- **Email di marketing** — Ha aderito alle email promozionali
- **Notifiche ordini** — Ha aderito agli aggiornamenti sullo stato degli ordini

### Analisi del cliente

Riepiloghi in sola lettura del comportamento e del valore dei clienti:
- **Riepilogo Analisi Clienti** — Punteggi RFM, segmento, valore nel tempo
- **Riepilogo Comportamento di Acquisto** — Frequenza degli ordini, valore medio dell'ordine, categorie preferite
- **Riepilogo Coinvolgimento** — Ultimo accesso, tassi di apertura delle email, attività sul sito

Questi campi analitici vengono calcolati automaticamente e non possono essere modificati manualmente. Consulta [Comprendere le Analisi Clienti](customer-analytics.md) per i dettagli.

## Creazione di un account cliente

I commercianti possono creare manualmente account cliente per ordini telefonici, ritiri in negozio o per pre-registrare clienti all'ingrosso.

1. Clicca su **+ Aggiungi Profilo Cliente** in alto a destra
2. Compila i campi obbligatori e facoltativi:

| Campo | Obbligatorio | Descrizione |
|-------|----------|-------------|
| **Utente** | Sì | Seleziona un account Utente esistente o creane uno nuovo |
| **Telefono** | No | Numero di telefono del cliente |
| **Data di Nascita** | No | Per la verifica dell'età e le campagne di compleanno |
| **Nome Azienda** | No | Nome dell'azienda per i clienti B2B |
| **Partita IVA / Numero IVA** | No | Numero di identificazione fiscale aziendale |
| **Cliente Aziendale** | No | Spunta per contrassegnare come account B2B |

### Creazione di un nuovo Utente durante l'aggiunta di un profilo

Se il cliente non ha ancora un account Utente:
1. Clicca sull'icona **+** accanto al campo Utente
2. Inserisci l'**indirizzo email** del cliente (questo diventerà il suo nome utente)
3. Facoltativamente inserisci **nome** e **cognome**
4. Facoltativamente imposta una **password**
5. Spunta **Invia email di reimpostazione password** se non hai impostato una password
6. Salva l'account Utente
7. Completa i campi del Profilo Cliente
8. Clicca su **Salva**

### Email di benvenuto

Dopo la creazione di un account cliente:
- Se hai impostato una password, il cliente può accedere immediatamente con quella password
- Se non hai impostato una password, il sistema invia un'email di reimpostazione password in modo che il cliente possa impostare la propria password
- Puoi attivare manualmente un'email di benvenuto tramite il sistema email in **Marketing > Campagne Email**

## Modifica delle informazioni del cliente

Per aggiornare i dettagli del cliente:
1. Vai su **Clienti > Tutti i Clienti**
2. Clicca sul nome del cliente
3. Modifica i campi che desideri aggiornare
4. Clicca su **Salva**

### Cosa puoi modificare

**Dati di contatto:**
- Nome (tramite l'account Utente)
- Indirizzo email (tramite l'account Utente)
- Numero di telefono
- Data di nascita

**Informazioni B2B:**
- Nome azienda
- Partita IVA / Numero IVA
- Flag cliente aziendale

**Preferenze:**
- Layout della dashboard e impostazioni di visibilità

### Cosa non puoi modificare

Questi campi vengono calcolati automaticamente in base al comportamento del cliente:
- Totale speso / Valore del cliente
- Numero di ordini
- Segmento del cliente (Champion, Loyal, At Risk, ecc.)
- Punteggi RFM
- Previsioni del valore nel tempo
- Data dell'ultimo ordine
- Riepiloghi analitici

Se questi campi appaiono errati, controlla i dati degli ordini sottostanti o avvia un ricalcolo manuale in **Clienti > Analisi** → **Ricalcola Metriche**.

## Note sui clienti

Aggiungi note interne sui clienti per tracciare problemi di supporto, richieste VIP o attività di follow-up.

### Aggiunta di una nota

1. Apri il profilo di un cliente
2. Scorri fino alla sezione **Note sui Clienti** (potrebbe essere una scheda separata)
3. Clicca su **+ Aggiungi Nota**
4. Compila i dettagli della nota:

| Campo | Descrizione |
|-------|-------------|
| **Tipo di Nota** | Generale, Problema di Supporto, Reclamo, Complimento, Servizio VIP, Follow-up Richiesto, Problema di Pagamento, Problema di Spedizione |
| **Titolo** | Breve riepilogo della nota |
| **Contenuto** | Contenuto dettagliato della nota |
| **Richiede Follow-up** | Spunta se è necessaria un'azione |
| **Data Follow-up** | Data entro cui effettuare il follow-up |
| **Completato** | Spunta quando il follow-up è completato |

### Tipi di nota

| Tipo | Caso d'uso |
|------|----------|
| **Nota generale** | Qualsiasi osservazione generale sul cliente |
| **Problema di supporto** | Registrazione di un ticket o problema di supporto |
| **Reclamo** | Reclamo del cliente per il monitoraggio e la risoluzione |
| **Complimento** | Feedback positivo sul cliente o il loro feedback su di te |
| **Servizio VIP** | Richieste di gestione speciale per clienti VIP |
| **Seguito richiesto** | Attività che richiedono un'azione entro una data specifica |
| **Problema di pagamento** | Note su problemi di pagamento o controversie |
| **Problema di spedizione** | Note su problemi di spedizione o richieste di consegna speciale |

### Visualizzazione dello storico delle note

Tutte le note vengono visualizzate in ordine cronologico nel profilo del cliente. Ogni nota mostra:
- Data e ora di creazione
- Creato da (nome del membro dello staff)
- Badge del tipo di nota
- Titolo e contenuto
- Stato del seguito, se applicabile

### Note interne vs note visibili al cliente

Tutte le note dei clienti sono **solo interne** per impostazione predefinita: i clienti non vedono mai queste note. Sono destinate esclusivamente alla comunicazione del team del commerciante.

Se è necessario comunicare con il cliente, utilizza il sistema di posta elettronica in **Marketing > Campagne email** o aggiungi un commento all'ordine specifico.

## Conversione da ospite a cliente registrato

I clienti ospiti vengono creati automaticamente quando qualcuno completa il checkout senza creare un account. Il loro nome utente segue il modello `guest_10374`, dove il numero è un ID univoco.

Per convertire un ospite in un cliente registrato:

1. Vai su **Clienti > Tutti i clienti**
2. Cerca l'ospite tramite l'indirizzo email dell'ordine
3. Fai clic sul profilo del cliente ospite
4. Fai clic sul collegamento **Utente** per modificare l'account User sottostante
5. Modifica il **nome utente** da `guest_10374` all'indirizzo email reale del cliente
6. Modifica l'**email** in modo che corrisponda
7. Facoltativamente, aggiungi **nome** e **cognome**
8. Seleziona **Invia email di reimpostazione password** in modo che il cliente possa impostare una password
9. Fai clic su **Salva**

Il cliente può ora accedere con il proprio indirizzo email e vedrà i propri ordini precedenti da ospite nella cronologia degli ordini.

### Perché convertire i clienti ospiti?

- Gli ordini degli ospiti non vengono conteggiati nelle analisi o nei segmenti dei clienti
- Gli ospiti non possono tracciare gli ordini o accedere alla cronologia degli ordini
- La conversione degli ospiti aumenta il numero di clienti registrati e migliora l'accuratezza delle analisi
- I clienti registrati hanno maggiori probabilità di effettuare acquisti ripetuti

## Disattivazione vs eliminazione degli account

### Disattivazione di un account cliente

La disattivazione impedisce l'accesso preservando tutti i dati:

1. Apri il profilo del cliente
2. Fai clic sul collegamento **Utente** per modificare l'account User
3. **Deseleziona "Attivo"**
4. Fai clic su **Salva**

**Cosa succede:**
- Il cliente non può accedere
- La cronologia degli ordini viene preservata
- Il cliente può essere riattivato in seguito selezionando nuovamente "Attivo"
- Le analisi e le metriche rimangono intatte

**Usa la disattivazione per:**
- Sospendere temporaneamente gli account a causa di controversie di pagamento
- Bloccare i clienti abusivi
- Clienti che hanno richiesto di smettere di ricevere accesso ma non di eliminare i dati

### Eliminazione di un account cliente

L'eliminazione rimuove l'account e può isolare la cronologia degli ordini:

1. Apri il profilo del cliente
2. Scorri fino in fondo e fai clic su **Elimina**
3. Conferma l'eliminazione

**Cosa succede:**
- L'account del cliente viene rimosso permanentemente
- Il Profilo del cliente viene eliminato
- La cronologia degli ordini potrebbe essere isolata (gli ordini esistono ma non sono collegati a un cliente)
- L'operazione non può essere annullata

**Usa l'eliminazione per:**
- Richieste di eliminazione dei dati GDPR/CCPA (esporta prima i dati)
- Account di test che non avrebbero mai dovuto esistere
- Account duplicati creati per errore

### Conformità GDPR

Prima di eliminare un account cliente in risposta a una richiesta GDPR:

1. Vai su **Clienti > Tutti i clienti**
2. Seleziona il cliente
3. Usa l'azione **Esporta dati** per generare un'esportazione completa dei dati
4. Invia l'esportazione al cliente se l'ha richiesta
5. Quindi procedi con l'eliminazione

L'esportazione include: profilo del cliente, cronologia degli ordini, indirizzi, note e dati analitici.

## Suggerimenti


- **Usa i filtri per identificare i clienti ad alto valore** — Filtra per Valore del Cliente per trovare i tuoi Campioni e VIP
- **Rivedi regolarmente le note dei clienti** — Controlla i compiti di follow-up aperti almeno una volta a settimana
- **Non modificare manualmente le analisi** — Lascia che il sistema calcoli automaticamente i punteggi RFM e i segmenti
- **Converti proattivamente gli ospiti** — Dopo che un ospite effettua un secondo acquisto, contatta il cliente e offri di creare un account appropriato
- **Usa disattiva invece di elimina** — La disattivazione conserva i dati e può essere annullata se necessario
- **Aggiungi note durante le chiamate di supporto** — Documenta le interazioni di supporto in modo che gli altri membri del team abbiano il contesto
- **Imposta le date di follow-up** — Usa il sistema di compiti di follow-up nelle note per assicurarti che nulla passi inosservato
- **Rispetta le preferenze di comunicazione** — Non inviare mai e-mail di marketing a clienti che hanno scelto di non ricevere comunicazioni