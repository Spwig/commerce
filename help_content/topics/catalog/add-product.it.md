---
title: Aggiunta di un prodotto
---

Questa guida ti illustra come creare un nuovo prodotto nel tuo negozio. Il modulo prodotto è organizzato in sezioni che coprono informazioni di base, media, prezzi, inventario, SEO e altro ancora — in modo da poter compilare tutto in un'unica sessione o tornare in seguito per completare le sezioni.

## Inizio

Dalla barra laterale, vai su **Prodotti > Tutti i prodotti** per visualizzare il catalogo prodotti. Fai clic sul pulsante **+ Aggiungi prodotto** nell'angolo in alto a destra per aprire il modulo di creazione prodotto.

![Pagina elenco prodotti](/static/core/admin/img/help/add-product/product-list-page.webp)

## Informazioni di base

La sezione **Informazioni di base** è dove definisci l'identità principale del tuo prodotto.

![Modulo aggiunta prodotto](/static/core/admin/img/help/add-product/add-product-form.webp)

### Campi obbligatori

- **Nome** — Il nome del prodotto mostrato ai clienti. Fai clic sull'icona del globo per aggiungere traduzioni in altre lingue.
- **Slug** — Versione del nome adatta per URL (generata automaticamente). Personalizzalo se necessario.
- **SKU** — Il tuo codice interno di unità di mantenimento delle scorte.
- **Tipo di prodotto** — Scegli tra: Semplice, Variabile, Digitale, Bundle, Gift Card, Personalizzabile, Configurabile o Prenotazione.
- **Categoria** — Assegna il prodotto a una categoria per l'organizzazione e la navigazione del negozio online.

### Stato e visibilità

Trovato nella sezione **Stato** in fondo al modulo:

- **Stato** — Imposta su **Bozza** durante il lavoro, **Pubblicato** quando è pronto per la vendita, o **Discontinuo** per i prodotti che non offri più.
- **In Evidenza** — Spunta per evidenziare questo prodotto nel tuo negozio online.
- **Prodotto Digitale** — Spunta se questo prodotto include download digitali (file, licenze). Può essere combinato con qualsiasi tipo di prodotto.
- **Nascondi dal negozio online** — Nasconde il prodotto dagli elenchi del catalogo mantenendolo disponibile come opzione del configuratore o componente del bundle.

### Campi facoltativi

- **Marca** — Associa a una marca se applicabile.
- **Tag** — Assegna uno o più tag nella scheda **Tag** più in basso in questa scheda. I tag sono separati dalle Collezioni — sono etichette rapide e libere per organizzare e filtrare i prodotti, anziché un raggruppamento di merchandising. Inizia a digitare per cercare un tag esistente, oppure digita un nuovo nome per crearne uno al volo. Consulta l'argomento di aiuto **Tag prodotto** per creare, rinominare ed eliminare in blocco i tag direttamente.

![La scheda Tag nella scheda Informazioni di base, con due tag applicati nel selettore tag](/static/core/admin/img/help/add-product/tags-card.webp)

### Descrizioni del prodotto

- **Descrizione breve** — Compare negli elenchi e nelle schede prodotto. Tienila breve e accattivante.
- **Descrizione completa** — Descrizione dettagliata del prodotto mostrata nella pagina di dettaglio del prodotto. Usa l'editor di testo ricco per aggiungere formattazione, immagini, video e tabelle.

Entrambi i campi di descrizione supportano la funzione di traduzione — fai clic sull'icona del globo per fornire contenuti in altre lingue.

### Caratteristiche e specifiche

La sezione **Dettagli prodotto** contiene due campi di dati strutturati:

- **Caratteristiche** — Coppie chiave-valore per i punti di forza del prodotto (es. "Autonomia batteria: 20 ore").
- **Specifiche** — Dettagli tecnici per la scheda specifiche nella pagina prodotto (es. "Processore: Intel i7").

## Media

La sezione **Media** ti consente di gestire le immagini del prodotto utilizzando la Libreria Media integrata.

![Scheda Media](/static/core/admin/img/help/add-product/media-tab.webp)

1. Fai clic su **+ Aggiungi immagini dalla Libreria Media** per aprire il selettore media.
2. Seleziona immagini esistenti o caricalne di nuove direttamente.
3. Trascina le immagini per riordinarle — la **prima immagine** diventa l'immagine principale del prodotto mostrata negli elenchi e nelle schede.

Il campo **Tipo di galleria**, nella scheda **Impostazioni galleria** sotto l'elenco delle immagini, controlla come le immagini vengono visualizzate nel negozio online: Galleria standard, Carosello, Layout a griglia, Galleria con zoom o Vista 360°.

## Prezzi

Imposta i prezzi del tuo prodotto e configura le vendite.

