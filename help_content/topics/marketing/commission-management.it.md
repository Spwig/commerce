---
title: Gestione delle commissioni
---

La gestione delle commissioni è il processo di ispezione e approvazione dei guadagni degli affiliati per assicurarsi che vengano registrate solo vendite legittime. Questa guida ti mostrerà come ispezionare le commissioni in sospeso, approvare quelle valide, rifiutare quelle fraudolente o con reso, e gestire le commissioni in modo efficiente utilizzando le azioni multiple.

## Dashboard delle commissioni

Vai a **Marketing > Commissioni** per accedere alla dashboard di gestione delle commissioni.

La dashboard fornisce un'anteprima dell'attività delle commissioni su tutti i programmi di affiliazione:

| Statistica | Descrizione |
|-----------|-------------|
| **Commissioni in sospeso** | Numero di commissioni in attesa del tuo controllo |
| **Commissioni approvate** | Commissioni confermate e pronte per il pagamento |
| **Commissioni pagate** | Commissioni che sono state pagate agli affiliati |
| **Commissioni rifiutate** | Commissioni rifiutate a causa di frode, resi o violazioni delle policy |
| **Importo totale delle commissioni in sospeso** | Valore totale delle commissioni approvate ma non ancora pagate |

Queste statistiche ti aiutano a monitorare il tuo carico di lavoro di ispezione e a tenere sotto controllo l'impatto finanziario del tuo programma di affiliazione.

![Dashboard delle commissioni](/static/core/admin/img/help/commission-management/commission-dashboard.webp)

## Visualizzazione delle commissioni

L'elenco delle commissioni mostra tutte le registrazioni delle commissioni nell'ordine cronologico.

### Colonne dell'elenco

| Colonna | Descrizione |
|--------|-------------|
| **Affiliato** | Nome e codice univoco dell'affiliato |
| **Programma** | Il programma di affiliazione che ha generato questa commissione |
| **Ordine** | Numero dell'ordine (clicca per visualizzare i dettagli completi dell'ordine) |
| **Importo** | Valore della commissione nella tua valuta aziendale |
| **Stato** | In sospeso, Approvato, Rifiutato o Pagato |
| **Creato** | Quando è stata generata la commissione |

### Filtraggio delle commissioni

Utilizza la barra laterale dei filtri per restringere le commissioni:

- **Per stato** — Mostra solo commissioni in sospeso, approvate, rifiutate o pagate
- **Per click dell'utente** — Mostra commissioni con o senza un clic registrato da parte dell'utente che ha effettuato l'ordine
- **Per affiliato** — Visualizza le commissioni per un partner specifico
- **Per programma** — Vedere le commissioni di un particolare programma di affiliazione
- **Per intervallo di date** — Filtra per data di creazione

### Ricerca delle commissioni

Utilizza la barra di ricerca per trovare commissioni specifiche:

- Inserisci un **numero d'ordine** per trovare una commissione per una vendita specifica
- Inserisci un **codice affiliato** per vedere tutte le commissioni per un partner

## Dettagli delle commissioni

Clicca su qualsiasi commissione nell'elenco per visualizzare i dettagli completi.

### Campi del dettaglio

La vista del dettaglio mostra:

- **Informazioni sull'ordine** — Clicca sul numero dell'ordine per visualizzare l'ordine completo in una nuova scheda, incluso l'elenco degli articoli, indirizzo di spedizione, stato del pagamento e dettagli del cliente
- **Informazioni sull'affiliato** — Nome dell'affiliato, codice, email per il pagamento e stato di partecipazione al programma
- **Dettagli del programma** — Nome del programma, tipo di commissione (percentuale o fissa) e aliquota della commissione
- **Ore** — Data di creazione, data di approvazione/rifiuto e data di pagamento
- **Sezione note** — Note interne visibili solo per i mercanti (spiegato qui sotto)

Queste informazioni ti aiutano a verificare la legittimità della commissione prima di approvarla.

