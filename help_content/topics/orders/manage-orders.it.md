---
title: Gestione degli ordini
---

Questa guida copre tutto ciò che è necessario per gestire gli ordini dei clienti: dalla revisione dei nuovi ordini all'elaborazione delle spedizioni e alla gestione dei rimborsi.

## Elenco ordini

Passa a **Ordini > Tutti gli ordini** nella barra laterale per visualizzare tutti gli ordini. L'elenco mostra il numero, lo stato, il cliente, il totale e la data di ciascun ordine.

![Elenco ordini](/static/core/admin/img/help/manage-orders/order-list.webp)

Usa i filtri in alto per restringere gli ordini per stato, intervallo di date o cercando per numero di ordine o nome del cliente.

## Dettagli ordine

Fai clic su un ordine per aprire la pagina dei dettagli. Qui troverai tutte le informazioni sull'ordine organizzate in sezioni chiare.

![Dettagli ordine](/static/core/admin/img/help/manage-orders/order-detail.webp)

### Informazioni ordine

La sezione superiore mostra:

- **Numero ordine** — L'identificativo univoco per questo ordine
- **Stato** — Stato attuale dell'ordine (In attesa, In lavorazione, Spedito, Consegnato, Annullato, Rimborsato)
- **Pagamento** — Stato del pagamento (Non pagato, Parzialmente pagato, Pagato, Rimborsato, Parzialmente rimborsato, Fallito, In attesa)
- **Origine** — Come il cliente è arrivato: Diretto, Referenziale, Email, Social Media, Programma fedeltà, Ricerca organica, Campagna UTM
- **Test** — Un badge TEST appare sugli ordini effettuati tramite account di pagamento sandbox/test
- **Cliente** — Nome e email del cliente che ha effettuato l'ordine
- **Creato** — Quando è stato effettuato l'ordine

### Articoli dell'ordine

La sezione articoli elenca tutto ciò che il cliente ha ordinato:

- Nome del prodotto e SKU
- Quantità ordinata
- Prezzo unitario e totale della riga
- Sconti applicati

### Dettagli pagamento

Mostra il metodo di pagamento utilizzato, l'ID della transazione e lo stato del pagamento. Per gli ordini in attesa di pagamento, è possibile tracciare lo stato della gateway di pagamento qui.

#### Ordini parzialmente pagati

Un ordine è **Parzialmente pagato** quando è arrivato un pagamento ma non copre il totale. Questo di solito significa che una carta regalo o un credito del negozio conteggiato per l'ordine non è più disponibile per esso, ad esempio perché il cliente ha modificato il carrello e l'ha utilizzato per un ordine più recente. **Importo pagato** mostra quanto hai ricevuto.

Non spedire ancora l'ordine. Apri le sue note per vedere quanto è ancora dovuto, quindi fai una delle seguenti operazioni:

- **Raccogli il resto** — Concorda l'importo mancante con il cliente. Quando lo hai, fai clic su **Segna come pagato** e registra come è stato pagato.
- **Rimborsa il pagamento** — Rimborsalo nell'app Spwig Merchant.

Troverai questi ordini sotto **In attesa di pagamento** in cima all'elenco degli ordini.

#### Note sui pagamenti insoliti

Spwig aggiunge una nota privata a un ordine quando un pagamento richiede la tua attenzione. I clienti non possono vedere queste note. Ne ricevi una quando:

- un ordine è pagato solo parzialmente
- arriva un pagamento per un ordine che era già stato annullato
- arriva un pagamento per un ordine che il cliente aveva sostituito con uno più recente
- arriva un secondo pagamento per un ordine che era già stato pagato. Rimborsalo nella dashboard del tuo provider di pagamento, perché non fa parte dei pagamenti dell'ordine in Spwig.

### Indirizzo di spedizione

L'indirizzo di consegna del cliente. Se l'indirizzo di fatturazione è diverso, entrambi vengono mostrati.

Il metodo di spedizione scelto dal cliente, come la consegna espressa o il ritiro locale, viene mostrato accanto al costo di spedizione nei totali dell'ordine. Gli ordini effettuati prima di Spwig 1.9.1 non lo mostrano.

