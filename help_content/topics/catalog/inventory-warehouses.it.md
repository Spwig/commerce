---
title: Inventario e Magazzini
---

Il sistema di magazzino ti consente di gestire l'inventario in più sedi, impostare le priorità di evasione e monitorare i livelli di stock in tempo reale. Vai su **Prodotti > Magazzini** nella barra laterale di amministrazione per gestire le tue sedi di magazzino.

![Elenco dei magazzini](/static/core/admin/img/help/inventory-warehouses/warehouse-list.webp)

## Magazzini

### Elenco dei magazzini

La pagina dei magazzini mostra tutte le tue sedi di inventario come schede con:

- **Nome e codice** — Identificativo del magazzino (es. "Magazzino Principale", codice "MAIN-WH")
- **Regione di vendita** — Assegnazione della regione geografica
- **Badge di stato** — Attivo/inattivo, sede al dettaglio
- **Statistiche** — Prodotti in stock, priorità di evasione, percentuale di buffer di stock
- **Posizione** — Città e paese
- **Ultimo aggiornamento** — Quando i livelli di stock sono stati modificati per l'ultima volta

### Creazione di un magazzino

1. Clicca su **+ Aggiungi Magazzino**
2. Compila le **Informazioni di base**:
   - **Nome** — Etichetta descrittiva (es. "Magazzino US Est")
   - **Codice** — Identificativo breve e univoco (es. "US-EAST") — deve essere univoco tra tutti i magazzini
   - **Regione di vendita** — Assegna a una regione geografica per il routing di evasione
   - **Attivo** — Attiva per includerlo nell'evasione
3. Compila la sezione **Indirizzo** con l'indirizzo completo del magazzino
4. Configura le **Impostazioni di evasione**:
   - **Priorità di evasione** — Numeri più alti = priorità più alta per l'evasione degli ordini
   - **Percentuale di buffer di stock** — Percentuale di stock da riservare come buffer di sicurezza (0–100)
   - **Posizione di spedizione** — Facoltativamente, collega a una sede di ritiro se questo magazzino supporta il ritiro da parte del cliente
5. Configura la **Visualizzazione per il cliente** (facoltativo):
   - **Nome visualizzato** — Etichetta rivolta al cliente (es. "Spedito dall'Australia"). Lascia vuoto per usare il nome del magazzino.
   - **Mostra sul frontend** — Mostra l'origine di questo magazzino ai clienti nelle pagine prodotto
6. Configura **POS / Negozio al dettaglio** (facoltativo):
   - **Sede al dettaglio** — Spunta se questo magazzino funge anche da negozio fisico con terminali POS
   - **Nome visualizzato POS** — Nome breve mostrato nell'interfaccia POS
   - **Gruppo di negozi** — Assegna a un gruppo di negozi POS per l'ereditarietà delle impostazioni
7. Aggiungi le **Informazioni di contatto** se necessario (nome, email, telefono)
8. Clicca su **Salva**

### Priorità di evasione

Quando arriva un ordine, il sistema seleziona il miglior magazzino in base a:

1. **Valore di priorità** — I magazzini con priorità più alta sono preferiti
2. **Disponibilità di stock** — Deve avere stock sufficiente
3. **Corrispondenza della regione** — I magazzini nella regione del cliente sono preferiti

Ad esempio, se hai un magazzino negli USA (priorità 100) e un magazzino nell'UE (priorità 60), gli ordini dagli USA verranno evasi prima dal magazzino degli USA.

### Buffer di stock

Il buffer di stock riserva una percentuale dell'inventario che non verrà venduta online. Questo è utile per:
- Negozi al dettaglio fisici che necessitano di stock in negozio
- Stock di sicurezza per prevenire la vendita eccessiva
- Inventario riservato per ordini all'ingrosso

Un buffer del 10% su 100 unità significa che solo 90 unità sono disponibili per gli ordini online.

## Voci di stock

Le voci di stock rappresentano l'inventario effettivo di un prodotto specifico in un magazzino specifico.

### Visualizzazione dei livelli di stock

1. Clicca sull'**icona di stock** su qualsiasi scheda del magazzino per vedere le sue voci di stock
2. Oppure vai alla scheda **Inventario** di un prodotto per vedere lo stock in tutti i magazzini

Ogni voce di stock mostra:
- **Nome del prodotto** e variante (se applicabile)
- **Disponibile fisicamente** — Inventario fisico totale
- **Allocato** — Quantità riservata per ordini in sospeso
- **Disponibile** — Disponibile fisicamente meno allocato (ciò che può essere venduto)

### Come gli ordini modificano il tuo stock

Spwig mantiene questi numeri in linea con lo stato di ciascun ordine:

