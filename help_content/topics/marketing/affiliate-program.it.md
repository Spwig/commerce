---
title: Programma di Affiliazione
---

Il programma di affiliazione ti consente di reclutare partner che promuovono i tuoi prodotti e guadagnano commissioni sulle vendite che generano. Gli affiliati condividono link di riferimento univoci e Spwig traccia automaticamente i clic, attribuisce gli ordini e calcola le commissioni.

![Programmi di affiliazione](/static/core/admin/img/help/affiliate-program/program-list.webp)

## Come Funziona

1. Crei uno o più **programmi di affiliazione** con tassi di commissione e regole
2. Gli affiliati si **iscrivono** tramite un portale pubblico o vengono aggiunti manualmente
3. Ogni affiliato riceve un **link di riferimento univoco** con un codice di tracciamento
4. Quando un cliente clicca sul link ed effettua un acquisto, viene registrata una **commissione**
5. Rivedi e approvi le commissioni, quindi elabori i **pagamenti**

## Creazione di un Programma

Vai a **Marketing > Programmi di Affiliazione** e fai clic su **Aggiungi Programma**.

### Impostazioni del Programma

| Impostazione | Descrizione |
|---------|-------------|
| **Nome** | Nome del programma visibile agli affiliati (es. "Programma Partner") |
| **Tipo di Commissione** | **Percentuale** del valore della vendita o importo **Fisso** per vendita |
| **Tasso di Commissione** | La percentuale o l'importo fisso guadagnato dagli affiliati |
| **Durata del Cookie** | Numero di giorni per cui il cookie di tracciamento del riferimento rimane attivo (predefinito: 30 giorni) |
| **Pagamento Minimo** | Guadagno minimo prima che un affiliato possa richiedere un pagamento |
| **Approvazione Automatica Affiliati** | Accetta automaticamente le nuove domande di affiliazione o richiede l'approvazione manuale |
| **Stato** | Attivo, in pausa o chiuso |

### Tipi di Commissione

- **Percentuale** — Gli affiliati guadagnano una percentuale di quanto il cliente ha pagato per i beni, dopo tutti gli sconti e senza spedizione e tasse (es. 10% di beni venduti per $100 = $10 di commissione)
- **Fisso** — Gli affiliati guadagnano un importo fisso per vendita indipendentemente dal valore dell'ordine (es. $5 per vendita)

## Gestione degli Affiliati

Vai a **Marketing > Affiliati** per visualizzare e gestire gli account degli affiliati.

### Dettagli dell'Affiliato

Ogni affiliato ha:
- **Codice Affiliato** — Un codice univoco utilizzato negli URL di riferimento (generato automaticamente o personalizzato)
- **Link di Riferimento** — L'URL di tracciamento completo condiviso dall'affiliato (es. `yourstore.com/?ref=CODE`)
- **Stato** — In attesa, approvato o rifiutato
- **Metodo di Pagamento** — Come l'affiliato riceve i pagamenti (PayPal o bonifico bancario)
- **Appartenenza al Programma** — A quali programmi appartiene l'affiliato

### Aggiunta Manuale di Affiliati

1. Fai clic su **Aggiungi Affiliato**
2. Seleziona un account cliente esistente o creane uno nuovo
3. Assegna l'affiliato a uno o più programmi
4. Imposta il codice affiliato (o lascia vuoto per la generazione automatica)

### Portale Affiliati

Gli affiliati accedono a un portale pubblico dove possono:
- Visualizzare la propria dashboard con guadagni e statistiche sui clic
- Copiare i propri link di riferimento
- Tracciare la cronologia delle commissioni
- Richiedere pagamenti

L'URL del portale è automaticamente disponibile in `/affiliate/` sul tuo store.

## Tracciamento e Commissioni

### Come Funziona il Tracciamento

