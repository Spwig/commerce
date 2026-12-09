---
title: Gestione degli abbonamenti dei clienti
---

La sezione Abbonamenti dei clienti offre una visione completa di tutti gli abbonamenti ricorrenti attivi, in pausa e annullati nel tuo negozio. Da qui puoi monitorare la salute delle fatturazioni, visualizzare i dettagli di singoli abbonamenti e intervenire quando si verificano problemi.

## Visualizzazione degli abbonamenti dei clienti

Vai a **Abbonamenti > Abbonamenti dei clienti** per visualizzare l'elenco completo degli abbonamenti di tutti i clienti.

![Elenco abbonamenti dei clienti](/static/core/admin/img/help/managing-subscriptions/subscription-list.webp)

L'elenco mostra per ogni abbonamento il cliente, il nome del piano, lo stato attuale, la data di prossima fatturazione e il numero di cicli di fatturazione completati.

### Filtraggio e ricerca

Usa il pannello di filtro a destra per restringere gli abbonamenti in base a:

- **Stato** — Filtra per Attivo, Prova, Pagamento scaduto, In pausa, Annullato o Scaduto
- **Piano** — Visualizza gli abbonamenti per un piano specifico
- **Modalità Provider** — Nativa (gestita da Stripe/PayPal) o Fallback (fatturazione interna)
- **Primo ordine: Mai pagato** — Abbonamenti il cui primo ordine non è stato pagato o è stato annullato

Gli abbonamenti iniziano quando il primo ordine viene pagato. Con bonifico bancario o contanti, ciò avviene quando contrassegni l'ordine come pagato. Prima della versione 1.9.1, un abbonamento poteva iniziare senza un pagamento. Dopo l'aggiornamento, controlla una volta gli abbonamenti **Attivi** con **Primo ordine: Mai pagato**. Se il denaro è arrivato, ad esempio tramite bonifico bancario, contrassegna l'ordine come pagato. Altrimenti annulla l'abbonamento, altrimenti il prossimo rinnovo verrà addebitato sulla carta salvata del cliente.

Il rimborso o l'annullamento di un ordine non termina un abbonamento che è già iniziato. Annulla anche l'abbonamento se deve terminare.

Usa la barra di ricerca per trovare abbonamenti in base all'indirizzo e-mail del cliente.

## Stati degli abbonamenti

Comprendere ogni stato ti aiuta a identificare gli abbonamenti che richiedono attenzione:

| Stato | Significato |
|--------|---------------|
| **Prova** | Il cliente è nel periodo di prova gratuito o a prezzo ridotto |
| **Attivo** | L'abbonamento è sano: la fatturazione è aggiornata e l'accesso è attivo |
| **Pagamento scaduto** | Un tentativo di pagamento è fallito: il sistema sta riprovando. Il cliente mantiene l'accesso durante il periodo di grazia |
| **In pausa** | L'abbonamento è temporaneamente sospeso: nessuna fatturazione, nessun accesso |
| **Annullato** | È stata richiesta l'annullamento. Il cliente potrebbe ancora avere accesso fino alla data di fine periodo |
| **Scaduto** | L'abbonamento è terminato completamente: prova scaduta, numero massimo di cicli di fatturazione raggiunto o periodo di annullamento trascorso |

Gli abbonamenti con stato **Pagamento scaduto** richiedono la massima attenzione: se il pagamento continua a fallire e il periodo di grazia scade, l'abbonamento verrà sospeso.

## Visualizzazione dei dettagli di un abbonamento

Fai clic su qualsiasi abbonamento per aprire la vista dettagli. Questa mostra:

### Periodo di fatturazione attuale

- **Inizio / Fine periodo attuale** — Le date della finestra di fatturazione attiva
- **Data di prossima fatturazione** — Quando verrà effettuato il prossimo tentativo di addebito
- **Data ultima fatturazione** e **Stato ultima fatturazione** — Risultato del tentativo di fatturazione più recente
- **Conteggio cicli di fatturazione** — Quanti cicli di fatturazione riusciti sono stati completati

### Informazioni sull'abbonamento

- **Piano** e **Livello di prezzo** — Il piano e la frequenza di fatturazione su cui si trova il cliente
- **Prodotto / Variante** — Il prodotto del catalogo collegato a questo abbonamento (se applicabile)
- **Quantità** — Numero di postazioni o unità (per i piani basati sulla quantità)
- **Token di pagamento** — Il metodo di pagamento memorizzato utilizzato per la fatturazione ricorrente