| Cosa succede | Disponibile fisicamente | Allocato | Disponibile |
|---|---|---|---|
| Un cliente effettua un ordine | Resta lo stesso | Aumenta | Diminuisce |
| Segni l'ordine come Spedito o Consegnato | Diminuisce | Diminuisce | Resta lo stesso |
| Annulli l'ordine prima della spedizione | Resta lo stesso | Diminuisce | Aumenta |
| Imposti un ordine spedito di nuovo su In lavorazione | Aumenta | Aumenta | Resta lo stesso |

Se annulli un ordine dopo che è stato spedito, i prodotti non vengono rimessi a magazzino.

Aggiungili manualmente quando torneranno e potranno essere nuovamente venduti.

Quando effettui il conteggio del tuo inventario, conta anche i prodotti degli ordini non ancora spediti. Sono ancora **in magazzino**.

### Aggiunta del magazzino

1. Vai a **Prodotti > Oggetti a magazzino** e clicca su **+ Aggiungi oggetto a magazzino**, oppure
2. Apri il modulo di modifica di un prodotto e usa la sezione **Oggetti a magazzino** in fondo
3. Seleziona il **prodotto** e il **magazzino** (e in modo opzionale una **variante** per i prodotti variabili)
4. Inserisci la quantità **in magazzino**
5. Imposta la ** soglia di scorta bassa** — questa soglia per singolo articolo attiva un avviso di scorta bassa
6. Salva

### Movimenti di magazzino

Ogni modifica al magazzino viene registrata come **movimento di magazzino**:

| Tipo di movimento | Descrizione |
|------------------|-------------|
| **Arrivo** | Nuovo magazzino ricevuto dal fornitore |
| **Vendita** | Magazzino sottratto per un ordine completato |
| **Ritorno** | Magazzino reso da un cliente |
| **Aggiustamento** | correzione manuale (differenza nel conteggio) |
| **Trasferimento** | Spostato tra i magazzini |
| **Riserva** | Ritenuto temporaneamente per un carrello attivo |
| **Danni** | Scartato come danneggiato o perso |
| **Conteggio riveduto** | Corretto per corrispondere a un conteggio fisico |

I movimenti di magazzino forniscono un percorso completo di tracciabilità per i cambiamenti del magazzino. Oltre all'azione **Aggiorna i livelli di magazzino**, Spwig offre inoltre azioni in bulk sulla lista degli oggetti a magazzino per trasferire, scartare e ricalcolare il magazzino su molti articoli contemporaneamente — vedi [Azioni in bulk per il magazzino](/help/stock-bulk-actions).

## Tracciamento dell'inventario sui prodotti

### Abilitazione del tracciamento dell'inventario

Nella sezione **Inventario** di un prodotto:

1. Attiva **Traccia l'inventario** per abilitare la gestione del magazzino per questo prodotto
2. Imposta la ** soglia di scorta bassa** — attiva gli avvisi del pannello di controllo quando il magazzino di qualsiasi magazzino scende sotto questo livello
3. Configura **Consenti ordinazioni in ritardo** se si desidera accettare gli ordini quando non è disponibile
4. Impostare in modo opzionale un'**azione per esaurito** per sovrascrivere il comportamento del sito o della categoria per questo prodotto specifico

Dopo aver abilitato il tracciamento, gestisci le quantità effettive del magazzino utilizzando la sezione **Oggetti a magazzino** in fondo al modulo del prodotto, oppure tramite **Prodotti > Oggetti a magazzino**.

### Scorte su più magazzini

Quando il tracciamento dell'inventario è abilitato, la scheda Inventory mostra i livelli di magazzino in tutti i magazzini in una tabella riassuntiva:

- Totale in magazzino in tutti i punti vendita
- Panoramica per magazzino
- Quantità disponibili dopo le riserve e le assegnazioni

## Avvisi di scorte basse

Il sistema monitora automaticamente i livelli di magazzino e ti avvisa quando:
- Un prodotto scende sotto la sua ** soglia di scorta bassa**
- Un prodotto raggiunge **lo stock esaurito**

Gli avvisi di scorte basse appaiono su:
- Il **pannello di controllo del negozio** nella sezione Azioni richieste
- L'elenco dei prodotti con un indicatore visivo

## Suggerimenti

- Inizia con un unico magazzino e aggiungine di più man mano che l'azienda cresce.
- Imposta le priorità di evasione in base alla velocità e al costo della consegna in ogni area.
- Usa buffer di scorta per i punti vendita al dettaglio per garantire la disponibilità del prodotto in negozio.
- Controlla regolarmente i movimenti di magazzino per identificare scompensi o discrepanze.
- Imposta le soglie di scorta bassa in base al tempo necessario per il rifornimento — se servono 2 settimane per rifornire, imposta la soglia per coprire 2 settimane di vendite.
- Abilita il tracciamento dell'inventario prima del lancio per evitare di vendere troppo.