## Ciclo di vita dell'ordine

Gli ordini passano tipicamente attraverso questi stati:

1. **In attesa** — Nuovo ordine ricevuto, in attesa di conferma del pagamento
2. **In lavorazione** — Pagamento confermato, in preparazione per la spedizione
3. **Spedito** — Ordine spedito con informazioni di tracciamento
4. **Consegnato** — Il cliente ha ricevuto l'ordine
5. **Annullato** — Ordine annullato prima dell'esecuzione
6. **Rimborsato** — Ordine rimborsato

## Elaborazione di un ordine

### 1. Revisione dell'ordine

Verifica che:

- Gli articoli e le quantità siano corretti
- L'indirizzo di spedizione sia completo
- Il pagamento sia stato ricevuto
- Le note del cliente siano state prese in considerazione

### 2. Creazione di una spedizione

Per spedire l'ordine:

1.

Fai clic su **Crea spedizione** nella pagina dei dettagli dell'ordine
2.

Seleziona quali articoli includere (per spedizioni parziali, seleziona solo alcuni articoli)
3.

Scegli il corriere e il servizio di spedizione
4.

Inserisci il numero di tracciamento
5.

Clicca su **Salva Spedizione**

Lo stato dell'ordine viene aggiornato automaticamente a **Spedito** e il cliente riceve un'email di notifica della spedizione con le informazioni di tracciamento.

### 3. Segna come Consegnato

Una volta che il cliente conferma la consegna o il tracciamento mostra la consegna avvenuta, aggiorna lo stato a **Consegnato**.

## Azioni sugli Ordini

### Aggiunta di Note

Aggiungi note interne o messaggi visibili al cliente:

1. Scorri fino alla sezione **Note** nella pagina dei dettagli dell'ordine
2. Digita il tuo messaggio
3. Scegli se si tratta di una nota interna (solo per il personale) o di una notifica al cliente
4. Clicca su **Aggiungi Nota**

Le note visibili al cliente attivano una notifica via email.

### Elaborazione di un Rimborso

Puoi rimborsare un ordine in tre modi:

- **Nell'app Spwig Merchant** — Apri l'ordine e rimborsalo integralmente o per un importo specifico. Il denaro viene restituito tramite lo stesso metodo di pagamento: prima alle carte regalo e al credito in negozio, poi alla carta o al provider di pagamento.
- **In cassa** — Rimborra l'intero ordine o singoli articoli. L'addetto alla cassa può consegnare contanti o inviare il denaro indietro alla carta, alla carta regalo o al provider di pagamento da cui proveniva.
- **Nell'area di amministrazione** — Vai su **Ordini > Rimborsi**. Usa questa opzione per completare i rimborsi e per registrare quelli che hai effettuato personalmente.

Spwig li conteggia tutti insieme, quindi non puoi rimborsare più di quanto il cliente ha pagato. Il cliente riceve un'email per ogni rimborso. Se rimborsi l'intero ordine prima di spedirlo, il suo stato cambia in **Rimborsato** e i suoi articoli possono essere venduti di nuovo.

Rimborsa i pagamenti online in Spwig, non nella dashboard del tuo provider di pagamento. Spwig non vede i rimborsi effettuati lì.

#### Registrazione di un rimborso effettuato personalmente

Esegui questa operazione se hai rimborsato il cliente al di fuori di Spwig, ad esempio tramite bonifico bancario o su un terminale di pagamento separato:

1. Vai su **Ordini > Rimborsi** e clicca su **Aggiungi Rimborso**
2. Scegli l'ordine, il motivo e l'importo
3. Imposta lo stato su **Completato**
4. Salva

#### Se il provider di pagamento non risponde

A volte non è chiaro se il provider ha effettuato il rimborso, ad esempio perché la connessione si è interrotta. In tal caso, il rimborso rimane in **Elaborazione** e Spwig ti indica cosa fare:

- **Rimborsa la stessa importo di nuovo.** Spwig completa lo stesso rimborso e il cliente non viene pagato due volte. Questo funziona per 20 ore con la maggior parte dei provider.
- **Oppure controlla nella dashboard del provider.** Poi vai su **Ordini > Rimborsi**, seleziona il rimborso e scegli l'azione che indica se il provider lo ha pagato.

