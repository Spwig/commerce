---
title: Creazione di programmi di affiliazione
---

I programmi di affiliazione definiscono come i tuoi partner guadagnano commissioni quando inviano clienti al tuo negozio. Ogni programma ha la sua struttura di commissione, regole di tracciamento e soglie di pagamento. Puoi creare più programmi per servire diversi segmenti di affiliazione - ad esempio, influencer, creatori di contenuti o partner di riferimento di grandi quantità.

![Elenchi di programmi](/static/core/admin/img/help/creating-affiliate-programs/programs-list.webp)

## Componenti del programma

Ogni programma di affiliazione include:

- **Nome e descrizione** - Identifica il programma e spiega ai partner
- **Struttura della commissione** - Quanto guadagnano i partner per vendita (percentuale o importo fisso)
- **Durata del cookie** - Per quanto tempo il tracciamento del riferimento rimane attivo dopo un clic (1-365 giorni)
- **Approvazione automatica** - Se i nuovi partner si iscrivono automaticamente o richiedono una revisione manuale
- **Soglia di pagamento minima** - Quanto devono guadagnare i partner prima di richiedere un pagamento
- **Stato** - Attivo, in pausa o archiviato

## Tipi di commissione

Scegli tra due modelli di commissione quando crei il tuo programma:

| Tipo | Come funziona | Quando utilizzarlo | Calcolo esempio |
|------|----------------|------------------|------------------|
| **Percentuale** | Il partner guadagna una percentuale di quanto ha pagato il cliente per i prodotti, dopo tutti gli sconti | Ricompense scalabili che crescono con il valore dell'ordine | 10% dell'ordine da $150 = $15 di commissione |
| **Importo fisso** | Il partner guadagna un importo fisso per vendita | Costi prevedibili; ideale per prodotti ad alto volume e basso margine | $25 per vendita, indipendentemente dal valore dell'ordine |

**Commissioni in percentuale** si evolvono naturalmente - i partner guadagnano di più quando inviano clienti con alto valore. Questo allinea gli incentivi con i tuoi e costituisce il modello più comune (tipicamente 5-15%);

La percentuale viene calcolata sul valore della vendita, non sul prezzo di listino: dopo i prezzi di vendita, i prezzi per i membri e i buoni, e senza spese di spedizione, tasse e buoni regalo nell'ordine. Ad esempio, un cliente acquista prodotti per $150 con un buono del 50%. Una commissione del 10% corrisponderà a $7,50. Pagare con un buono regalo o credito negozio non cambia la commissione.

**Commissioni fisse** funzionano bene per servizi, sottoscrizioni o programmi di riferimento di grandi quantità in cui si desidera costi prevedibili per vendita. Sono facili da capire e budgetare, ma potrebbero non compensare adeguatamente i partner che portano ordini di grandi dimensioni.

## Creazione di un programma

Vai a **Marketing > Programmi di affiliazione** e clicca su **+ Aggiungi programma**.

### Configurazione passo dopo passo

1. **Nome del programma**
   Inserisci un nome descrittivo visibile ai partner (es. "Programma Partner" o "Livello Influencer").

2. **Slug**
   Un identificatore amichevole per le URL generato automaticamente dal nome. Utilizzato in URL e riferimenti interni. Puoi personalizzarlo se necessario.

3. **Descrizione**
   Testo opzionale che spiega i benefici e le condizioni del programma. I partner lo vedranno quando esaminano i programmi a cui possono iscriversi.

4. **Tipo di commissione**
   Seleziona **Percentuale** o **Importo fisso**.

5. **Valore della commissione**
   - Per la percentuale: Inserisci un valore tra 0 e 100 (es. `10` per il 10%)
   - Per l'importo fisso: Inserisci l'importo dollaro per vendita (es. `25.00` per $25)

6. **Giorni della durata del cookie**
   Quanti giorni rimane attivo il cookie di tracciamento (1-365). Vedi la sezione seguente per i consigli.

7. **Approvazione automatica dei partner**
   - **Spuntato** - I nuovi partner si iscrivono automaticamente
   - **Non spuntato** - Approvi manualmente ogni domanda

8. **Pagamento minimo**
   Il saldo minimo che deve accumulare un partner prima di richiedere un pagamento (es. `50.00` per $50).

9. **Stato**
   Imposta su **Attivo** per accettare nuovi partner e tracciare i riferimenti.

10. **Salva** il programma.

## Spiegazione della durata del cookie

La durata del cookie determina per quanto tempo Spwig ricorda che un cliente ha cliccato sul collegamento di un partner.

### Come funziona