### Dettagli della prova

Se l'abbonamento è in prova, la **Data di fine prova** mostra quando scade la prova del cliente e inizia la fatturazione completa.

### Dettagli dell'annullamento

Per gli abbonamenti annullati, puoi vedere:

- **Tipo di annullamento** — Se l'annullamento è stato immediato, a fine periodo o programmato
- **Annullato il** — Quando è stata richiesta l'annullamento
- **Motivo dell'annullamento** — Note sul motivo per cui il cliente ha annullato (se registrato)
- **Scadenza riattivazione** — L'ultima data in cui il cliente può riattivare senza dover riabbonarsi da zero

### Periodo di grazia e impegni

- **Data Scadenza Periodo di Prova** — Se un pagamento è fallito, indica la scadenza prima che l'accesso venga sospeso
- **Data Fine Obbligo Minimo** — Per i piani con obblighi minimi, la data di annullamento più precoce

## Sospendere una sottoscrizione

Una sottoscrizione sospesa sospende temporaneamente i pagamenti e l'accesso. Questo è utile per i clienti che vogliono prendersi una pausa senza annullare completamente la sottoscrizione.

Per visualizzare le sottoscrizioni sospese, filtra per **Stato: Sospeso**. Il dettaglio mostra:

- **Data Sospensione** — Quando è iniziata la sospensione
- **Motivo della Sospensione** — Note su perché è stata sospesa
- **Data di Ripresa Automatica** — Se impostata, la data in cui la sottoscrizione riprenderà automaticamente i pagamenti e l'accesso

Le sottoscrizioni riprendono in data di ripresa automatica o quando il cliente attiva nuovamente manualmente la sottoscrizione.

## registri del ciclo di fatturazione

Ogni tentativo di fatturazione — riuscito o fallito — viene registrato nel registro del ciclo di fatturazione. Vai a **Sottoscrizioni > Registri del ciclo di fatturazione** per visualizzare questa cronologia.

![Elenco del registro del ciclo di fatturazione](/static/core/admin/img/help/managing-subscriptions/billing-cycle-log.webp)

### Lettura di un registro del ciclo di fatturazione

Ogni voce del registro registra:

- **Sottoscrizione** — Quale sottoscrizione del cliente appartiene a questo tentativo di fatturazione
- **Numero del Ciclo** — Ciclo di fatturazione sequenziale (Ciclo 1 = primo addebito dopo la prova)
- **Data della Fatturazione** — Quando è stato effettuato il tentativo di addebito
- **Stato** — In sospeso, in elaborazione, riuscito, fallito o in ripetizione
- **Scomposizione dell'Importo**:
  - **Importo Base** — Il prezzo del piano prima di eventuali modifiche
  - **Importo Quantità** — Costo aggiuntivo per la quantità di posti/unità
  - **Importo Aggiuntivi** — Costo totale degli aggiuntivi attivi
  - **Importo Sconto** — Sconti applicati totali
  - **Importo Totale** — L'importo finale addebitato (o tentato)
- **Metodo di Pagamento** — La carta o il metodo di pagamento utilizzato
- **ID Transazione del Fornitore** — Il numero di riferimento del fornitore di pagamento (utile per le ricerche di rimborso)
- **Motivo del Fallimento** — Se la fatturazione è fallita, perché è andata in fallo (es. carta rifiutata, fondi insufficienti)

### Diagnosi dei fallimenti di pagamento

Se un cliente ti contatta per un problema di fatturazione, trova la sua sottoscrizione e controlla i registri del ciclo di fatturazione. Il campo **Motivo del Fallimento** spiega cosa è andato storto. I motivi comuni di fallimento includono:

- **Carta rifiutata** — La carta del cliente è stata rifiutata dalla banca
- **Fondi insufficienti** — Il saldo del conto era troppo basso al momento della fatturazione
- **Carta scaduta** — Il metodo di pagamento salvato è scaduto
- **Errore di rete** — Un problema temporaneo di connessione con il fornitore di pagamento — di solito si risolve al tentativo successivo

Per i fallimenti persistenti, invita il cliente a modificare il metodo di pagamento nelle sue impostazioni del conto.

## Come vengono eseguite le rinnovi