![Scheda Prezzi](/static/core/admin/img/help/add-product/pricing-tab.webp)

### Prezzo regolare

- **Prezzo regolare** — Il prezzo al dettaglio standard che i clienti vedranno.

La valuta è impostata insieme all'importo del prezzo.
- **Costo** — Il costo del prodotto, utilizzato per i calcoli del profitto.

Questo valore non viene mai mostrato ai clienti.

### Impostazioni di vendita

Configura gli sconti temporanei:

- **Tipo di vendita** — Scegli tra: Nessuna vendita, Prezzo di vendita fisso, Sconto fisso o Sconto percentuale.
- **Valore di vendita** — L'importo o la percentuale dello sconto.
- **Data inizio vendita / Data fine vendita** — Pianifica quando la vendita viene attivata e scade. Lascia vuoto per un inizio immediato o per non avere una data di fine.

### Prezzi multi-valuta

Se la multi-valuta è abilitata nel tuo negozio, appare un campo **Strategia di prezzo**:

- **Prezzi dinamici** — I prezzi nelle altre valute vengono calcolati automaticamente utilizzando i tassi di cambio configurati.
- **Prezzi fissi** — Imposta un prezzo specifico per ciascuna valuta in modo indipendente utilizzando la sezione **Prezzi multi-valuta** che appare di seguito.

## Inventario

Gestisci i livelli di stock, il comportamento di spedizione e gli attributi dei prodotti fisici.

![Scheda Inventario](/static/core/admin/img/help/add-product/inventory-tab.webp)

### Gestione dello stock

- **Traccia inventario** — Abilita per tracciare le quantità di stock (abilitato per impostazione predefinita).
- **Soglia di stock basso** — Ricevi avvisi quando lo stock scende sotto questo numero (predefinito: 5).
- **Consenti ordini in arretrato** — Abilita per accettare ordini anche quando il prodotto è esaurito. I nuovi prodotti partono con il valore **Consenti ordini in arretrato per impostazione predefinita** da **Impostazioni > Impostazioni negozio > Commercio**, ma puoi sovrascriverlo per prodotto qui in qualsiasi momento.
- **Azione per esaurimento stock** — Sovrascrivi il comportamento a livello di sito o di categoria quando questo prodotto si esaurisce: nascondilo, mostralo come non disponibile, mostra un pulsante "Avvisami" o consenti ordini in arretrato.

Le quantità di stock sono gestite per magazzino. Dopo aver salvato il prodotto, usa la sezione **Articoli di stock** in fondo al modulo (o vai a **Prodotti > Articoli di stock**) per impostare le quantità in ciascuna posizione di magazzino.

### Attributi fisici

Inserisci il peso (kg) e le dimensioni (lunghezza, larghezza, altezza in cm) del prodotto per calcoli di spedizione accurati.

### Spedizione

- **Richiede spedizione** — Se questo prodotto deve essere spedito al cliente. Attivato per impostazione predefinita per i prodotti fisici; il tuo negozio e il checkout lo usano per decidere se raccogliere un indirizzo di spedizione e calcolare il costo di spedizione per l'ordine. Spwig lo disattiva automaticamente per i prodotti Digitali, Prenotazioni e Biglietti regalo, poiché non vengono mai spediti — non devi (e non puoi) riattivarlo per questi tipi di prodotto. Lascialo selezionato per un prodotto fisico che potrebbe sembrare digitale, come un biglietto regalo stampato che viene spedito in una scatola.
- **Pacchetto di spedizione preferito** — Facoltativamente, scegli uno dei tuoi pacchetti di spedizione configurati. Quando impostato, le dimensioni del pacchetto stesso vengono utilizzate per i calcoli delle tariffe di spedizione invece del peso e delle dimensioni di questo prodotto sopra — utile quando un prodotto viene sempre spedito nella stessa scatola o busta standard. Lascialo vuoto per utilizzare gli attributi fisici del prodotto. Gestisci i pacchetti disponibili sotto **Spedizione > Pacchetti**.

### Pre-ordine

Usa la scheda **Pre-ordine** per vendere un prodotto prima che abbia stock — utile per imminenti lanci per cui vuoi iniziare ad accettare ordini prima del lancio:

- **È pre-ordine** — Abilita per consentire ai clienti di acquistare questo prodotto anche quando è esaurito.
- **Data di rilascio pre-ordine** — La data di disponibilità prevista, mostrata ai clienti.
- **Messaggio pre-ordine** — Un breve messaggio personalizzato mostrato ai clienti, fino a 200 caratteri (es. "Spedizione marzo 2026").

### Identificatori del prodotto

Codici prodotto standard per elenchi di marketplace e sistemi di inventario:

