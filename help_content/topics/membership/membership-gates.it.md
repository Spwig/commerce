---
title: Restrizioni riservate ai membri
---

Una restrizione (gate) controlla ciò che un non membro può vedere o fare su un prodotto specifico, indipendentemente dal prezzo. Utilizza una restrizione quando desideri che un prodotto sia riservato ai membri — che ciò significhi nasconderne il prezzo, bloccare il pulsante di acquisto o nascondere completamente il prodotto.

## Le tre modalità di restrizione

Accedi a **Membership > Product Gates**, trova (o aggiungi) il prodotto che desideri limitare e scegli una **modalità riservata ai membri**:

| Modalità | Cosa vede un non membro |
|---|---|
| **Aperto a tutti** | Nessuna restrizione — il valore predefinito per ogni prodotto |
| **Nascondi prezzo ai non membri** | La pagina del prodotto e gli elenchi mostrano il prodotto, ma il prezzo è nascosto finché il cliente non è un membro idoneo |
| **Mostra prezzo, blocca acquisto ai non membri** | Il prezzo è visibile, ma l'aggiunta al carrello e il checkout sono bloccati per i non membri |
| **Nascondi completamente il prodotto ai non membri** | Il prodotto non appare in alcun luogo in cui un non membro potrebbe vederlo — elenchi, ricerca o link diretto |

Facoltativamente, imposta un **Livello richiesto** — lascialo vuoto per far passare *qualsiasi* membro attivo attraverso la restrizione, oppure scegli un livello specifico (ad esempio solo VIP) in modo che gli altri membri vengano trattati allo stesso modo dei non membri per questo singolo prodotto.

## Scelta della modalità: il compromesso SEO

**Nascondi prezzo** e **Mostra prezzo, blocca acquisto** mantengono entrambi il prodotto ricercabile — viene indicizzato dai motori di ricerca, appare nel tuo sitemap e nei feed dei prodotti e può generare traffico organico e interesse "anteprima" anche da parte di persone che non sono ancora membri. Questa è di solito la scelta migliore se desideri che l'esclusività stessa faccia parte del tuo marketing.

**Nascondi completamente il prodotto** rimuove il prodotto dagli elenchi del negozio, dalla ricerca e (poiché non viene renderizzato per i visitatori anonimi) di fatto anche dall'indicizzazione dei motori di ricerca. Scegli questa opzione solo quando un prodotto non dovrebbe essere davvero ricercabile dal pubblico — ad esempio, un catalogo commerciale interno o una linea di prodotti sotto embargo fino al lancio.

Se non sei sicuro, inizia con **Nascondi prezzo** o **Mostra prezzo, blocca acquisto** — puoi sempre stringere le maglie con **Nascondi completamente** in seguito, ma recuperare la visibilità persa nella ricerca dopo aver nascosto un prodotto è più lento.

## Impostazione predefinita per tutto il negozio

Di default, ogni prodotto è **Aperto a tutti**. Per rendere *l'intero negozio* riservato ai membri in un unico posto, imposta la **Modalità riservata ai membri per tutto il negozio** sotto **Site Settings > E-Commerce** (facoltativamente abbinandola a un **Livello richiesto per tutto il negozio**). Ogni prodotto eredita quindi quella restrizione — tranne i prodotti che hanno la propria restrizione, che sovrascrive sempre l'impostazione predefinita del negozio (incluso il reimpostare un singolo prodotto su **Aperto a tutti**).

## Come funziona l'idoneità

Un visitatore è "idoneo" per una restrizione quando possiede un'iscrizione attiva (vedi [Panoramica Membership](membership-overview) per ciò che conta come attivo) e, se la restrizione specifica un **Livello richiesto**, la sua iscrizione è in quel livello esatto. Un visitatore idoneo vede il prodotto esattamente come un prodotto senza restrizioni — prezzo completo, completamente acquistabile, completamente visibile.

## Esempio: Lancio con accesso anticipato

**Scenario:** Una nuova linea di prodotti dovrebbe essere visibile e acquistabile solo dal tuo livello VIP per le prime due settimane.

1. Pubblica il prodotto come di consueto.
2. Vai a **Membership > Product Gates**, seleziona il prodotto e imposta la **Modalità riservata ai membri** su **Nascondi completamente il prodotto ai non membri**.
3. Imposta il **Livello richiesto** su `VIP`.
4. Dopo la fine della finestra di accesso anticipato, cambia la modalità di nuovo su **Aperto a tutti** per renderlo disponibile in tutto il negozio.

## Suggerimenti

- Un cancello è indipendente dalla [Prezzo Riservato ai Soci](member-pricing) — puoi applicare un blocco alla visibilità di un prodotto senza dargli necessariamente uno sconto per soci, e viceversa.
- Se un prodotto deve rimanere completamente visibile ma deve comunque garantire ai soci un prezzo inferiore, non hai bisogno di un blocco affatto — il Prezzo Riservato ai Soci gestisce questa situazione da solo.
- Unisci la **Tassa richiesta** con il tuo livello più alto per creare un vero e proprio insieme "riservato ai VIP", diverso dai livelli inferiori che ricevono solo uno sconto.
- Controlla periodicamente i prodotti con blocco — un prodotto lasciato su **Nascondi completamente** dopo la fine della finestra promozionale diventa invisibile ai clienti che potrebbero volerlo guardare.
- I blocchi si applicano singolarmente ai prodotti, non alle categorie — per bloccare un'intera categoria, applica la stessa modalità a ciascun prodotto in essa.