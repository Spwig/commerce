---
title: Piani di sottoscrizione
---

I piani di sottoscrizione ti consentono di offrire addebiti ricorrenti per i tuoi prodotti: ideali per prodotti di consumo, servizi, box curate o qualsiasi prodotto che i clienti acquistano ripetutamente. Questa guida spiega come creare e configurare i piani, impostare i livelli di prezzo, aggiungere periodi di prova e collegare accessori opzionali.

## Per iniziare

Vai a **Sottoscrizioni > Piani di sottoscrizione** nella barra laterale amministrativa. L'elenco dei piani mostra tutti i tuoi piani con il modello di prezzo, il numero di sottoscrittori attivi e lo stato di visibilità.

![Elenco dei piani di sottoscrizione](/static/core/admin/img/help/subscription-plans/plan-list.webp)

Per creare un nuovo piano, fai clic sul pulsante **Crea con la guida** - questo apre la guida per la creazione del piano, che ti accompagna passo dopo passo. Il pulsante **+ Aggiungi piano** accanto ad esso apre un modulo vuoto per i commercianti che preferiscono configurare tutto manualmente.

Un piano da solo non è acquistabile - è un modello. Una volta costruito qui, collegalo a uno o più prodotti dal tab **Sottoscrizioni** del prodotto (esclusivamente per prodotti semplici, variabili e digitali), in modo che i clienti possano effettivamente sottoscriversi. Vedere [Vendere prodotti come sottoscrizioni](/help/selling-products-as-subscriptions) per questo passaggio.

## L'editor del piano

Aprire un piano esistente (cliccando sul nome o sull'icona della penna, dall'elenco) ti porta nell'editor del piano. L'intestazione mostra il nome del piano, il modello di prezzo, i badge **Attivo**/**Non attivo** e **Pubblico**/**Privato**, e la data di creazione. I due pulsanti nell'angolo in alto a destra dell'intestazione salvano le modifiche - l'icona del cerchio verde salva e torna all'elenco, l'icona del segno di spunta semplice salva e ti mantiene sulla pagina in modo che tu possa continuare a modificare.

Sotto l'intestazione, una striscia di statistiche riassume il piano in un colpo d'occhio: **Sottoscrizioni attive**, **Livelli di prezzo**, **Accessori**, e **Reddito totale**.

Il resto del modulo è organizzato in cinque schede:

| Scheda | Cosa contiene |
|-----|-------------------|
| **Generale** | Informazioni sul piano (nome, slug, descrizione) e Stato (attivo/pubblico) |
| **Prezzo** | Configurazione del prezzo, periodo di prova e Limiti & restrizioni |
| **Livelli & Accessori** | Editor dei livelli di prezzo e accessori |
| **Ciclo vitale** | Politica di annullamento e comportamento del piano |
| **Avanzate** | Integrazione del provider e statistiche |

Le sezioni seguenti illustrano le impostazioni di ciascuna scheda. Quando crei un piano completamente nuovo direttamente da **+ Aggiungi piano** (anziché dalla guida), gli stessi campi appaiono in un unico modulo scorrevole invece di schede - salva il piano una volta e riapri il piano per ottenere l'editor con le schede complete.

## Informazioni sul piano (scheda Generale)

La scheda **Informazioni sul piano** cattura l'identità principale del piano.

- **Nome del piano** - Il nome che i clienti vedono quando si sottoscrivono. Fai clic sull'icona del globo per aggiungere le traduzioni per le altre lingue del negozio.
- **Slug** - Un identificatore amichevole per le URL generato automaticamente dal nome (es. `premium-plan`). Viene utilizzato internamente e negli integratori.
- **Descrizione** - Testo opzionale che descrive cosa include il piano. Supporta le traduzioni.