1.
Un cliente clicca sul collegamento di un partner
2.
Spwig imposta un cookie di tracciamento nel browser del cliente
3.
Se il cliente completa un acquisto **all'interno della durata del cookie**, l'ordine viene attribuito al partner
4.

Se il cookie scade prima dell'acquisto, l'affiliato non guadagna alcuna commissione

### Scelta della Durata

| Durata | Caso d'uso | Scenario Tipico |
|----------|----------|------------------|
| **1–7 giorni** | Acquisti d'impulso, vendite flash | Beni di consumo rapido, offerte a tempo limitato |
| **30 giorni** | E-commerce standard | Commercio al dettaglio online generale, raccomandazione predefinita |
| **60–90 giorni** | Acquisti ponderati | Articoli di fascia alta, B2B, servizi |
| **180+ giorni** | Cicli di vendita lunghi | Software aziendale, abbonamenti, beni di lusso |

**Lo standard del settore è di 30 giorni.** Questo bilancia l'attribuzione equa per gli affiliati con i limiti pratici di tracciamento. Durate più brevi favoriscono i clienti che convertono rapidamente; durate più lunghe danno ai clienti il tempo di fare ricerche e tornare per completare l'acquisto.

### Nota Tecnica

La durata del cookie influisce solo sull'**attribuzione**. Le commissioni approvate rimangono valide indefinitamente — la durata del cookie determina semplicemente se un ordine viene accreditato all'affiliato in primo luogo.

## Impostazioni di Approvazione Automatica

L'impostazione di approvazione automatica controlla se le nuove richieste di affiliazione richiedono una revisione manuale.

### Quando Attivare l'Approvazione Automatica

- **Programmi pubblici** — Si desidera far crescere rapidamente la base di affiliati senza colli di bottiglia
- **Prodotti a basso rischio** — Il rischio di frode o per il marchio è minimo
- **Programmi ad alto volume** — Ci si aspetta molte richieste e non è possibile revisionarle manualmente una per una

### Quando Richiedere una Revisione Manuale

- **Programmi solo su invito** — Si accettano solo partner pre-selezionati
- **Programmi premium** — Tassi di commissione elevati o vantaggi esclusivi
- **Prodotti sensibili al marchio** — È necessario garantire che gli affiliati siano in linea con i valori del proprio marchio
- **Prevenzione delle frodi** — Si desidera screening per individuare account sospetti

### Considerazioni sulla Sicurezza

La revisione manuale degli affiliati aiuta a prevenire:
- Schemi di auto-riferimento (affiliati che creano account falsi per guadagnare commissioni)
- Violazioni dei marchi (affiliati che fanno offerte sui termini del proprio marchio nella ricerca a pagamento)
- Disallineamento del marchio (affiliati che promuovono i propri prodotti in contesti inappropriati)

Per la maggior parte degli store, iniziare con l'**approvazione manuale** è più sicuro. È sempre possibile attivare l'approvazione automatica in seguito, una volta stabiliti modelli di fiducia.

## Soglia Minima di Pagamento

La soglia minima di pagamento impedisce che i costi amministrativi derivanti dall'elaborazione di molti piccoli pagamenti diventino eccessivi.

### Perché Impostare un Minimo

- **Riduce le commissioni di transazione** — I processori di pagamento addebitano per transazione, quindi raggruppare i pagamenti fa risparmiare denaro
- **Semplifica la contabilità** — Meno eventi di pagamento significano meno lavoro di riconciliazione
- **Standard del settore** — La maggior parte dei programmi di affiliazione ha minimi ($25–$100)

### Soglie Tipiche

| Soglia | Caso d'uso |
|-----------|----------|
| **$25–$50** | Programmi ad alto volume in cui gli affiliati raggiungono il minimo rapidamente |
| **$50–$100** | Soglia standard per la maggior parte dei programmi |
| **$100–$200** | Programmi premium o pagamenti internazionali con elevate commissioni di elaborazione |

### Bilanciare la Soddisfazione degli Affiliati

Impostare la soglia **troppo alta** frustra gli affiliati che potrebbero aspettare mesi per ricevere il loro primo pagamento. Impostarla **troppo bassa** crea un onere amministrativo e erode i margini a causa delle commissioni.

**Raccomandazione:** Iniziare a $50. Questo è abbastanza basso da permettere agli affiliati attivi di raggiungerlo entro le prime vendite, ma abbastanza alto da raggruppare i pagamenti in modo efficiente.

### Nessun Massimo

Non esiste un saldo massimo — gli affiliati possono accumulare guadagni indefinitamente prima di richiedere un pagamento. Alcuni affiliati preferiscono raggruppare le proprie richieste trimestralmente o annualmente per la pianificazione fiscale.