1. Un cliente clicca sul link di riferimento di un affiliato
2. Un cookie di tracciamento viene impostato nel browser del cliente (durante la durata del cookie configurata)
3. Se il cliente effettua un ordine entro la durata del cookie, l'ordine viene attribuito all'affiliato
4. Viene creato un record di commissione con stato **In Attesa**

### Stati delle Commissioni

| Stato | Descrizione |
|--------|-------------|
| **In Attesa** | Commissione registrata, in attesa di revisione |
| **Approvata** | Verificata e pronta per il pagamento |
| **Rifiutata** | Commissione negata (es. ordine fraudolento o articolo restituito) |
| **Pagata** | Commissione inclusa in un pagamento completato |

### Revisione delle Commissioni

Vai a **Marketing > Commissioni** per rivedere le commissioni in attesa:

1. Controlla i dettagli dell'ordine per verificare che la vendita sia legittima
2. Fai clic su **Approva** per confermare, oppure su **Rifiuta** con un motivo
3. Le commissioni approvate si accumulano verso il saldo di pagamento dell'affiliato

## Pagamenti

Quando il saldo delle commissioni approvate di un affiliato raggiunge la soglia minima di pagamento, puoi elaborare un pagamento.

### Elaborazione dei Pagamenti

1.

Vai a **Marketing > Pagamenti**
2.

Seleziona gli affiliati con saldi disponibili
3.

Scegli il metodo di pagamento:
   - **PayPal** — Invia i fondi direttamente all'indirizzo email PayPal dell'affiliato
   - **Bonifico Bancario** — Registra un bonifico bancario manuale
4.

Conferma ed elabora il pagamento
5.

Lo stato del pagamento viene aggiornato a **Completato** e le commissioni vengono contrassegnate come **Pagate**

### Provider di Pagamento

Spwig si integra con i provider di pagamento per i pagamenti automatizzati:
- **PayPal** — Pagamenti di massa automatizzati tramite PayPal API
- **Airwallex** — Pagamenti internazionali con tassi di cambio competitivi
- **Manuale** — Registra i pagamenti elaborati al di fuori di Spwig

## Link di Referral

Ogni link di referral di un affiliato segue questo schema:

```
https://yourstore.com/?ref=AFFILIATE_CODE
```

Gli affiliati possono anche creare link a prodotti o categorie specifici:

```
https://yourstore.com/products/shoe-name/?ref=AFFILIATE_CODE
```

Il parametro `ref` funziona su qualsiasi pagina — il cookie di tracciamento viene impostato indipendentemente dalla pagina di destinazione.

## Analisi del Programma

La dashboard del programma affiliati mostra:
- **Clic Totali** — Quante volte i link di referral sono stati cliccati
- **Ordini Totali** — Ordini attribuiti agli affiliati
- **Commissioni Totali** — Somma di tutte le commissioni (in sospeso, approvate e pagate)
- **Affiliati Attivi** — Numero di affiliati approvati che attualmente generano referral

## Suggerimenti

- Inizia con una **commissione basata su percentuale** (5–15%) — si adatta naturalmente al valore dell'ordine ed è facile da comprendere per gli affiliati.
- Imposta una **durata del cookie di 30 giorni** come base — questo dà ai clienti il tempo di tornare e completare l'acquisto, attribuendo comunque la vendita all'affiliato.
- Attiva l'**approvazione automatica** per i programmi pubblici per ridurre gli attriti, oppure usa l'approvazione manuale per i programmi su invito in cui desideri verificare ogni affiliato.
- Imposta un **pagamento minimo** ragionevole (ad es., $25–$50) per evitare di elaborare molte transazioni di importo ridotto.
- Personalizza il **portale affiliati** per adattarlo al tuo brand — gli affiliati sono più propensi a promuovere il tuo negozio quando l'esperienza risulta professionale.
- Monitora regolarmente le commissioni per individuare **pattern fraudolenti** come auto-referral, tassi di reso insolitamente elevati o volumi di clic sospetti.