La scheda **Stato** sulla stessa scheda controlla i comandi **Attivo** e **Pubblico** - vedi [Visibilità e stato](#visibility-and-status) qui sotto.

![Scheda Generale dell'editor del piano](/static/core/admin/img/help/subscription-plans/edit-form-general-tab.webp)

## Modello di prezzo (scheda Prezzo)

La scheda **Configurazione del prezzo** controlla come è strutturato il prezzo per questo piano:

| Modello di prezzo | Ideale per |
|---------------|----------|
| **Prezzo a livelli** | Offrire opzioni di impegno mensile, trimestrale e annuale con sconti per periodi più lunghi |
| **Prezzo in base alla quantità** | Prezzo per utente o sede dove il totale si adatta alla quantità (es. licenze per team) |
| **Prezzo fisso** | Un unico prezzo fisso senza variazioni |

Per i piani **Prezzo in base alla quantità**, seleziona **Consenti quantità** e imposta la **Quantità minima** (sedie richieste minime) e, se necessario, una **Quantità massima** per limitare il numero di sedie che un sottoscrittore può acquistare.

Preserva tutti i formati markdown, i percorsi delle immagini, i blocchi di codice e i termini tecnici.

![Scheda Prezzi dell'editor dei piani](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)

## Livelli di prezzo (Scheda Livelli e Extra)

I livelli di prezzo definiscono la frequenza di fatturazione e le opzioni di sconto disponibili per i clienti in questo piano. Aggiungili nella card **Livelli di prezzo** nella scheda **Livelli e Extra**, accanto all'editor degli Extra.

Ogni livello ha questi campi:

- **Nome livello** — L'etichetta mostrata ai clienti (es. `Mensile`, `Annuale — Risparmia 20%`). Supporta le traduzioni.
- **Ciclo di fatturazione** — Con quale frequenza il cliente viene addebitato: Giornaliero, Settimanale, Mensile, Trimestrale, Semestrale o Annuale.
- **Intervallo di fatturazione** — Il moltiplicatore per il ciclo di fatturazione. Impostalo su `2` con Mensile per fatturare ogni 2 mesi.
- **Percentuale di sconto** — Lo sconto applicato al prezzo del prodotto per questo livello. Impostalo su `0` per il prezzo pieno, oppure su `20` per concedere il 20% di sconto. Questo sconto si somma a qualsiasi prezzo promozionale sul prodotto stesso.
- **Livello predefinito** — Segna un livello come predefinito per pre-selezionarlo per i clienti quando visualizzano le opzioni di abbonamento.

Lo sconto si applica a partire dal primo ciclo di fatturazione del cliente, non solo ai rinnovi — un livello con uno sconto del 20% addebita il 20% in meno fin dal primo giorno (o dal primo addebito dopo un periodo di prova, se il piano ne ha uno).

### Esempio: piano a livelli con tre opzioni

Per un piano di abbonamento "Coffee Club":

| Nome livello | Ciclo di fatturazione | Sconto |
|-----------|---------------|----------|
| Mensile | Mensile | 0% |
| Trimestrale — Risparmia 10% | Trimestrale | 10% |
| Annuale — Risparmia 20% | Annuale | 20% |

## Extra del piano (Scheda Livelli e Extra)

Gli extra sono aggiuntivi opzionali che gli abbonati possono allegare al loro piano. Aggiungili nella card **Extra**, direttamente sotto Livelli di prezzo nella stessa scheda:

- **Nome extra** — Il nome mostrato ai clienti. Supporta le traduzioni.
- **Descrizione** — Cosa fornisce l'extra.
- **Prezzo** — Costo dell'extra.
- **Frequenza di fatturazione** — Se l'extra viene addebitato **Per ciclo di fatturazione** (ricorrente) o **Una tantum** all'inizio dell'abbonamento.
- **Consenti quantità** — Attiva per consentire ai clienti di acquistare più unità dell'extra.
- **Obbligatorio** — Spunta questa opzione per includere automaticamente l'extra in tutti i nuovi abbonamenti. Gli extra obbligatori non possono essere rimossi dal cliente.

![Scheda Livelli e Extra dell'editor dei piani](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)

## Periodo di prova (Scheda Prezzi)

Un periodo di prova consente ai clienti di provare il tuo abbonamento prima del primo addebito completo. Configuralo nella card **Periodo di prova**, sotto Configurazione prezzi:

- **Periodo di prova (Giorni)** — Numero di giorni di prova gratuiti. Impostalo su `0` per disabilitare le prove. Il massimo è 365 giorni.
- **Prezzo di prova** — Prezzo ridotto facoltativo durante la prova (es. $1 per il primo mese). Lascia vuoto per una prova completamente gratuita.

## Limiti e restrizioni (Scheda Prezzi)

La card **Limiti e restrizioni**, anch'essa nella scheda Prezzi, contiene:

- **Cicli di fatturazione massimi** — Il numero totale di cicli di fatturazione prima che l'abbonamento termini automaticamente. Lascia vuoto per una fatturazione ricorrente illimitata. Utile per piani a rate o abbonamenti a tempo limitato.

**Commissione di attivazione** e **Ordine di ordinamento** non fanno parte di questa card — vengono impostati una sola volta, quando crei per la prima volta il piano tramite il flusso **Crea con Assistente**, e non possono essere modificati dalla schermata di modifica successivamente. Se hai bisogno di regolare uno di questi valori, disattiva il piano e ricrealo con l'assistente anziché modificare quello esistente. Tieni presente che le commissioni di attivazione non vengono ancora addebitate automaticamente al checkout in questa release — considera il campo come riservato per un aggiornamento futuro anziché come un addebito funzionante.

## Politica di disdetta (Scheda Ciclo di vita)

Controlla come i clienti possono disdire il loro abbonamento nella card **Politica di disdetta**:


| Politica | Descrizione |
|--------|-------------|
| **Annulla in qualsiasi momento** | I clienti possono annullare immediatamente in qualsiasi momento |
| **Annulla alla fine del periodo** | L'annullamento ha effetto alla fine del periodo pagato — i clienti mantengono l'accesso fino alla scadenza |
| **Impegno minimo richiesto** | I clienti devono completare un numero minimo di cicli di fatturazione prima di annullare |

Impostazioni aggiuntive:

- **Impegno minimo (Cicli)** — Quando si utilizza la politica di impegno, imposta il numero richiesto di cicli di fatturazione (es. `3` per un minimo di 3 mesi).
- **Periodo di grazia (Giorni)** — Giorni di accesso continuato dopo un fallimento del pagamento prima che l'abbonamento venga sospeso. Imposta su `0` per una sospensione immediata.
- **Periodo di riattivazione (Giorni)** — Giorni dopo l'annullamento durante i quali un cliente può riattivare il proprio abbonamento senza doverlo sottoscrivere da zero.

## Comportamento del cambio piano (Scheda Ciclo di vita)

La scheda **Comportamento del cambio piano**, sotto Politica di annullamento, controlla cosa accade quando i clienti passano da un piano a un altro (upgrade o downgrade):

- **Comportamento di upgrade** — Imposta su **Immediato** (addebita l'importo proporzionale ora) o **Al rinnovo** (cambia alla prossima data di fatturazione).
- **Comportamento di downgrade** — Imposta su **Immediato** (applica un credito alla prossima fattura) o **Al rinnovo** (cambia alla prossima data di fatturazione).

![Scheda Ciclo di vita dell'editor dei piani](/static/core/admin/img/help/subscription-plans/edit-form-lifecycle-tab.webp)

## Scheda Avanzate

La scheda **Avanzate** contiene impostazioni che raramente ti serviranno nella gestione quotidiana:

- **Integrazione con il provider** — Mappa questo piano agli ID di piano/prezzo dei tuoi provider di pagamento (es. `{"stripe": "price_xxx", "paypal": "P-xxx"}`), per gli store che gestiscono gli abbonamenti nativamente tramite il provider anziché tramite il motore di fatturazione di Spwig.
- **Statistiche** — Valori in sola lettura: **Abbonamenti attivi**, **Ricavi totali** e i timestamp **Creato il** / **Aggiornato il** del piano. Questi riflettono la barra delle statistiche in cima alla pagina.

![Scheda Avanzate dell'editor dei piani](/static/core/admin/img/help/subscription-plans/edit-form-advanced-tab.webp)

## Visibilità e stato (Scheda Generale)

- **Attivo** — Deseleziona per disattivare un piano in modo che non possano essere creati nuovi abbonamenti. Gli abbonamenti esistenti non sono interessati.
- **Pubblico** — Deseleziona per nascondere il piano dalle pagine rivolte ai clienti (utile per piani interni o legacy su cui i sottoscrittori esistenti rimangono).

## Suggerimenti

- Utilizza un **periodo di prova** per ridurre l'esitazione — anche una breve prova gratuita di 7 giorni può migliorare significativamente i tassi di conversione sui prodotti in abbonamento.
- Configura **tre livelli di prezzo** (mensile, trimestrale, annuale) con sconti crescenti per incoraggiare gli impegni annuali e migliorare il tuo flusso di cassa.
- Per gli abbonamenti basati su servizi, imposta la **Politica di annullamento** su **Annulla alla fine del periodo** in modo che i clienti mantengano l'accesso per l'intero periodo pagato — questo sembra equo e riduce i chargeback.
- Mantieni il **Periodo di grazia** a 3–7 giorni per i fallimenti di pagamento. Questo dà ai clienti il tempo di aggiornare il proprio metodo di pagamento prima di perdere l'accesso.
- Usa il flag **Obbligatorio** sugli add-on con parsimonia — usalo solo per elementi che sono genuinamente obbligatori (es. un contratto di servizio), non come modo per gonfiare i prezzi.
- Disattiva i piani senza sottoscrittori anziché eliminarli — questo preserva i dati storici per i clienti che in precedenza si erano abbonati.