## Approvazione delle commissioni

Approvare una commissione conferma che è valida e la aggiunge al saldo disponibile dell'affiliato, rendendola eleggibile per il pagamento.

### Quando approvare

Approva le commissioni quando:

- **Ordine completato con successo** — Prodotto spedito o beni digitali consegnati
- **Nessun reso o rimborso** — Il cliente non ha richiesto un reso (considera di aspettare 14-30 giorni dopo la consegna)
- **Standard di qualità soddisfatti** — La vendita soddisfa i termini del tuo programma (es. non si tratta di un riferimento auto, il cliente ha utilizzato un metodo di pagamento genuino)
- **Nessuna frode rilevata** — L'ordine supera il controllo di frode (controlla l'IP, la discrepanza tra indirizzo di fatturazione e consegna, modelli insoliti di ordini)

### Come approvare

**Approvazione di una singola commissione:**

1. Vai a **Marketing > Commissioni**
2. Clicca sulla commissione che desideri approvare
3. Clicca sul pulsante **Approva** in cima alla pagina del dettaglio
4. Preserva tutti i formati markdown, i percorsi delle immagini, i blocchi di codice e i termini tecnici.

Aggiungi un appunto opzionale (ad esempio, "Approvato dopo consegna riuscita")
5.
Lo stato diventa **Approvato** e la commissione viene aggiunta al bilancio dell'affiliato

**Approvazione di massa:**

1. Vai a **Marketing > Commissioni**
2. Seleziona le caselle accanto alle commissioni che desideri approvare
3. Seleziona **Approva selezionati** dal menu a tendina **Azioni**
4. Clicca **Vai**
5. Tutte le commissioni selezionate cambiano lo stato in **Approvato**

Le commissioni approvate appaiono nel pannello dell'affiliato come saldo disponibile e possono essere incluse nel prossimo batch di pagamenti.

## Rifiuto delle commissioni

Rifiutare una commissione rimuove la commissione dal bilancio dell'affiliato e la segna come non idonea per il pagamento.

### Quando rifiutare

Rifiuta le commissioni quando:

- **Ordine fraudolento** - L'ordine mostra segni di frode (metodo di pagamento rubato, IP non corrispondente, l'affiliato utilizza il proprio link)
- **Prodotto restituito dal cliente** - Il cliente ha restituito gli articoli per un rimborso completo
- **Problemi di qualità** - La vendita non rispetta i termini del programma (ad esempio, l'affiliato ha violato le linee guida per la pubblicità)
- **Violazione dei termini** - L'affiliato ha utilizzato metodi di promozione vietati (spam, acquisto di marchi, tracciamento dei cookie)
- **Ordine annullato** - Il cliente ha annullato prima della gestione

### Come rifiutare

**Rifiuto di una singola commissione:**

1. Vai a **Marketing > Commissioni**
2. Clicca sulla commissione che desideri rifiutare
3. Clicca sul pulsante **Rifiuta** in alto nella pagina dei dettagli
4. **Aggiungi un appunto** spiegando il motivo (molto consigliato per la risoluzione delle lamenteze)
5. Lo stato cambia in **Rifiutato**

**Rifiuto di massa:**

1. Vai a **Marketing > Commissioni**
2. Seleziona le caselle accanto alle commissioni che desideri rifiutare
3. Seleziona **Rifiuta selezionati** dal menu a tendina **Azioni**
4. Clicca **Vai**
5. Tutte le commissioni selezionate cambiano lo stato in **Rifiutato**

Le commissioni rifiutate vengono rimosse dal bilancio dell'affiliato e non possono essere pagate. Rimangono visibili nella cronologia delle commissioni per scopi di registrazione.

### Commissioni senza il clic dell'utente

Prima della versione 1.9.1, Spwig poteva attribuire un affiliato per un ordine di un cliente che non aveva mai utilizzato il proprio link. Per trovare queste commissioni:

1. Apri **Marketing > Commissioni**
2. Filtra per **Stato: In sospeso** e **Clic dell'utente: Non registrato**
3. Controlla gli ordini con il tuo affiliato, se non sei sicuro, poiché i veri referral prima della versione 1.9.1 non hanno alcun clic registrato
4. Rifiuta quelli che l'affiliate non ha guadagnato

Le commissioni che hai già approvato o pagato non vengono modificate dall'aggiornamento.

## Azioni di massa

Le azioni di massa ti permettono di approvare o rifiutare più commissioni contemporaneamente, risparmiando tempo quando si elaborano grandi quantità.

### Utilizzo delle azioni di massa

1. Vai a **Marketing > Commissioni**
2. Filtra l'elenco per visualizzare solo le commissioni che desideri elaborare (ad esempio, filtra per lo stato **In sospeso**)
3. Seleziona la casella accanto a ciascuna commissione, oppure clicca la casella dell'intestazione per selezionare tutte quelle nella pagina corrente
4. Scegli un'azione dal menu a tendina **Azioni**:
   - **Approva selezionati** - Contrassegna tutte le commissioni selezionate come approvate
   - **Rifiuta selezionati** - Contrassegna tutte le commissioni selezionate come rifiutate
5. Clicca **Vai**
6. Controlla il messaggio di conferma che mostra quante commissioni sono state aggiornate

### Elaborazione efficiente delle azioni di massa

- **Filtra per programma** - Approva tutte le commissioni di un affiliato fidato e ad alte prestazioni in una volta
- **Filtra per intervallo di date** - Elabora le commissioni più vecchie di 14 giorni (dopo il tuo periodo di reso)
- **Rivedi separatamente quelle di alto valore** - Usa le azioni di massa per commissioni piccole, e rivedi manualmente quelle di importo elevato

## Note sulle commissioni

Il campo note ti permette di documentare le tue decisioni e di comunicare con il tuo team.

### Aggiunta di note

Le note possono essere aggiunte:

- **Durante l'approvazione** - Clicca sulla commissione, aggiungi una nota nel campo Note, poi clicca **Approva**
- **Durante il rifiuto** - Aggiungi una nota spiegando il motivo del rifiuto
- **In qualsiasi momento** - Clicca sulla commissione, aggiungi o modifica la nota nel campo Note, e salva

### Quando utilizzare le note

Preserva tutti i formati markdown, i percorsi delle immagini, i blocchi di codice e i termini tecnici.

- **Commissioni rifiutate** — Documenta sempre la motivazione ("L'utente ha restituito l'ordine #12345 il 2/10/26")
- **Commissioni di alto valore** — Segnala i passaggi di verifica effettuati ("Confermata la consegna tramite il tracking #ABC123")
- **Commissioni contestate** — Documenta la comunicazione con l'affiliato
- **Modelli di frode** — Segnala le attività sospette per futura referenza

Le note sono **esclusive per uso interno** - gli affiliati non possono vederle. Rappresentano lo strumento per la gestione dei registri.

## Flusso delle commissioni

Ecco l'intero processo di gestione delle commissioni:

```
Ordine effettuato → Commissione creata (In sospeso)
                      ↓
              Revisione del commerciante
                      ↓
                ┌─────┴─────┐
                ↓           ↓
            Approvato     Rifiutato
                ↓           ↓
        Pronto per il pagamento  Non pagabile
                ↓
        Incluso nel pagamento
                ↓
              Pagato
```

**Esempio del calendario:**

- **Giorno 1:** Il cliente effettua un ordine di 100 dollari tramite il link dell'affiliato → Viene creata una commissione di 10 dollari (In sospeso)
- **Giorno 15:** L'ordine viene soddisfatto e la finestra di reso è passata → Il commerciante approva la commissione
- **Giorno 20:** Il commerciante elabora il batch di pagamento mensile → Lo stato della commissione cambia in Pagato
- **Giorno 21:** L'affiliato riceve il pagamento tramite PayPal

## Linee guida per le buone pratiche

### Finestra di revisione

Stabilisci un piano di revisione coerente:

- **Revisioni giornaliere** — Elabora le commissioni in sospeso ogni mattina (consigliato per programmi a elevata volumetria)
- **Revisioni settimanali** — Riserva del tempo ogni lunedì per approvare le commissioni dell'ultima settimana
- **Revisioni bi-settimanali** — Allinea con il piano di pagamento (approva le commissioni a metà mese, elabora i pagamenti alla fine del mese)

### Controlli di qualità

Prima di approvare le commissioni, verifica:

1. **L'ordine è stato soddisfatto** — Controlla lo stato dell'ordine nell'amministrazione
2. **Il pagamento è confermato** — Verifica che il metodo di pagamento sia stato elaborato con successo
3. **La finestra di reso è passata** — Aspetta 14-30 giorni dopo la consegna per considerare i resi
4. **Nessun segnale di frode** — Esamina l'ordine per individuare modelli sospetti (indirizzi non corrispondenti, paesi a rischio elevato, molti ordini da stessa IP)
5. **L'affiliato è in regola** — Controlla la cronologia dell'affiliato per frodi o violazioni precedenti

### Prevenzione della frode

Cerca questi segnali di allerta:

- **Auto-riferimento** — L'affiliato effettua ordini utilizzando il proprio link di tracciatura
- **Inserimento di cookie** — Rapporto anomalo tra click e conversioni con valori degli ordini bassi
- **Ordini duplicati** — Più ordini da stessi clienti/IP tramite lo stesso link dell'affiliato
- **Sfasamenti geografici** — L'affiliato nel Paese A che guadagna esclusivamente nel Paese B
- **Controversie** — Elevata percentuale di controversie sugli ordini riferiti dagli affiliati

Se rilevi frode, **rifiuta le commissioni** e considera la cessazione della partecipazione dell'affiliato al programma.

### Comunicazione con gli affiliati

- **Stabilisci d aspettative** — Documenta chiaramente la tua politica di approvazione delle commissioni nei termini del programma
- **Sii trasparente** — Se rifiuti le commissioni, invia all'affiliato una email spiegando il motivo (usa le note come riferimento)
- **Rispondi alle contestazioni** — Se un affiliato chiede chiarimenti su un rifiuto, esamina le note e i dettagli dell'ordine
- **Pubblica le linee guida** — Crea una pagina "Politica di approvazione delle commissioni" sul tuo portale affiliati per evitare confusione

## Suggerimenti

Mantieni tutta la formattazione markdown, i percorsi delle immagini, i blocchi di codice e i termini tecnici.

- Approva le commissioni **dopo che la finestra di reso è chiusa** (di solito 14-30 giorni) per evitare di approvare ordini che i clienti successivamente restituiscono
- Usa **azioni multiple con filtri** per elaborare efficacemente le commissioni da affiliati fidati, mentre effettui un controllo manuale per nuovi o partner ad alto rischio
- Documenta i motivi delle rifiuti nel **campo note** — questo ti protegge se un affiliato contesta la decisione e ti aiuta a identificare i modelli
- Fai attenzione ai **self-referrals** — è una violazione comune in cui gli affiliati utilizzano i propri collegamenti per guadagnare commissioni su acquisti personali
- Imposta un **soglia minima di approvazione** — ad esempio, approva automaticamente le commissioni sotto i $10, ma effettua un controllo manuale per quelle sopra i $50 per bilanciare efficienza e rischio
- Crea un **elenco di controllo per frode** — standardizza il processo di revisione con un elenco di segnali di allerta (disallineamenti IP, modelli di ordine sospetti, metodi di pagamento a rischio elevato)
- Monitora i **tassi di rifiuto per affiliato** — se un affiliato ha molti rifiuti, potrebbe indicare frode o la necessità di ulteriore formazione sui termini del programma