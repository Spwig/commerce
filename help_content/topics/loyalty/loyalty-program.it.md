---
title: Programma Fedeltà
---

Il Programma Fedeltà ti consente di premiare i clienti per gli acquisti e l'interazione con un sistema basato su punti. I clienti guadagnano punti, avanzano di livello e riscattano premi. Vai su **Marketing > Programma Fedeltà** nella barra laterale di amministrazione.

![Dashboard fedeltà](/static/core/admin/img/help/loyalty-program/loyalty-dashboard.webp)

## Dashboard Fedeltà

La dashboard fornisce una panoramica completa del tuo programma fedeltà:

### Metriche Principali

- **Totale Membri** — Totale dei clienti iscritti
- **Membri Attivi (30g)** — Membri che hanno guadagnato o riscattato punti negli ultimi 30 giorni
- **Punti Non Riscattati** — Totale dei punti non riscattati tra tutti i membri
- **Tasso di Riscatto** — Percentuale dei punti guadagnati che sono stati riscattati
- **Punti Guadagnati (30g)** — Punti guadagnati negli ultimi 30 giorni
- **Punti Riscattati (30g)** — Punti riscattati negli ultimi 30 giorni
- **Punti Medi/Membro** — Saldo medio dei punti per membro
- **Regole Attive** — Numero di regole di guadagno attualmente attive

### Azioni Rapide

La dashboard dispone di schede scorciatoia per gestire tutti gli aspetti del programma:
- **Membri** — Visualizza e gestisci i membri fedeltà
- **Livelli** — Configura i livelli di membership
- **Premi** — Configura il catalogo dei premi
- **Riscatti** — Visualizza la cronologia dei riscatti
- **Regole** — Configura come vengono guadagnati i punti
- **Badge** — Gestisci i badge di raggiungimento
- **Campagne** — Esegui campagne fedeltà speciali
- **Segmenti** — Crea segmenti di membri per il targeting

### Grafici e Analisi

- **Tendenza Iscrizioni Membri** — Nuove iscrizioni di membri nel tempo
- **Punti Guadagnati vs Riscattati** — Monitora l'equilibrio del flusso dei punti
- **Distribuzione Livelli** — Visualizza come i membri sono distribuiti tra i livelli

## Configurazione del Programma

### Passaggio 1: Crea i Livelli

I livelli definiscono i gradi di membership con benefici crescenti:

1. Vai su **Fedeltà > Livelli**
2. Crea livelli come Bronzo, Argento, Oro, Platino
3. Per ogni livello, imposta:
   - **Nome** — Nome visualizzato del livello
   - **Rango** — Ordine di ordinamento (rango inferiore = livello inferiore, es. Bronzo = 1, Argento = 2)
   - **Colore** — Colore di accento visivo visualizzato sui badge dei membri
   - **Punti Minimi Guadagnati** — Punti guadagnati nella vita per qualificarsi per questo livello
   - **Spesa Minima** — Importo totale speso per qualificarsi per questo livello
   - **Ordini Minimi** — Numero di ordini per qualificarsi per questo livello
   - **Moltiplicatore Punti** — Tasso di guadagno bonus per i membri in questo livello (es. 2.0 = 2x punti)

Un membro si qualifica per un livello se viene soddisfatto **almeno uno** dei tre soglie. Puoi usare una sola soglia o combinarne tutte e tre.

### Passaggio 2: Configura le Regole di Guadagno

Le regole definiscono come i clienti guadagnano punti:

1. Vai su **Fedeltà > Regole**
2. Crea regole utilizzando uno dei quattro tipi di regola:

| Tipo di Regola | Descrizione | Esempio |
|-----------|-------------|---------|
| **Spesa** | Punti per importo speso | 1 punto per $1 |
| **Articolo** | Punti per articolo acquistato | 50 punti per prodotto in una categoria specifica |
| **Azione** | Punti per un'azione specifica | 200 punti per l'iscrizione |
| **Evento** | Punti per un evento del calendario | Punti bonus per il compleanno |

3. Configura le impostazioni aggiuntive della regola:
   - **Ambito / Filtri di Ambito** — Limita la regola a prodotti, categorie o livelli di clienti specifici
   - **Importo Ordine Minimo** — Valore minimo del carrello affinché la regola si applichi
   - **Livelli Consentiti** — Restringe la regola a livelli di membership specifici
   - **È Esclusiva** — Quando abilitata, questa regola non può essere combinata con altre regole
   - **Giorni Punti in Attesa** — Numero di giorni prima che i punti guadagnati diventino disponibili (utile per tenere conto delle finestre di reso)
   - **Giorni Scadenza Punti** — Numero di giorni dopo il guadagno prima che i punti scadano (lascia vuoto per nessuna scadenza)
   - **Data Inizio / Fine** — Restringe la regola a un intervallo di date