## Gestione dello Stato del Programma

I programmi possono essere in uno di tre stati:

| Status | Descrizione | Comportamento |
|--------|-------------|----------|
| **Attivo** | Il programma è in esecuzione | Accetta nuovi affiliati, traccia le referenze, calcola le commissioni |
| **In sospeso** | Disattivato temporaneamente | Gli affiliati esistenti rimangono, ma non ci sono nuovi iscrizioni; i cookie di referenza esistenti funzionano ancora |
| **Archiviato** | Chiusura definitiva | Nessun nuovo affiliato, nessuna tracciatura di nuove referenze; i dati storici vengono conservati per i report |

### Quando sospendere un programma

- Stai modificando i tassi di commissione o i termini
- Sei al di sopra del budget per i pagamenti agli affiliati in questo trimestre
- Stai testando una nuova struttura del programma e vuoi impedire ai nuovi affiliati di iscriversi a quello vecchio

I programmi sospesi mantengono comunque i cookie di tracciamento esistenti e le commissioni in sospeso - semplicemente non permetti nuovi affiliati di iscriversi.

### Quando archiviare un programma

- Hai sostituito il programma con una nuova struttura
- Il programma era a tempo (es. campagna stagionale)
- Stai semplificando più programmi in uno

I programmi archiviati rimangono nel database per i report storici ma vengono rimossi dalle visualizzazioni di gestione attiva.

## Esempi di programmi

### Esempio 1: Programma per influencer (Percentuale)

| Campo | Valore |
|-------|-------|
| Nome | Programma per influencer |
| Tipo di commissione | Percentuale |
| Valore della commissione | 10 |
| Giorni della durata del cookie | 30 |
| Approvazione automatica | Non selezionata (approvazione manuale) |
| Pagamento minimo | 50.00 |
| Stato | Attivo |

**Caso d'uso:** Ricercare influencer su social media e creatori di contenuti. La commissione del 10% si adatta al valore dell'ordine, premiando gli affiliati che attraggono clienti con spesa elevata. L'approvazione manuale garantisce che tu verifichi l'audience di ogni influencer e l'allineamento con il marchio.

### Esempio 2: Programma di referral a pacchi (Importo fisso)

| Campo | Valore |
|-------|-------|
| Nome | Programma per partner di referral |
| Tipo di commissione | Importo fisso |
| Valore della commissione | 25.00 |
| Giorni della durata del cookie | 7 |
| Approvazione automatica | Selezionata |
| Pagamento minimo | 100.00 |
| Stato | Attivo |

**Caso d'uso:** Collaborare con siti di offerte, aggregatori di coupon e reti di referral che portano un alto volume. La commissione fissa di $25 mantiene i costi prevedibili e la breve durata del cookie (7 giorni) mira a convertitori veloci. Abilitare l'approvazione automatica poiché questi partner di solito si servono da soli.

### Esempio 3: Partner premium (Alta percentuale)

| Campo | Valore |
|-------|-------|
| Nome | Livello Partner Premium |
| Tipo di commissione | Percentuale |
| Valore della commissione | 15 |
| Giorni della durata del cookie | 90 |
| Approvazione automatica | Non selezionata |
| Pagamento minimo | 200.00 |
| Stato | Attivo |

**Caso d'uso:** Programma esclusivo per affiliati con alte prestazioni o partner strategici. Una commissione più alta (15%) premia il loro traffico di qualità, e la durata del cookie di 90 giorni accompagna cicli di considerazione più lunghi. Solo approvazione manuale - si tratta di un livello accesso riservato.

## Suggerimenti

- Inizia con una **commissione a percentuale** (5-15%) per la maggior parte dei programmi - è più facile da spiegare agli affiliati e si adatta naturalmente al valore dell'ordine.
- Usa una **durata del cookie di 30 giorni** come base - è lo standard dell'industria e equilibra l'attribuzione equa con i limiti pratici di tracciatura.
- Attiva l'**approvazione manuale** all'inizio per verificare gli affiliati, quindi passa all'approvazione automatica una volta stabiliti i modelli di fiducia e i controlli sulle frodi.
- Imposta il tuo **pagamento minimo** a $50-$100 per equilibrare la soddisfazione degli affiliati (non troppo alto da raggiungere) con l'efficienza amministrativa (non troppe piccole spese).
- Crea **programmi separati** per diversi segmenti di affiliati (influencer, siti di contenuti, aggregatori di offerte) in modo da poter tracciare le prestazioni e regolare le commissioni in modo indipendente.
- Monitora regolarmente il **pannello di analisi** per individuare gli affiliati con alte prestazioni e regolare i tassi di commissione per mantenere i partner di punta.