Ogni addebito di rinnovo riuscito crea un nuovo ordine pagato per quel ciclo di fatturazione — non è solo un record di pagamento. Questo ordine scorre attraverso il tuo normale processo di evasione esattamente come un ordine effettuato al checkout:

- **Prodotti fisici** — L'ordine di rinnovo entra nella tua normale coda di evasione per la selezione, imballaggio e spedizione. Non viene allocato automaticamente in scorta non appena la carta viene addebitata, quindi un calo temporaneo di scorte non blocca mai un addebito che è già riuscito — vedrai comunque l'ordine e puoi evaderlo man mano che le scorte lo permettono.
- **Prodotti digitali** — L'accesso (link per il download, chiavi per la licenza) viene nuovamente concesso automaticamente non appena viene creato l'ordine di rinnovo, esattamente come accadrebbe per un acquisto iniziale.

Gli ordini di rinnovo copiano i dettagli di consegna e fatturazione dell'ordine che ha avviato la sottoscrizione, quindi non devi reinserire nulla. Non hanno un marchio speciale nella lista degli **Ordini**, ma puoi sempre tracciare un ciclo specifico al suo ordine: apri **Sottoscrizioni > Registri del ciclo di fatturazione**, fai clic sull'voce del registro per quel ciclo e il campo **Ordine** ti rimanda direttamente ad esso.

## Email automatiche per le sottoscrizioni

Spwig invia automaticamente le email del ciclo di vita delle sottoscrizioni — non devi attivarle manualmente. Quelle che i commercianti chiedono di più:

Preserva tutti i formati markdown, i percorsi delle immagini, i blocchi di codice e i termini tecnici.

| Email | Quando viene inviata |
|-------|----------------|
| **Promemoria di rinnovo** | Prima di un imminente addebito di rinnovo |
| **Fine del periodo di prova** | Prima che un periodo di prova gratuito o a prezzo ridotto passi alla fatturazione completa |
| **Pagamento non riuscito** | Immediatamente dopo il fallimento di un addebito di rinnovo e di nuovo come ultimo avviso se il periodo di grazia sta per scadere (dunning) |
| **Conferma di disdetta** | Quando un abbonamento viene disdetto |

Spwig invia anche email di benvenuto, pagamento riuscito, pausa/riattivazione, scadenza, riattivazione, cambio piano e scadenza metodo di pagamento nei punti rilevanti del ciclo di vita di un abbonamento. Tutte queste sono normali template email — consulta [Template Email](/help/email-templates) per rivedere o personalizzarne il contenuto e confermare che siano attivi.

## Autogestione del cliente

I clienti non hanno bisogno di contattarti per modifiche di routine agli abbonamenti: possono gestire i propri abbonamenti dal loro account, consultando dettagli e storico delle fatture, mettendo in pausa, riprendendo, disdettando e aggiornando il metodo di pagamento registrato. Questo copre la maggior parte delle richieste che altrimenti finirebbero nella tua coda di supporto, quindi quando un cliente si rivolge a te riguardo al suo abbonamento, vale la pena verificare prima se ha provato a gestire la cosa dalla sua pagina account prima di effettuare tu la modifica nell'area di amministrazione.

## Suggerimenti

- Controlla il filtro **In Aritto** settimanalmente per individuare gli abbonamenti a rischio di disdetta. Una rapida email al cliente spesso risolve i problemi di pagamento prima della scadenza del periodo di grazia.
- I registri del ciclo di fatturazione sono in sola lettura: vengono creati automaticamente e non possono essere modificati. Questo garantisce una traccia di audit affidabile.
- Se l'abbonamento di un cliente mostra lo stato **In Aritto** ma ha già aggiornato il proprio metodo di pagamento, il prossimo tentativo automatico recupererà la nuova carta. I tentativi seguono la pianificazione del periodo di grazia configurata nel piano.
- Gli abbonamenti **Scaduti** non vengono eliminati: rimangono visibili per la reportistica. Utilizza i filtri per data per concentrarti sugli abbonamenti attualmente attivi.
- Per gli abbonamenti in **Prova**, controlla la **Data di Fine Prova** per anticipare i primi addebiti imminenti e affrontare proattivamente eventuali problemi relativi al metodo di pagamento.
- Se un cliente afferma che un rinnovo fisico "non è stato spedito", controlla la tua normale coda di evasione ordini anziché il record dell'abbonamento: gli ordini di rinnovo vengono evasi allo stesso modo di qualsiasi altro ordine e non saltano la coda.