- **GTIN** — Global Trade Item Number
- **EAN** — European Article Number
- **UPC** — Universal Product Code (US)
- **ISBN** — Per libri
- **ASIN** — Identificatore Amazon
- **MPN** — Manufacturer Part Number

### Spedizione internazionale / dogana

Obbligatorio per le spedizioni internazionali (espandi la sezione **Spedizione internazionale / Dogana**):

- **Codice HS** — Codice di classificazione del Sistema Armonizzato
- **Paese di Origine** — Luogo in cui il prodotto è fabbricato
- **Prezzo Unitario Doganale** — Valore dichiarato per unità per le dogane
- **Numero Licenza di Esportazione** — Richiesto solo per articoli controllati o soggetti a restrizioni
- **Scadenza Licenza di Esportazione** — Data di scadenza della licenza di esportazione

## SEO

Ottimizza la visibilità del tuo prodotto nei motori di ricerca.

![Scheda SEO](/static/core/admin/img/help/add-product/seo-tab.webp)

- **Meta Title** — Il titolo visualizzato nei risultati dei motori di ricerca. Fai clic sull'icona del globo per tradurre.
- **Meta Description** — Una breve descrizione per i risultati di ricerca (max 160 caratteri). Fai clic sull'icona del globo per tradurre.
- **Generazione automatica SEO** — Seleziona per generare automaticamente i contenuti SEO quando il prodotto viene salvato.

Un'**Anteprima Risultato di Ricerca** in tempo reale mostra esattamente come il tuo prodotto apparirà nei risultati di ricerca di Google.

## Impostazioni pagina prodotto

Nella scheda **Avanzate**, la scheda **Impostazioni Pagina Prodotto** ti consente di controllare l'aspetto della pagina del negozio per questo prodotto:

- **Template Pagina** — Sovrascrive il layout predefinito della pagina prodotto del sito per questo singolo prodotto: Classico, Larghezza Intera, Focus Galleria o Digitale. Lascialo impostato su **Usa Predefinito Sito** per ereditare il layout specificato dalle tue impostazioni di Design — la maggior parte dei prodotti dovrebbe rimanere sul predefinito in modo che le modifiche al template lì applicate vengano applicate automaticamente.
- **Mostra Prodotti Correlati** — Visualizza i prodotti correlati in fondo alla pagina.
- **Mostra Recensioni** — Visualizza le recensioni dei clienti.
- **Mostra Specifiche** — Visualizza la scheda delle specifiche.

Il campo **Tipo di Galleria** — che controlla come vengono visualizzate le immagini del prodotto (Galleria Standard, Carosello, Layout a Griglia, Galleria con Zoom o Vista 360°) — viene impostato separatamente, nella scheda **Media**.

![Scheda Avanzate che mostra la scheda Impostazioni Pagina Prodotto con un menu a discesa Template Pagina e la scheda Dettagli Tecnici sottostante](/static/core/admin/img/help/add-product/advanced-tab.webp)

## Canale di vendita

Il campo **Canale di Vendita** (nella sezione Stato) controlla dove il prodotto può essere venduto:

- **Tutti i Canali** — Disponibile online e in negozio (POS).
- **Solo Online** — Non disponibile tramite terminali POS.
- **Solo in Negozio** — Non elencato online; disponibile solo nel tuo negozio fisico.

È disponibile anche un campo **Codice a Barre** per la scansione dei codici a barre POS.

## Salvataggio del prodotto

Quando sei pronto, usa i pulsanti di salvataggio nell'angolo in alto a destra. Il tuo prodotto sarà visibile nel negozio una volta impostato lo stato su **Pubblicato**.

## Suggerimenti

- Inizia con lo stato **Bozza** in modo da poter perfezionare il prodotto prima che i clienti lo vedano.
- Carica più immagini — i prodotti con diverse foto convertono meglio.
- Compila i campi **SEO** per migliorare la ricercabilità nei motori di ricerca.
- Usa **Categorie**, **Marchi** e **Tag** per aiutare i clienti a navigare nel tuo catalogo.
- Per i prodotti variabili (ad es., diverse taglie o colori), scegli il tipo **Prodotto Variabile** e aggiungi le varianti dopo il salvataggio.
- Usa **Caratteristiche** e **Specifiche** per aggiungere dati strutturati del prodotto che vengono visualizzati in schede dedicate sulla pagina del prodotto.
- Se **Richiede Spedizione** non rimane selezionato, controlla il **Tipo di Prodotto** — Spwig disattiva automaticamente la spedizione per i prodotti Digitali, Prenotazioni e Biglietti Regalo, poiché nessuno di questi viene spedito fisicamente.
- Imposta un **Pacchetto di Spedizione Preferito** per i prodotti che vengono sempre spediti nella stessa scatola — ti evita di dover mantenere il peso e le dimensioni di quel prodotto in sincronia con la scatola che usi effettivamente.