### Passaggio 3: Configura i Premi

I premi sono ciò per cui i clienti possono riscattare i loro punti:

1. Vai su **Fedeltà > Premi**
2. Crea premi come:
   - **Coupon Sconto $5** — 500 punti
   - **Spedizione Gratuita** — 300 punti
   - **Sconto 10%** — 1000 punti

> **Le ricompense con codice sconto non possono essere riscattate in questo momento.** Una ricompensa con **Tipo di ricompensa** impostato su **Codice sconto** — come gli esempi sopra di Coupon da $5 o Sconto del 10% — attualmente non riesce a essere riscattata.

Il membro vede un errore chiaro e i suoi punti vengono automaticamente restituiti al suo saldo, quindi nulla viene perso, ma la ricompensa non è ancora utilizzabile.

Questa è una correzione deliberata: in precedenza il riscatto segnalava il successo mentre sottraeva silenziosamente i punti senza emettere nulla.

Se i membri segnalano che un riscatto "non funziona", è questo il motivo — non un nuovo problema.

Le ricompense con sconto riprenderanno a funzionare in un prossimo rilascio.

Questo non influisce sulle ricompense di Spedizione Gratuita, Prodotto Gratuito o Esperienza/Privilegio.

### Passo 4: Creare Badge (Facoltativo)

I badge riconoscono i traguardi dei clienti:

1. Vai a **Fedeltà > Badge**
2. Crea badge per i traguardi:
   - **Primo Acquisto** — Concesso dopo il primo ordine
   - **Grande Spender** — Concesso dopo aver speso $500 o più
   - **Cliente Fedele** — Concesso dopo 10 ordini

I badge possono includere premi di punti bonus quando vengono ottenuti.

## Gestione dei Membri

### Elenco Membri

Visualizza tutti i membri fedeltà con i loro:
- Livello e stato attuali
- Saldo punti
- Data di iscrizione
- Attività recente

### Migliori Guadagnatori di Punti

La dashboard evidenzia i tuoi membri più attivi con una classifica che mostra posizione, nome, livello e punti guadagnati nel periodo.

### Transazioni Recenti

Un registro delle transazioni mostra tutte le attività recenti sui punti. I tipi di transazione includono:

| Tipo | Significato |
|------|---------|
| **Guadagno** | Punti accreditati da un acquisto qualificante o da una regola |
| **Riscatto** | Punti spesi per una ricompensa |
| **Bonus** | Punti extra da un badge, una campagna o un premio manuale |
| **Regolamento** | Correzione manuale dei punti effettuata da un membro dello staff |
| **Revoca** | Punti rimossi (ad es., dopo l'annullamento di un ordine) |
| **Scadenza** | Punti che hanno superato la data di scadenza |

### Regolamenti Manuali dei Punti

Puoi aggiungere o detrarre manualmente punti per qualsiasi membro:

1. Apri la pagina di dettaglio del membro
2. Clicca su **Regola Punti**
3. Inserisci l'importo dei punti (positivo per aggiungere, negativo per detrarre)
4. Inserisci un motivo per il regolamento
5. Clicca su **Salva**

Il regolamento viene registrato come transazione ed è visibile nella cronologia delle transazioni del membro.

## Campagne

Le campagne di fedeltà ti permettono di eseguire promozioni speciali:
- **Fine settimana con punti doppi** — Aumenta temporaneamente i tassi di guadagno
- **Eventi a punti bonus** — Concedi punti extra per azioni specifiche
- **Promozioni di aggiornamento del livello** — Abbassa la soglia per l'avanzamento di livello

## Suggerimenti

- Inizia con regole di guadagno semplici (1 punto per ogni $1 speso) ed espandile nel tempo.
- Imposta soglie di ricompensa raggiungibili per mantenere i membri coinvolti — se le ricompense sembrano irraggiungibili, i membri perdono interesse.
- Usa i badge per gamificare l'esperienza e incoraggiare comportamenti specifici.
- Monitora il Tasso di Riscatto — un programma sano ha un tasso di riscatto del 10-30%.
- Esegui campagne durante i periodi lenti per aumentare l'engagement.
- Usa il grafico Punti Guadagnati vs Riscattati per assicurarti che il tuo programma sia sostenibile.