Finché ciò non accade, non puoi effettuare un altro rimborso per questo ordine.

### Annullamento di un Ordine

Per annullare:

1. Clicca su **Annulla Ordine**
2. Seleziona un motivo di annullamento
3. Scegli se reintegrare gli articoli
4. Conferma

Il cliente viene notificato automaticamente e viene avviato un rimborso se il pagamento era già stato effettuato.

Gli articoli che non sono ancora stati spediti possono essere venduti di nuovo immediatamente. Se hai annullato per errore, reimposta l'ordine su **In Attesa** o **In Elaborazione** e Spwig riserverà di nuovo i suoi articoli. Se a quel punto ne restano troppo pochi, l'ordine riceverà una nota privata.

Se l'ordine non è stato pagato, Spwig annulla anche il pagamento con il tuo provider di pagamento, in modo che il cliente non possa più pagarlo. Gli articoli tornano in magazzino e le carte regalo possono essere utilizzate di nuovo. I codici coupon possono essere utilizzati di nuovo una volta che il provider ha confermato che il pagamento è stato annullato. Se il pagamento è arrivato poco prima dell'annullamento, Spwig te lo comunica e mantiene l'ordine.

### Ordini che non vengono mai pagati

Alcuni clienti iniziano un pagamento online e non lo completano. Spwig annulla questi ordini circa 24 ore dopo l'avvio del pagamento, in modo che gli articoli e i codici coupon siano di nuovo disponibili. Lo fa solo quando il provider di pagamento conferma che l'ordine non può più essere pagato. Gli ordini in attesa di contanti o di bonifico bancario non vengono mai annullati automaticamente.

## Azioni in Blocco

Dall'elenco degli ordini, puoi selezionare più ordini e applicare azioni in blocco:


- **Segna come In lavorazione / Spedito / Consegnato / Annullato** — Sposta gli ordini allo stato selezionato in un'unica operazione
- **Segna come Pagato / Non pagato / Pagamento in attesa** — Aggiorna lo stato di pagamento per più ordini contemporaneamente
- **Genera liste di imballaggio** — Crea liste di imballaggio stampabili per gli ordini selezionati
- **Genera fatture commerciali** — Crea fatture commerciali (utile per le spedizioni internazionali)
- **Genera moduli doganali** — Crea moduli di dichiarazione doganale per gli ordini transfrontalieri
- **Genera licenze** — Avvia manualmente la generazione delle chiavi di licenza per i prodotti digitali

## Documenti di spedizione

Una volta creata una spedizione per un ordine, i documenti di spedizione diventano disponibili nella sezione **Documenti** nella pagina di dettaglio dell'ordine:

- **Lista di imballaggio** — Elenco stampabile degli articoli nella spedizione
- **Fattura commerciale** — Obbligatoria per gli ordini internazionali
- **Modulo doganale** — Dichiarazione doganale per le spedizioni transfrontaliere

I documenti possono essere scaricati in formato PDF dalla pagina di dettaglio dell'ordine o generati in massa dall'elenco degli ordini.

## Notifiche sugli ordini

I clienti ricevono automaticamente email nelle fasi principali:

- **Conferma dell'ordine** — Immediatamente dopo la conferma dell'ordine
- **Pagamento ricevuto** — Quando il pagamento viene confermato
- **Notifica di spedizione** — Quando viene creata una spedizione (include il link di tracciamento)
- **Conferma di consegna** — Quando l'ordine viene segnato come consegnato

Configura i modelli di email in **Impostazioni > Configurazione email**.

## Suggerimenti

- Elaborare gli ordini quotidianamente per mantenere tempi di spedizione rapidi.
- Utilizzare i filtri di stato per concentrarsi sugli ordini che richiedono attenzione (In attesa e In lavorazione).
- Aggiungere note interne per tracciare eventuali requisiti di gestione speciale.
- Per i periodi ad alto volume, utilizzare le azioni in massa per aggiornare più ordini contemporaneamente.
- Configurare le regole di spedizione per automatizzare la selezione del corriere in base al peso dell'ordine e alla destinazione.